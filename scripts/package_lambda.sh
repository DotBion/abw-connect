#!/usr/bin/env bash
# Build a Lambda zip of backend/ into a local, gitignored directory.
# Does not upload, does not print or require AWS credentials, and does not
# write account ids. See docs/AWS_DEPLOY.md for the env vars to set in Lambda.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="${1:-$ROOT/lambda-dist}"
ZIP_NAME="${2:-abw-connect-backend.zip}"
STAGE="$(mktemp -d)"
cleanup() { rm -rf "$STAGE"; }
trap cleanup EXIT

mkdir -p "$OUT_DIR"
python3 -m pip install -q -r "$ROOT/backend/requirements.txt" -t "$STAGE"
cp -R "$ROOT/backend/app" "$STAGE/app"
# Stamp the packing commit into the zip so /api/health can report it.
# No secrets. Optional Lambda env ABW_GIT_SHA overrides this file.
SHA="$(git -C "$ROOT" rev-parse HEAD 2>/dev/null || true)"
if [[ "$SHA" =~ ^[0-9a-fA-F]{7,40}$ ]]; then
  printf 'GIT_SHA = "%s"\n' "$SHA" > "$STAGE/app/_build_meta.py"
fi
# Keep the bundle small: skip bytecode and tests.
find "$STAGE" -type d -name "__pycache__" -prune -exec rm -rf {} +
( cd "$STAGE" && zip -qr "$OUT_DIR/$ZIP_NAME" . )
echo "wrote $OUT_DIR/$ZIP_NAME ($(wc -c < "$OUT_DIR/$ZIP_NAME") bytes)"
echo "do not commit this zip; set Lambda env from docs/AWS_DEPLOY.md"
