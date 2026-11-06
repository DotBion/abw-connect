#!/usr/bin/env bash
# Build the Next.js static export and zip frontend/out for Amplify.
# Does not upload, does not print credentials, does not change Amplify auth.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="${1:-$ROOT/amplify-dist}"
ZIP_NAME="${2:-frontend.zip}"
FRONT="$ROOT/frontend"

mkdir -p "$OUT_DIR"
cd "$FRONT"
if [[ ! -d node_modules ]]; then
  npm ci
fi
npm run build
if [[ ! -d "$FRONT/out" ]]; then
  echo "frontend/out missing after build" >&2
  exit 1
fi
( cd "$FRONT/out" && zip -qr "$OUT_DIR/$ZIP_NAME" . )
echo "wrote $OUT_DIR/$ZIP_NAME ($(wc -c < "$OUT_DIR/$ZIP_NAME") bytes)"
echo "do not commit this zip; Amplify basic auth is a branch setting and is not in this archive"
