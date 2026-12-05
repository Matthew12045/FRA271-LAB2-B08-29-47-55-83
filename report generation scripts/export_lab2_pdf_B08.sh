#!/bin/zsh
# Export the unified Group B08 Lab 2 report (.docx) to PDF via Microsoft Word (macOS)
# and refresh the submission copy B08.pdf.
# Usage: export_lab2_pdf_B08.sh [docx] [pdf] [submission_pdf]
set -uo pipefail
SCRIPT_DIR="${0:A:h}"
if [[ -f "$SCRIPT_DIR/../Lab2_Report_B08.docx" ]]; then
  DC_ROOT="${SCRIPT_DIR:h}"
else
  DC_ROOT="/Users/matthurindo/Desktop/RMX/lab/DCmotorlab"
fi
DOCX="${${1:-$DC_ROOT/Lab2_Report_B08.docx}:A}"
PDF="${${2:-${DOCX%.docx}.pdf}:A}"
SUB_PDF="${${3:-$DC_ROOT/B08.pdf}:A}"
W="$HOME/Library/Group Containers/UBF8T346G9.Office/lab2_b08_export_tmp"
N=$(date +%H%M%S)
mkdir -p "$W"
cp "$DOCX" "$W/lab2_b08_export_$N.docx"
osascript - "$W/lab2_b08_export_$N.docx" "$W/lab2_b08_export_$N.pdf" "lab2_b08_export_$N.docx" <<'OSA'
on run argv
  set docxPosix to item 1 of argv
  set pdfPosix to item 2 of argv
  set docName to item 3 of argv
  with timeout of 180 seconds
    tell application "Microsoft Word"
      open (POSIX file docxPosix)
      set ok to false
      repeat 120 times
        try
          if (exists document docName) then
            set ok to true
            exit repeat
          end if
        end try
        delay 0.5
      end repeat
      if not ok then return "Word did not open the document"
      delay 1
      save as (document docName) file name pdfPosix file format format PDF
      close (document docName) saving no
      return "exported"
    end tell
  end timeout
end run
OSA
if [[ -s "$W/lab2_b08_export_$N.pdf" ]]; then
  mv "$W/lab2_b08_export_$N.pdf" "$PDF"
  cp -f "$PDF" "$SUB_PDF"
  echo "exported: $PDF"
  echo "submission copy: $SUB_PDF"
  rm -rf "$W"
else
  rm -rf "$W"
  echo "no PDF produced" >&2
  exit 1
fi
