#!/bin/zsh
# Word -> PDF without Word's private folder: Word opens IN.docx where it is and saves OUT.pdf (Word may ask to grant file access).
# usage: export_lab2_pdf_via_open.sh IN.docx OUT.pdf   (IN.docx must be inside the project folder)
set -uo pipefail
DOCX="${1:A}"; PDF="${2:A}"
[[ -s "$DOCX" ]] || { echo "missing: $DOCX" >&2; exit 1; }
NAME="${DOCX:t}"
open -a "Microsoft Word" "$DOCX" || { echo "could not ask Word to open $DOCX" >&2; exit 1; }
RES=$(osascript - "$PDF" "$NAME" 2>&1 <<'OSA'
on run argv
  set pdfPosix to item 1 of argv
  set docName to item 2 of argv
  with timeout of 300 seconds
    tell application "Microsoft Word"
      set ok to false
      repeat 160 times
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
      try
        save as (document docName) file name pdfPosix file format format PDF
      on error errMsg number errNum
        try
          close (document docName) saving no
        end try
        return "save failed: " & errMsg & " (" & errNum & ")"
      end try
      close (document docName) saving no
      return "exported"
    end tell
  end timeout
end run
OSA
)
echo "word: $RES"
[[ "$RES" == "exported" && -s "$PDF" ]] && echo "exported: $PDF" || { echo "no PDF for $DOCX" >&2; exit 1; }
