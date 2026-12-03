#!/usr/bin/env bash
# Check a LinkedIn post (a _posts markdown file) against the house style.
# Usage: check-linkedin-post.sh path/to/post.md

set -u

if [ "$#" -ne 1 ]; then
  echo "usage: $(basename "$0") <post.md>" >&2
  exit 2
fi

file=$1
if [ ! -f "$file" ]; then
  echo "error: no such file: $file" >&2
  exit 2
fi

tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT

awk '
  NR == 1 && /^---[[:space:]]*$/ { infm = 1; next }
  infm && /^---[[:space:]]*$/ { infm = 0; next }
  infm { next }
  { print }
' "$file" > "$tmp"

chars=$(wc -m < "$tmp" | tr -d ' ')
paragraphs=$(awk 'BEGIN{RS=""; n=0} {n++} END{print n+0}' "$tmp")
links=$(grep -o '](' "$tmp" | wc -l | tr -d ' ')
questions=$(grep -o '?' "$tmp" | wc -l | tr -d ' ')

status=0

echo "file:        $file"
echo "characters:  $chars (target 1800-3000, hard cap 3000)"
echo "paragraphs:  $paragraphs"
echo "links:       $links"
echo "questions:   $questions"
echo

if [ "$chars" -gt 3000 ]; then
  echo "FAIL: body is $chars characters, over the 3000-character cap."
  status=1
elif [ "$chars" -lt 1000 ]; then
  echo "WARN: body is under 1000 characters; is it a full post?"
fi

if grep -q '—\|–' "$tmp"; then
  echo "FAIL: found an em dash or en dash. Use a spaced hyphen ' - '."
  status=1
fi

if grep -qE '(^|[[:space:]])#[[:alnum:]_]' "$tmp"; then
  echo "FAIL: found a hashtag. House style uses none."
  status=1
fi

if grep -qE '(^|[[:space:]])https?://' "$tmp"; then
  echo "FAIL: found a bare URL. Link inline with descriptive anchor text."
  status=1
fi

if grep -qE '^#{1,6} ' "$tmp"; then
  echo "WARN: found a markdown heading; body copy usually avoids headings."
fi

if grep -q '\*\*' "$tmp"; then
  echo "WARN: found bold text; the prose usually carries the post."
fi

if perl -CSD -0777 -ne 'exit( /[\x{1F000}-\x{1FAFF}\x{2600}-\x{27BF}\x{FE0F}]/ ? 1 : 0 )' "$tmp"; then
  :
else
  echo "WARN: found emoji. New posts should avoid them."
fi

if head -1 "$file" | grep -q '^---[[:space:]]*$'; then
  for key in title layout date; do
    if ! awk -v k="$key" '
      /^---[[:space:]]*$/ { fm++; next }
      fm == 1 && $0 ~ "^" k ":" { found=1 }
      END { exit(found ? 0 : 1) }
    ' "$file"; then
      echo "FAIL: front matter is missing '$key:'."
      status=1
    fi
  done
else
  echo "WARN: no front matter found (fine for a draft; required in _posts)."
fi

if [ "$status" -eq 0 ]; then
  echo "OK: no blocking style issues found."
fi

exit "$status"
