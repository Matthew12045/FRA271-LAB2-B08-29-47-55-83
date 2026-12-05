#!/bin/zsh
# Export a .docx to PDF with Microsoft Word (macOS). Usage: export_lab21_pdf.sh [docx] [pdf]
#
# Word is sandboxed: a file opened by script from the project folder brings up its "Grant File Access"
# dialog, which blocks the export. So the document is copied under a unique name into Word's own Office
# container, exported there, and the PDF is moved to its place. The Mac has to be unlocked. If Word
# accepts the command but opens nothing, quit Word and run this again.
set -uo pipefail
SCRIPT_DIR="${0:A:h}"
DOCX="${${1:-$SCRIPT_DIR/../Lab2_1_DC_Motor_Report_B16.docx}:A}"
PDF="${${2:-${DOCX%.docx}.pdf}:A}"
W="$HOME/Library/Group Containers/UBF8T346G9.Office/lab21_export_tmp"
N=$(date +%H%M%S)
mkdir -p "$W"
cp "$DOCX" "$W/lab21_export_$N.docx"
osascript - "$W/lab21_export_$N.docx" "$W/lab21_export_$N.pdf" "lab21_export_$N.docx" <<'OSA'
on run argv
  set docxPosix to item 1 of argv
  set pdfPosix to item 2 of argv
  set docName to item 3 of argv
  with timeout of 180 seconds
    tell application "Microsoft Word"
      open (POSIX file docxPosix)
      set ok to false
      repeat 120 times                      -- Word opens the file asynchronously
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
if [[ -s "$W/lab21_export_$N.pdf" ]]; then
  mv "$W/lab21_export_$N.pdf" "$PDF"
  echo "$PDF"
  rm -rf "$W"
else
  rm -rf "$W"
  echo "no PDF produced" >&2
  exit 1
fi
