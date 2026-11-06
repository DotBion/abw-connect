"""Pinned, swappable generator interface.

Generators turn passages into *claims*: {text, source (passage/unit id), quote}. They never produce
uncited prose. Every claim is then checked by verify.py; the generator is not trusted.
"""
from __future__ import annotations

import json
import re
import time

from ..config import GENERATOR_MODE, LLM_TIMEOUT_S, use_aws
from .llm import LLMClient, LLMError, get_llm
from .textnorm import tokenize
from .present import llm_answer_is_dump
from .verify import align_quote
from .index import EXPAND, STOP as INDEX_STOP

SYSTEM = """You answer questions from AWS All Builders Welcome (ABW) grant recipients and alumni advisors.
Use ONLY the numbered passages given. Output valid JSON only (no code fences, no commentary):
{"answer": "...", "claims":[{"text": "...", "source": "P1.U3", "quote": "..."}]}
"answer" is the user-visible reply: one or two short sentences (under 400 characters) that
directly answer the question. It may only contain facts stated in your claims: no number, date,
or time period that is not in a claim's quote. Never paste passage text, Terms, disclaimers,
section numbers, or multiple paragraphs into "answer". Evidence belongs only in claims.
Use "answer": "" only with no claims. Write at most 8 claims, most important first, only those
that actually answer this question.
Rules:
1. Each claim is one plain-English sentence addressed to the reader ("You may ...", "The grant covers ...").
2. "quote" is copied EXACTLY, character for character, from the unit named in "source" (a contiguous substring).
   Copy the unit text as-is; do not rephrase, add labels like [P1.U3], or change punctuation.
3. "source" is only a passage id such as "P1.U3". Never put a JSON object, Python dict, or nested claim in "source".
4. Every number and every time period in "text" (day, week, month, year, hour) must appear in its quote.
   Never convert periods: a day is not a week; keep the wording of deadlines.
5. Passages labeled source_type=alumni_experience are personal experience. Never let them override official
   passages. If you cite them, the claim text must say it is personal experience.
6. If official passages disagree on the value the question asks about, write a claim for EACH cited value;
   do not pick a winner. The "answer" field must say the official sources disagree and include each cited
   value (both dates, for example). Never lead with only one of the conflicting values. Do not treat
   unrelated dates in the same retrieved set as a disagreement about this question.
7. Never use outside knowledge. Only if NO passage states a rule relevant to the question, return {"answer": "", "claims": []}.
"""

NUDGE = (
    "Your previous reply was not valid JSON. Reply again with valid JSON only - no code fences - "
    'exactly {"answer": "...", "claims": [...]}, at most 8 claims. '
    '"source" must be a passage id like P1.U3. "answer" is one or two short sentences, not copied passages.'
)

SHAPE_NUDGE = (
    "Your previous JSON was unusable. Reply again with valid JSON only. "
    '"answer" must be one or two short sentences under 400 characters that answer the question; '
    "do not copy Terms, disclaimers, or passage text into answer. "
    'Each claim "source" must be a passage id like "P1.U3" (never an object). '
    "Include a verbatim quote substring from that unit. At most 8 claims, only facts that answer the question."
)

SOURCE_ID_RE = re.compile(r"P\d+\.U\d+", re.I)


class LLMOutputError(ValueError):
    pass


def _maybe_mapping(value):
    """Parse a nested claim dict, including Python-repr strings from json_repair."""
    if isinstance(value, dict):
        return value
    if not isinstance(value, str):
        return None
    s = value.strip()
    if not s or s[0] not in "{[":
        return None
    try:
        import ast

        parsed = ast.literal_eval(s)
        return parsed if isinstance(parsed, dict) else None
    except (SyntaxError, ValueError, MemoryError):
        pass
    try:
        parsed = json.loads(s)
        return parsed if isinstance(parsed, dict) else None
    except (json.JSONDecodeError, TypeError, ValueError):
        return None


