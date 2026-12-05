#!/bin/bash
# Otomatik başlatmayı ve programı kaldırır; tuş ayarlarınız silinmez.
TARGET="$HOME/Library/Application Support/TapNest/venv"
if [ -x "$TARGET/bin/python" ]; then
  "$TARGET/bin/python" -m tapnest --autostart off && rm -rf "$TARGET"
  echo "TapNest kaldırıldı."
else
  echo "TapNest kurulu değil."
fi
