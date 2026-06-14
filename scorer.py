# -*- coding: utf-8 -*-
"""
İlan puanlama + ön yazı üretimi.
İki motor: "ollama" (yerel) veya "gemini" (Google ücretsiz API, daha kaliteli).
config.SCORER_BACKEND ile seçilir.
"""
import json
import re
import time

import requests

SYSTEM = (
    "You are a career assistant. You will receive a person's profile and one job/PhD posting. "
    "Score how well the posting FITS this person, from 0 to 100. "
    "Rules: (1) English working language + a location in Germany are strong positives. "
    "(2) REWARD junior, entry-level, graduate-program and trainee (full-time) starter roles. "
    "(3) Roles asking for 0-3 years of experience are a good fit. (4) AI/ML/data/NLP/CV/backend/software "
    "roles and any AI/software PhD are a good fit. (5) Adjacent roles the person could learn get a medium-good score. "
    "(6) German-only roles, senior/lead roles that REQUIRE 4+ years, Werkstudent (working student) and "
    "internship positions, and unrelated fields (pure sales, marketing, accounting, hardware/field work) "
    "get a LOW score. The person HAS a German work permit; a visa-sponsorship requirement must NOT lower the score. "
    "Write the 'reason' and 'skill_gap' fields in clear ENGLISH. "
    "Respond ONLY in this JSON format: "
    "{\"score\": <integer 0-100>, \"reason\": \"<one short English sentence explaining the fit>\", "
    "\"skill_gap\": \"<1-2 skills the person is missing and should learn; 'none' if nothing>\"}"
)

TEMPLATE = """CANDIDATE PROFILE:
{profile}

LOCATION PREFERENCE: {locations}
LANGUAGE PREFERENCE: {language}

JOB POSTING:
Title: {title}
Company: {company}
Location: {location}
Source: {source}
Description: {description}

Score this posting from 0 to 100 and return JSON."""

COVER_SYSTEM = (
    "You are a professional career writer. Write a 4-6 sentence personalized cover-letter introduction "
    "for a job application, IN ENGLISH ONLY. Absolutely no Turkish words. Base it strictly on the "
    "candidate's REAL experience (do not invent anything). Connect the job's requirements to the "
    "candidate's concrete skills and projects. Tone: confident, professional, concise, no hype, no cliches. "
    "Output ONLY the paragraph text — no greeting, no salutation, no signature, no headings."
)


def _extract_json(text):
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


# ----------------------------------------------------------------------
# OLLAMA motoru
# ----------------------------------------------------------------------
def _ollama_generate(cfg, system, prompt, json_mode, temperature):
    payload = {
        "model": cfg.OLLAMA_MODEL, "prompt": prompt, "system": system,
        "stream": False, "options": {"temperature": temperature},
    }
    if json_mode:
        payload["format"] = "json"
    r = requests.post(f"{cfg.OLLAMA_URL}/api/generate", json=payload, timeout=180)
    r.raise_for_status()
    return r.json().get("response", "")


# ----------------------------------------------------------------------
# GEMINI motoru (Google ücretsiz API)
# ----------------------------------------------------------------------
def _gemini_generate(cfg, system, prompt, json_mode, temperature):
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
           f"{cfg.GEMINI_MODEL}:generateContent")
    headers = {"x-goog-api-key": cfg.GEMINI_API_KEY, "Content-Type": "application/json"}
    body = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [{"parts": [{"text": prompt}]}],
        # thinkingBudget=0: düşünme modunu kapat (daha hızlı + token tasarrufu + boş yanıt sorunu yok)
        "generationConfig": {"temperature": temperature, "thinkingConfig": {"thinkingBudget": 0}},
    }
    if json_mode:
        body["generationConfig"]["responseMimeType"] = "application/json"
    # 429 (rate limit) olursa bir kez bekleyip tekrar dene
    for attempt in range(2):
        r = requests.post(url, headers=headers, json=body, timeout=90)
        if r.status_code == 429:
            time.sleep(20)
            continue
        r.raise_for_status()
        data = r.json()
        try:
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            return ""
    return ""


