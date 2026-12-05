#!/bin/bash
# TapNest'i bu Mac'e kurar ve oturum açılınca başlatır. Güncellemek için yeniden çalıştırın.
set -e
cd "$(dirname "$0")"
TARGET="$HOME/Library/Application Support/TapNest/venv"

PYTHON=""
for candidate in python3.13 python3.12 python3.11 python3 \
    /opt/homebrew/bin/python3 /usr/local/bin/python3; do
  if command -v "$candidate" >/dev/null 2>&1 &&
     "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    PYTHON="$candidate"
    break
  fi
done
if [ -z "$PYTHON" ]; then
  echo "Python 3.11 veya üzeri gerekli: https://www.python.org/downloads/"
  exit 1
fi

echo "Kuruluyor (internet gerekir, birkaç dakika sürebilir)..."
"$PYTHON" -m venv "$TARGET"
"$TARGET/bin/pip" install --quiet --upgrade --force-reinstall .
"$TARGET/bin/python" -m tapnest --autostart on
sleep 2
open "http://localhost:8765/editor"
echo
echo "Hazır. Ayar sayfası: http://localhost:8765/editor"
echo "Kısayollar için: Sistem Ayarları > Gizlilik ve Güvenlik > Erişilebilirlik'ten Python'a izin verin,"
echo "sonra bu dosyayı bir kez daha çalıştırın."