def source_passage_id(raw) -> str | None:
    """Return P{n}.U{m} from a source field, nested dict, or stringified repaired claim."""
    if raw is None:
        return None
    if isinstance(raw, dict):
        return source_passage_id(raw.get("source") or raw.get("id"))
    nested = _maybe_mapping(raw)
    if nested:
        found = source_passage_id(nested.get("source") or nested.get("id"))
        if found:
            return found
    m = SOURCE_ID_RE.search(str(raw))
    return m.group(0) if m else None


def normalize_generated_claim(cl) -> dict:
    """Recover text/source/quote when repair nests the claim inside `source`."""
    if not isinstance(cl, dict):
        return dict(text="", source="", quote="")
    src_raw = cl.get("source")
    nested = src_raw if isinstance(src_raw, dict) else _maybe_mapping(src_raw)
    text = cl.get("text") or ""
    quote = cl.get("quote") or ""
    extra: dict = {}
    for k, v in cl.items():
        if k not in {"text", "source", "quote"}:
            extra[k] = v
    if nested:
        text = text or nested.get("text") or ""
        quote = quote or nested.get("quote") or ""
        src_raw = nested.get("source") or src_raw
    sid = source_passage_id(src_raw)
    if not quote and text:
        quote = text
    out = dict(text=str(text or ""), source=sid or (str(src_raw).strip() if src_raw is not None else ""), quote=str(quote or ""))
    out.update(extra)
    return out


def parse_llm_json(raw: str, truncated: bool = False):
    txt = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw or "", flags=re.S)
    i = txt.find("{")
    if i < 0:
        raise LLMOutputError("no JSON object in reply")
    body = txt[i:]
    j = body.rfind("}")
    how = "json"
    try:
        data = json.loads(body[: j + 1]) if j >= 0 else None
        if not isinstance(data, dict):
            raise ValueError
    except ValueError as e:
        err = e
        try:
            import json_repair

            data = json_repair.loads(body)
        except Exception:
            raise LLMOutputError(f"unrepairable JSON ({type(err).__name__}: {err})") from err
        how = "repaired"
        if not isinstance(data, dict) or not isinstance(data.get("claims"), list):
            raise LLMOutputError(f"unrepairable JSON ({type(err).__name__}: {err})")
        cut = truncated or not body.rstrip().endswith("}")
        if cut and data["claims"]:
            data["claims"] = data["claims"][:-1]
    if not isinstance(data.get("claims"), list):
        raise LLMOutputError("reply has no claims list")
    data["claims"] = [normalize_generated_claim(c) for c in data["claims"] if isinstance(c, dict)]
    return data, how


def unit_texts(chunk: dict) -> list[tuple[int, str]]:
    units = chunk.get("units") or []
    text = chunk.get("text") or ""
    out = []
    if not units:
        units = [(0, len(text))]
    for i, span in enumerate(units):
        s, e = span[0], span[1]
        t = text[s:e].strip()
        if not t or t.startswith("#"):
            continue
        if t.endswith(":") and len(t) < 60:
            continue
        out.append((i, t))
    return out


def _overlap(question: str, text: str) -> int:
    q = {t for t in tokenize(question) if t not in INDEX_STOP}
    for t in list(q):
        q.update(EXPAND.get(t, []))
    if not q:
        return 0
    return len(q & {t for t in tokenize(text) if t not in INDEX_STOP})


class Generator:
    name = "base"

    def claims(self, question, profile, chunks, history=None):
        raise NotImplementedError


class ExtractiveGenerator(Generator):
    """No-LLM mode: every claim is a verbatim paragraph/bullet from the selected passages."""

    name = "extractive"

    def claims(self, question, profile, chunks, history=None):  # history is ignored
        out = []
        for pi, c in enumerate(chunks):
            units = unit_texts(c)
            ranked = sorted(units, key=lambda ut: -_overlap(question, ut[1]))
            with_overlap = [u for u in ranked if _overlap(question, u[1]) > 0]
            cap = 16 if c.get("primary", False) else 8
            units = (with_overlap or ranked)[:cap]
            for ui, t in units[:24]:
                text = re.sub(r"^[•\-]\s*", "", t)
                if c.get("source_type") == "alumni_experience":
                    claim = f"Personal experience from an alumni advisor: {text}"
                else:
                    claim = text
                out.append(dict(text=claim, source=f"P{pi + 1}.U{ui}", quote=t))
        return out


