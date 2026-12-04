#!/usr/bin/env bash
# Resize and crop an image for a LinkedIn post.
# Usage: prepare-linkedin-image.sh <source|url> <output.jpg> [landscape|square|portrait] [gravity]

set -euo pipefail

usage() {
  echo "usage: $(basename "$0") <source|url> <output.jpg> [landscape|square|portrait] [gravity]" >&2
  echo "  landscape  1200x627  (default)" >&2
  echo "  square     1200x1200" >&2
  echo "  portrait   1080x1350" >&2
  echo "  gravity    center (default), north, south, east, or west" >&2
  exit 2
}

if [ "$#" -lt 2 ] || [ "$#" -gt 4 ]; then
  usage
fi

source=$1
output=$2
layout=${3:-landscape}
gravity=${4:-center}

case "$layout" in
  landscape) width=1200; height=627 ;;
  square)    width=1200; height=1200 ;;
  portrait)  width=1080; height=1350 ;;
  *) echo "error: unknown layout: $layout" >&2; usage ;;
esac

case "$gravity" in
  center|north|south|east|west) ;;
  *) echo "error: unknown gravity: $gravity" >&2; usage ;;
esac

case "$output" in
  *.jpg|*.JPG|*.jpeg|*.JPEG) ;;
  *) echo "error: output must be a .jpg or .jpeg file" >&2; exit 2 ;;
esac

for tool in convert identify curl; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "error: required tool not found: $tool" >&2
    exit 2
  fi
done

tmp=
cleanup() {
  if [ -n "$tmp" ]; then
    rm -f "$tmp"
  fi
  return 0
}
trap cleanup EXIT

if printf '%s' "$source" | grep -qE '^https?://'; then
  tmp=$(mktemp)
  echo "downloading: $source"
  curl -fsSL --max-time 60 -A 'Mozilla/5.0 (compatible; linkedin-post-skill/1.0)' \
    -o "$tmp" "$source"
  input=$tmp
else
  if [ ! -f "$source" ]; then
    echo "error: no such file: $source" >&2
    exit 2
  fi
  input=$source
fi

if ! identify "$input" >/dev/null 2>&1; then
  echo "error: source is not a readable image: $source" >&2
  exit 2
fi

mkdir -p "$(dirname "$output")"

convert "$input" \
  -auto-orient \
  -resize "${width}x${height}^" \
  -gravity "$gravity" \
  -extent "${width}x${height}" \
  -colorspace sRGB \
  -strip \
  -interlace Plane \
  -sampling-factor 4:2:0 \
  -quality 85 \
  -define jpeg:extent=4800kb \
  "$output"

src_dims=$(identify -format '%wx%h' "$input")
out_dims=$(identify -format '%wx%h' "$output")
out_bytes=$(wc -c < "$output" | tr -d ' ')
out_size=$(du -h "$output" | cut -f1)

echo "source:      $src_dims"
echo "output:      $out_dims ($out_size)"
echo "path:        $output"

if [ "$out_dims" != "${width}x${height}" ]; then
  echo "FAIL: output is $out_dims, expected ${width}x${height}." >&2
  exit 1
fi

if [ "$out_bytes" -gt 5242880 ]; then
  echo "FAIL: output is $out_bytes bytes, over LinkedIn's 5 MB limit." >&2
  exit 1
fi

echo
echo "Remember to record the photographer, photo page, and license in the post"
echo "front matter. Do not upload an image whose license you have not checked."
