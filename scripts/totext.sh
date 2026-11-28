#!/bin/bash
# Unzip each downloaded report and convert its main PDF to text (local data only).
cd "$(dirname "$0")/../data/reports" || exit 1
for f in */FY*.zip */FY*.pdf; do
  [ -e "$f" ] || continue
  base="${f%.*}"; [ -s "$base.txt" ] && continue
  if [[ "$f" == *.zip ]] && file "$f" | grep -q "Zip archive"; then  # some ".zip" files are PDFs
    mkdir -p "$base"; unzip -o -q "$f" -d "$base" 2>/dev/null
    find "$base" -iname "*.zip" | while read -r z; do unzip -o -q "$z" -d "${z%.*}" 2>/dev/null; done  # nested zips
    : > "$base.txt"  # every PDF in the zip, in name order (some reports come in parts)
    find "$base" -iname "*.pdf" | sort | while read -r pdf; do
      echo "==== PART: $(basename "$pdf")" >> "$base.txt"
      pdftotext -layout "$pdf" - 2>/dev/null >> "$base.txt"
    done
  else pdftotext -layout "$f" "$base.txt" 2>/dev/null; fi
done
ls */FY*.txt | wc -l
