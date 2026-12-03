#!/usr/bin/env bash
# Search Unsplash for candidate LinkedIn images.
# Usage: UNSPLASH_ACCESS_KEY=... search-unsplash.sh <query>
# Get a key at https://unsplash.com/developers.

set -euo pipefail

if [ "$#" -lt 1 ]; then
  echo "usage: UNSPLASH_ACCESS_KEY=... $(basename "$0") <query>" >&2
  exit 2
fi

if [ -z "${UNSPLASH_ACCESS_KEY:-}" ]; then
  cat >&2 <<'EOF'
error: UNSPLASH_ACCESS_KEY is not set.

Register an app at https://unsplash.com/developers, then either export the key
or pass it inline:

  UNSPLASH_ACCESS_KEY=your-key \
    .opencode/skills/linkedin-post/scripts/search-unsplash.sh "printing press"

Without a key, browse https://unsplash.com and open each photo page to verify
the license.
EOF
  exit 2
fi

for tool in curl jq; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "error: required tool not found: $tool" >&2
    exit 2
  fi
done

query=$*
json=$(curl -fsSL --get 'https://api.unsplash.com/search/photos' \
  --data-urlencode "query=$query" \
  --data-urlencode 'per_page=12' \
  --data-urlencode 'orientation=landscape' \
  --data-urlencode 'content_filter=high' \
  -H "Authorization: Client-ID $UNSPLASH_ACCESS_KEY" \
  -H 'Accept-Version: v1')

echo "$json" | jq -r '
  if (.results | length) == 0 then
    "No results. Try a more concrete noun."
  else
    .results[] |
    [
      "\(.id)",
      "\(.width)x\(.height)",
      "\(.user.name) (@\(.user.username))",
      "page: \(.links.html)",
      "image: \(.urls.regular)"
    ] | @tsv
  end
'

echo
echo "Open each page and confirm: Free to use under the Unsplash License."
echo "Unsplash+ results are paid and are not covered by that license."
echo "Then resize with prepare-linkedin-image.sh and record the credit."
