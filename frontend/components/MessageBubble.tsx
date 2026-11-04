"use client";

import { useState } from "react";
import type { ChatResponse } from "@/services/api";
import { flagUnanswered, sendFeedback } from "@/services/api";
import CitationChip from "./CitationChip";
import ConflictCallout from "./ConflictCallout";

type Props = {
  role: "user" | "assistant";
  text?: string;
  answer?: ChatResponse;
  loading?: boolean;
  error?: string;
  onSuggestion?: (q: string) => void;
};

export default function MessageBubble({ role, text, answer, loading, error, onSuggestion }: Props) {
  const [rating, setRating] = useState<"up" | "down" | null>(null);
  const [flagged, setFlagged] = useState(false);

  if (role === "user") {
    return (
      <div className="ml-auto max-w-[85%] rounded-2xl rounded-br-md bg-ink px-4 py-2.5 text-sm text-white whitespace-pre-wrap">
        {text}
      </div>
    );
  }

  if (loading) {
    return (
      <div className="max-w-[90%] rounded-2xl rounded-bl-md border border-slate-200 bg-white px-4 py-3 text-sm text-ink-500">
        <span className="inline-flex items-center gap-2">
          <span className="h-2 w-2 animate-pulse rounded-full bg-accent" />
          Searching official ABW and re:Invent sources…
        </span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-[90%] rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900">
        {error}
      </div>
    );
  }

  if (!answer) return null;

  const suggestions = answer.suggestions || [];
  const showClaims = answer.kind === "answer" && !answer.refused && (answer.claims || []).length > 0;

  async function onThumb(which: "up" | "down") {
    if (!answer) return;
    setRating(which);
    try {
      await sendFeedback({
        conversation_id: answer.conversation_id,
        turn: answer.turn,
        rating: which,
        question: answer.question,
      });
    } catch {
      setRating(null);
    }
  }

  async function onFlag() {
    if (!answer) return;
    setFlagged(true);
    try {
      await flagUnanswered({
        question: answer.question,
        conversation_id: answer.conversation_id,
        turn: answer.turn,
        reason: "user_flag",
        event_year: 2026,
      });
    } catch {
      setFlagged(false);
    }
  }

  return (
    <div className="max-w-[94%] rounded-2xl rounded-bl-md border border-slate-200 bg-white px-4 py-3 text-sm">
      <div className="mb-2 flex flex-wrap items-center gap-2 text-xs">
        {answer.outcome && !answer.refused ? (
          <span
            className={
              answer.outcome_key === "unresolved_contradiction"
                ? "rounded-full bg-red-100 px-2 py-0.5 font-semibold text-red-800"
                : "rounded-full bg-emerald-100 px-2 py-0.5 font-semibold text-emerald-800"
            }
          >
            {answer.outcome}
          </span>
        ) : null}
        {answer.generator ? (
          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-ink-500">{answer.generator}</span>
        ) : null}
        {typeof answer.latency_ms === "number" ? (
          <span className="text-slate-400">{answer.latency_ms} ms</span>
        ) : null}
      </div>

      {answer.generator_error ? (
        <p className="mb-2 rounded-md bg-amber-50 px-2 py-1 text-xs text-amber-900">
          Generation timed out or failed; fell back to extractive quotes.
        </p>
      ) : null}

      {answer.turn_type === "follow_up" && answer.interpreted_as ? (
        <p className="mb-2 text-xs text-ink-500">
          Interpreted as: <span className="font-medium text-ink">{answer.interpreted_as}</span>
        </p>
      ) : null}

      {answer.refused || answer.kind === "greeting" || answer.kind === "off_topic" || answer.kind === "task_request" ? (
        <p className="whitespace-pre-wrap">{answer.message || answer.refusal}</p>
      ) : null}

      {answer.summary && showClaims ? <p className="mb-2 font-semibold">{answer.summary}</p> : null}

      {showClaims ? (
        <ul className="space-y-3">
          {answer.claims.slice(0, 8).map((c, i) => (
            <li key={i}>
              <p>{c.text}</p>
              <div className="mt-1 flex flex-wrap gap-1.5">
                {(c.citations || [c.citation]).filter(Boolean).map((cit, j) => (
                  <CitationChip key={j} citation={cit} />
                ))}
              </div>
              {c.quote && c.quote.trim() !== c.text.trim() ? (
                <p className="mt-1 text-xs italic text-slate-500">“{c.quote}”</p>
              ) : null}
            </li>
          ))}
        </ul>
      ) : null}
      {showClaims && answer.claims.length > 8 ? (
        <p className="mt-2 text-xs text-ink-500">+ {answer.claims.length - 8} more verified excerpts</p>
      ) : null}

      <ConflictCallout notes={answer.notes || []} />

      {suggestions.length ? (
        <ul className="mt-3 space-y-1">
          {suggestions.map((q) => (
            <li key={q}>
              <button
                type="button"
                className="text-left text-sm text-accent-600 underline-offset-2 hover:underline"
                onClick={() => onSuggestion?.(q)}
              >
                {q}
              </button>
            </li>
          ))}
        </ul>
      ) : null}

      {answer.kind === "answer" || answer.refused ? (
        <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-2 text-xs text-ink-500">
          <button
            type="button"
            className={`rounded-md border px-2 py-1 ${rating === "up" ? "border-emerald-400 bg-emerald-50" : "border-slate-200"}`}
            onClick={() => onThumb("up")}
          >
            Helpful
          </button>
          <button
            type="button"
            className={`rounded-md border px-2 py-1 ${rating === "down" ? "border-red-300 bg-red-50" : "border-slate-200"}`}
            onClick={() => onThumb("down")}
          >
            Not helpful
          </button>
          <button
            type="button"
            className="rounded-md border border-slate-200 px-2 py-1"
            onClick={onFlag}
            disabled={flagged}
          >
            {flagged ? "Flagged for advisors" : "Flag as unanswered"}
          </button>
        </div>
      ) : null}
    </div>
  );
}
