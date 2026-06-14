#!/bin/bash
# launchd bunu her 6 saatte bir çağırır. Ollama'yı uyandırır, scripti çalıştırır, loglar.
# launchd minimal PATH ile çalışır; python3/ollama/curl'u bulabilmek için PATH'i genişlet:
export PATH="/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
cd "$(dirname "$0")" || exit 1
mkdir -p data

# Ollama açık değilse arka planda başlat (Mac'te genelde zaten açıktır)
if ! curl -s http://localhost:11434/api/tags >/dev/null 2>&1; then
  echo "$(date) Ollama kapalı, başlatılıyor..." >> data/run.log
  (ollama serve >/dev/null 2>&1 &)
  sleep 8
fi

echo "===== $(date) çalıştırma başladı =====" >> data/run.log
/usr/bin/env python3 main.py >> data/run.log 2>&1
echo "===== $(date) çalıştırma bitti =====" >> data/run.log
