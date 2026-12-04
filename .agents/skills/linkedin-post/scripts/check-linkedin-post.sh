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

fm_value() {
  awk -v k="$1" '
    /^---[[:space:]]*$/ { fm++; next }
    fm == 1 && $0 ~ "^" k ":" {
      sub("^" k ":[[:space:]]*", "")
      print
      exit
    }
  ' "$file"
}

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

  linkedinimage=$(fm_value linkedinimage)
  if [ -n "$linkedinimage" ]; then
    script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
    root=$(git -C "$script_dir" rev-parse --show-toplevel 2>/dev/null || true)
    [ -n "$root" ] || root=$(CDPATH= cd -- "$script_dir/../../../.." && pwd)
    image_path=${linkedinimage#/}
    image_path="$root/$image_path"

    if [ ! -f "$image_path" ]; then
      echo "FAIL: linkedinimage does not exist: $linkedinimage"
      status=1
    elif command -v identify >/dev/null 2>&1; then
      dims=$(identify -format '%wx%h' "$image_path" 2>/dev/null || true)
      bytes=$(wc -c < "$image_path" | tr -d ' ')
      case "$dims" in
        1200x627|1200x1200|1080x1350) ;;
        *) echo "FAIL: linkedinimage is ${dims:-unreadable}, expected 1200x627, 1200x1200, or 1080x1350."
           status=1 ;;
      esac
      if [ "$bytes" -gt 5242880 ]; then
        echo "FAIL: linkedinimage is $bytes bytes, over LinkedIn's 5 MB limit."
        status=1
      fi
    else
      echo "WARN: 'identify' not found; could not check linkedinimage dimensions."
    fi

    if [ -z "$(fm_value photographer)" ]; then
      echo "WARN: linkedinimage is set but photographer is missing."
    fi
    if [ -z "$(fm_value photographerurl)" ]; then
      echo "WARN: linkedinimage is set but photographerurl is missing."
    fi
  fi
else
  echo "WARN: no front matter found (fine for a draft; required in _posts)."
fi

if [ "$status" -eq 0 ]; then
  echo "OK: no blocking style issues found."
fi

exit "$status"
