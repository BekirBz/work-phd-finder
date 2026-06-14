# 🎯 Job & PhD Finder

A personal assistant that automatically scans **English-language jobs and AI PhD positions in Germany**,
scores them against your CV with AI, and emails you a digest every day.

Runs **entirely for free**, lives on your own computer, requires no rented server.

---

## What it does

Every 6 hours it:

1. **Scans** — pulls from 10+ free sources (German job boards, remote tech, company career pages, academic/PhD)
2. **Filters** — drops unwanted titles, German-language postings, and non-Germany/remote locations
3. **Scores** — rates each posting 0–100 against your profile (Google Gemini free API; falls back to local Ollama if the limit is hit)
4. **Emails** — sends only **new**, above-threshold postings, with a short reason + a "skill to learn" note

Also: weekly summary email, crash-alert email, and "I applied" tracking.

---

## Features

- 🆓 **Completely free** — Gemini free tier + local Ollama fallback
- 🧠 **Smart scoring** — accurate fit score and reasoning based on your CV
- 🔍 **Semantic matching** — catches relevant postings even without keyword hits (local `nomic-embed-text` embeddings)
- 🇩🇪 **Germany + English focused** — auto-drops German-language postings and non-Germany locations
- 🎓 **PhD support** — recognizes varied titles ("Doktorand", "PhD Studentship", "Promotionsstelle"); pulls German AI PhDs from jobs.ac.uk
- 🔁 **Dedup + tracking** — never sends the same posting twice; mark the ones you applied to
- ⏰ **Automated** — runs every 6 hours via macOS launchd, plus a weekly summary

---

## Tech stack

| Layer | Technology |
|---|---|
| **Language** | Python 3 |
| **Scoring (LLM)** | Google **Gemini** (`gemini-2.5-flash`) free API, with local **Ollama** (`llama3.2`) fallback |
| **Semantic matching** | **Ollama embeddings** (`nomic-embed-text`) + cosine similarity (pure Python) |
| **Data sources** | REST/JSON APIs (RemoteOK, Arbeitnow, Himalayas), RSS feeds (`feedparser`), ATS APIs (**Greenhouse**, **Lever**, **Ashby**), light HTML parsing (jobs.ac.uk) |
| **HTTP** | `requests` |
| **Email** | `smtplib` over SSL + Gmail App Password; MIME HTML (`email.mime`) |
| **Scheduling** | macOS **launchd** (`.plist`, every 6h + weekly) + Bash runners |
| **Storage** | Local JSON (`seen.json`, `applied.json`) + CSV history (`csv`) |
| **Config** | Plain Python module (`config.py`), secrets kept out of Git |

No external server, database, or paid service — everything runs locally and free.

---

## Requirements

- macOS
- Python 3 (`requests`, `feedparser`)
- [Ollama](https://ollama.com) + the `nomic-embed-text` model (for semantic matching)
- A free [Gemini API key](https://aistudio.google.com/apikey) (for scoring)
- Gmail + an [App Password](https://myaccount.google.com/apppasswords)

---

## Quick start

> Detailed, step-by-step guide: **[KURULUM.md](KURULUM.md)**

```bash
# 1) dependencies
pip3 install -r requirements.txt --break-system-packages

# 2) local embedding model
ollama pull nomic-embed-text

# 3) configure (including secrets)
cp config.example.py config.py
#   -> open config.py: fill in GEMINI_API_KEY, GMAIL_APP_PASSWORD and PROFILE

# 4) dry run (no email)
python3 main.py --test      # -> creates onizleme.html (preview)

# 5) real run (sends email)
python3 main.py
```

For automated runs (every 6 hours) and the weekly summary, see **KURULUM.md → Step 7**.

---

## Usage

```bash
python3 main.py            # scan, score, email
python3 main.py --test     # dry run, no email (onizleme.html)
python3 main.py --weekly   # weekly summary email
python3 main.py --applied  # you applied to a posting: paste the URL so it won't return
```

---

## How it works

```
Sources (RSS / JSON / career pages)
        │
        ▼
   Raw postings  ──►  Filters: dedup · freshness · unwanted title
        │                      · German-language · location (Germany/remote)
        ▼
   Candidates  ──►  Keyword OR semantic similarity (embeddings)
        │
        ▼
   Gemini scoring (0–100) + reason + skill gap
        │
        ▼
   New + above-threshold  ──►  Gmail HTML digest
```

---

## Configuration (`config.py`)

| Setting | Description |
|---|---|
| `PROFILE` | Free-text CV / self-description — the basis for scoring |
| `KEYWORDS` | Pre-filter keywords |
| `NEGATIVE_TITLE_KEYWORDS` | Drop if present in title (intern, senior, sales...) |
| `SCORER_BACKEND` | `"gemini"` (higher quality) or `"ollama"` (local) |
| `SCORE_THRESHOLD` | Threshold to enter the email (default 70) |
| `SOURCES` | Which sources are enabled/disabled |
| `COMPANY_BOARDS` | Tracked company career pages |
| `GERMANY_LOCATION_ONLY` / `DROP_GERMAN_ONLY` | Location & language filters |
| `SEMANTIC_MATCHING` | Semantic matching on/off |

---

## Files

| File | Role |
|---|---|
| `config.py` | **Your settings** (secrets live here — not committed to Git) |
| `config.example.py` | Secret-free template |
| `main.py` | Main flow (collect → filter → score → email) |
| `sources.py` | Source fetchers |
| `scorer.py` | Gemini/Ollama scoring |
| `embeddings.py` | Semantic matching |
| `emailer.py` | Gmail HTML email |
| `run.sh` / `run_weekly.sh` | launchd runners |
| `com.bekir.isbulucu*.plist` | Schedulers |
| `data/` | seen.json, applied.json, history.csv, logs (auto-created) |

---

## Security

- `config.py` (Gmail password + Gemini key) is **excluded from Git via `.gitignore`** — never commit it.
- Keeping the repo **private** is recommended.

---

## Notes

- Runs while the computer is awake (Ollama and the script are local). If it's asleep/off, that run is skipped and the next one catches up.
- LinkedIn/Indeed/StepStone are not used (no official free API, and scraping violates their ToS).
- English-language AI PhDs in Germany are a narrow intersection, so their volume is naturally low.

---

*Built for personal use. Free tools, no server.*
