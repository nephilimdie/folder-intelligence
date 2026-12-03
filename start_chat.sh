#!/bin/bash
# 🤖 folderIntelligence - Avvia chat con AI locale
cd "$(dirname "$0")"
PY=python3
if [ -d .venv ]; then
  if [ ! -x .venv/bin/python ]; then
    # venv rotto (es. Python di Homebrew disinstallato): non ripiegare sul python3 di
    # sistema, senza `keyring` genererebbe una chiave master diversa da quella nel Portachiavi.
    echo "❌ .venv non valido: $(readlink .venv/bin/python) non esiste." >&2
    echo "   Reinstalla quel Python (brew install python@3.14) o ricrea il venv." >&2
    exit 1
  fi
  PY=.venv/bin/python
fi
exec "$PY" __main__.py "${1:-$HOME/Downloads}" --interactive
