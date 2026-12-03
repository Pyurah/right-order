#!/bin/bash
# Right Order — macOS / Linux launcher
#
# No setup needed. Run with:
#   bash start.sh
#
# If you have already made it executable (chmod +x start.sh), you can also run:
#   ./start.sh
#
cd "$(dirname "$0")"

# Detect Python
if ! command -v python3 &>/dev/null; then
  echo ""
  echo "Python was not found on this machine."
  if [[ "$OSTYPE" == "darwin"* ]]; then
    echo "Install it via Homebrew:  brew install python"
    echo "Or download it from:      https://www.python.org/downloads/"
  else
    echo "Install it via your package manager, e.g.:"
    echo "  sudo apt install python3   (Debian / Ubuntu)"
    echo "  sudo dnf install python3   (Fedora / RHEL)"
    echo "Or download it from:      https://www.python.org/downloads/"
  fi
  echo ""
  exit 1
fi

# Pull latest code if git is available
if command -v git &>/dev/null && git rev-parse --is-inside-work-tree &>/dev/null 2>&1; then
  echo "Checking for updates..."
  git pull --ff-only --quiet 2>/dev/null || echo "Could not update automatically. Visit https://github.com/Pyurah/right-order"
fi

echo "Checking requirements..."
python3 -m pip install -r requirements.txt -q --disable-pip-version-check
if [ $? -ne 0 ]; then
  echo ""
  echo "WARNING: Some requirements could not be installed."
  echo "The app will still start but PDF sources may not load."
  echo ""
fi

python3 server.py
