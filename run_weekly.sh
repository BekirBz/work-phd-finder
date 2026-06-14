#!/bin/bash
# Haftalık özet maili. launchd Pazartesi sabahları çağırır.
export PATH="/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
cd "$(dirname "$0")" || exit 1
mkdir -p data
echo "===== $(date) HAFTALIK ÖZET =====" >> data/run.log
/usr/bin/env python3 main.py --weekly >> data/run.log 2>&1
