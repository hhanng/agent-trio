#!/bin/bash
# Double-click in Finder to use the three agents from a simple menu.
cd "$(dirname "$0")" || exit 1
PY=.venv/bin/python
[ -x "$PY" ] || { echo "Chưa cài. Chạy ./setup.sh trước."; read -r; exit 1; }

while true; do
  echo
  echo "=== AGENT TRIO ==="
  echo "1) Điều khiển web"
  echo "2) Canh code (tìm bug trong một folder)"
  echo "3) Tranh luận (giúp quyết định)"
  echo "4) Thư ký hằng ngày (Calendar + Gmail/School)"
  echo "q) Thoát"
  read -r -p "Chọn: " choice || exit 0
  case "$choice" in
    1)
      read -r -p "Việc cần làm trên web: " task
      [ -n "$task" ] && "$PY" main.py browser "$task"
      ;;
    2)
      echo "Kéo folder code vào đây rồi Enter. Code trong folder sẽ được gửi lên Gemini."
      # No -r here: Finder adds backslashes before spaces, and read removes them.
      # shellcheck disable=SC2162
      read -p "Folder: " folder
      if [ -n "$folder" ] && "$PY" main.py repo "$folder" --since "7 days ago"; then
        latest=$(ls -t reports/*.md 2>/dev/null | head -1)
        [ -n "$latest" ] && command -v open >/dev/null && open -e "$latest"
      fi
      ;;
    3)
      read -r -p "Câu hỏi: " question
      [ -n "$question" ] && "$PY" main.py debate "$question"
      ;;
    4)
      if [ -f "credentials.json" ]; then
        "$PY" main.py secretary --google --notify
      else
        "$PY" main.py secretary --data evals/secretary/day1.json --notify
      fi
      ;;
    q|Q) exit 0 ;;
    *) echo "Gõ 1, 2, 3, 4 hoặc q." ;;
  esac
done