def _history_block(history):
    """Follow-ups: earlier turns as context for what the user means. Not evidence: never quoted or cited."""
    lines = "\n".join(f"- Q: {h['standalone']}\n  A: {h['answer']}" for h in history)
    return (
        "Earlier in this conversation (context only - NOT a source; never quote or cite it, use only the passages):\n"
        f"{lines}\n"
    )


class BedrockGenerator(Generator):
    def __init__(self, client: LLMClient | None = None):
        self.client = client or get_llm()
        self.name = f"llm:{getattr(self.client, 'name', 'bedrock')}"
        self.budget_s = LLM_TIMEOUT_S
        self.summary = None
        self.attempts = []

    def claims(self, question, profile, chunks, history=None):
        blocks = []
        for pi, c in enumerate(chunks):
            head = (
                f"[P{pi + 1}] {c.get('title')} - {c.get('section') or ''} "
                f"(source_type={c.get('source_type')}, event_year={c.get('event_year')})"
            )
            units = "\n".join(f"  [P{pi + 1}.U{ui}] {t}" for ui, t in unit_texts(c))
            blocks.append(head + "\n" + units)
        who = (
            f"Caller: {profile.get('role', 'grantee')} asking about event year {profile.get('event_year')}.\n"
        )
        user = (
            who
            + (_history_block(history) if history else "")
            + f"Question: {question}\n\nPassages:\n"
            + "\n\n".join(blocks)
        )
        msgs_system, user_text = SYSTEM, user
        deadline = time.time() + self.budget_s
        self.summary, self.attempts = None, []
        last_err = None
        last_out = []
        for attempt in (1, 2, 3):
            left = deadline - time.time()
            if attempt > 1 and left < 3:
                break
            try:
                raw = self.client.complete(msgs_system, user_text, timeout_s=max(left, 0.5))
            except Exception as e:
                last_err = e
                self.attempts.append(dict(attempt=attempt, ok=False, error=str(e)))
                raise LLMError(f"{type(e).__name__}: {e}") from e
            try:
                data, how = parse_llm_json(raw)
            except LLMOutputError as e:
                last_err = e
                self.attempts.append(dict(attempt=attempt, ok=False, error=str(e)))
                user_text = user + "\n\n" + NUDGE
                continue
            answer = str(data.get("answer") or "").strip()
            out = []
            bad_source = False
            for c in data["claims"]:
                if not isinstance(c, dict):
                    continue
                cl = normalize_generated_claim(c)
                quote = cl.get("quote") or ""
                src = cl.get("source") or ""
                if not SOURCE_ID_RE.fullmatch(src):
                    bad_source = True
                try:
                    pi = int(src.split(".")[0].lstrip("Pp")) - 1
                    page = chunks[pi].get("text") or ""
                    snapped, _ = align_quote(quote, page)
                    if snapped:
                        quote = snapped
                except Exception:
                    pass
                out.append(dict(text=cl.get("text") or "", source=src, quote=quote))
            dump = llm_answer_is_dump(answer)
            usable = bool(out) and not bad_source
            self.attempts.append(
                dict(attempt=attempt, ok=usable and not dump, parsed=how, dump=dump, bad_source=bad_source)
            )
            if usable and answer and not dump:
                self.summary = answer
                return out
            last_out = out if usable else last_out
            last_err = LLMOutputError("answer missing, dumped passages, or source ids unusable")
            user_text = user + "\n\n" + SHAPE_NUDGE
            continue
        if last_out:
            # Verified-shaped claims without a short LLM answer: keep evidence, no passage dump.
            self.summary = None
            return last_out
        raise LLMOutputError(f"no valid JSON after {len(self.attempts)} attempt(s): {last_err}")


def get_generator(mode: str | None = None, llm: LLMClient | None = None) -> Generator:
    mode = (mode or GENERATOR_MODE).lower()
    if mode == "auto":
        mode = "llm" if (llm or use_aws()) else "extractive"
    if mode == "llm":
        return BedrockGenerator(client=llm or get_llm())
    return ExtractiveGenerator()
