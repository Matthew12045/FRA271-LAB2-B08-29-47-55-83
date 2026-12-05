#!/bin/zsh
set -euo pipefail

SCRIPT_DIR="${0:A:h}"
DOCX_PATH="${${1:-$SCRIPT_DIR/../Brushed DC Motor Draft1.docx}:A}"
PDF_PATH="${${2:-${DOCX_PATH%.docx}.pdf}:A}"

osascript - "$DOCX_PATH" "$PDF_PATH" <<'EOF'
on run argv
  set docxPosix to item 1 of argv
  set pdfPosix to item 2 of argv
  tell application "Microsoft Word"
    activate
    open (POSIX file docxPosix)
    set theDoc to active document
    save as theDoc file name ((POSIX file pdfPosix) as text) file format format PDF
    close theDoc saving no
  end tell
end run
EOF