def _generate(cfg, system, prompt, json_mode=False, temperature=0.1):
    backend = getattr(cfg, "SCORER_BACKEND", "ollama").lower()
    if backend == "gemini":
        try:
            out = _gemini_generate(cfg, system, prompt, json_mode, temperature)
            if not out:
                raise RuntimeError("Gemini boş yanıt")
            if getattr(cfg, "SLEEP_BETWEEN_SCORES", 0):
                time.sleep(cfg.SLEEP_BETWEEN_SCORES)
            return out
        except Exception:
            # Gemini limiti doldu / hata -> yerel Ollama'ya düş (durmasın)
            if getattr(cfg, "GEMINI_FALLBACK_TO_OLLAMA", True):
                return _ollama_generate(cfg, system, prompt, json_mode, temperature)
            raise
    return _ollama_generate(cfg, system, prompt, json_mode, temperature)


# ----------------------------------------------------------------------
# Genel API
# ----------------------------------------------------------------------
def score_job(job, cfg):
    prompt = TEMPLATE.format(
        profile=cfg.PROFILE.strip(),
        locations=", ".join(cfg.PREFERRED_LOCATIONS),
        language=cfg.LANGUAGE_PREFERENCE,
        title=job["title"], company=job["company"] or "—",
        location=job["location"] or "—", source=job["source"],
        description=job["description"] or "—",
    )
    try:
        raw = _generate(cfg, SYSTEM, prompt, json_mode=True, temperature=0.1)
        parsed = _extract_json(raw) or {}
        score = max(0, min(100, int(float(parsed.get("score", 0)))))
        reason = str(parsed.get("reason", "")).strip()[:300]
        skill_gap = str(parsed.get("skill_gap", "")).strip()[:200]
        return score, reason, skill_gap
    except Exception as ex:
        return -1, f"puanlama hatası: {ex}", ""


def generate_cover_letter(job, cfg):
    prompt = (
        "CANDIDATE BACKGROUND (may be written in Turkish — but you must WRITE IN ENGLISH):\n"
        f"{cfg.PROFILE.strip()}\n\n"
        f"JOB POSTING:\nTitle: {job['title']}\nCompany: {job['company']}\n"
        f"Description: {job['description']}\n\n"
        "Write the 4-6 sentence English cover-letter introduction now."
    )
    try:
        return _generate(cfg, COVER_SYSTEM, prompt, json_mode=False, temperature=0.4).strip()
    except Exception as ex:
        return f"(ön yazı üretilemedi: {ex})"


# ----------------------------------------------------------------------
# Hazırlık kontrolleri
# ----------------------------------------------------------------------
def check_backend(cfg):
    """Seçili motor kullanıma hazır mı? (True/False, mesaj)"""
    backend = getattr(cfg, "SCORER_BACKEND", "ollama").lower()
    if backend == "gemini":
        if not cfg.GEMINI_API_KEY or "BURAYA" in cfg.GEMINI_API_KEY:
            return False, "Gemini seçili ama GEMINI_API_KEY girilmemiş (config.py)."
        # Anahtar/model geçerli mi? HTTP hatası (yanlış anahtar/model) varsa yakalanır.
        # Boş metin dönerse sorun değil (gerçek puanlama JSON modunda çalışıyor).
        try:
            _gemini_generate(cfg, "Reply with OK.", "ping", False, 0.0)
            return True, f"Gemini · model: {cfg.GEMINI_MODEL}"
        except Exception as ex:
            msg = str(ex)[:200]
            return False, (f"Gemini test çağrısı başarısız: {msg}\n"
                           f"  → Anahtar yanlış olabilir ya da model adı ('{cfg.GEMINI_MODEL}') desteklenmiyor.\n"
                           f"  → Geçici olarak config.py'de SCORER_BACKEND='ollama' yapabilirsin.")
    # ollama
    try:
        r = requests.get(f"{cfg.OLLAMA_URL}/api/tags", timeout=10)
        models = [m.get("name", "").split(":")[0] for m in r.json().get("models", [])]
        if cfg.OLLAMA_MODEL.split(":")[0] not in models:
            return False, f"'{cfg.OLLAMA_MODEL}' modeli yok. Çözüm: ollama pull {cfg.OLLAMA_MODEL}"
        return True, f"Ollama · model: {cfg.OLLAMA_MODEL}"
    except Exception as ex:
        return False, f"Ollama'ya bağlanılamadı: {ex}"
