#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
İŞ & PhD BULUCU  —  ana script
Kaynaklardan ilan çeker -> filtreler -> Ollama ile puanlar -> Gmail ile özet yollar.

Kullanım:
    python3 main.py            # normal çalıştırma (mail atar)
    python3 main.py --test     # mail atmadan dener, onizleme.html üretir
    python3 main.py --applied  # "başvurdum" işaretleme aracı
"""
import csv
import datetime as dt
import hashlib
import json
import os
import sys

import config as cfg
import sources
import scorer
import emailer
import embeddings

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "data")
SEEN_FILE = os.path.join(DATA_DIR, "seen.json")
APPLIED_FILE = os.path.join(DATA_DIR, "applied.json")
HISTORY_CSV = os.path.join(DATA_DIR, "history.csv")


def job_id(job):
    base = (job["url"] or (job["title"] + job["company"])).strip().lower()
    return hashlib.sha1(base.encode("utf-8")).hexdigest()[:16]


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def keyword_ok(job):
    if not cfg.KEYWORDS:
        return True
    blob = (job["title"] + " " + job["description"]).lower()
    return any(k.lower() in blob for k in cfg.KEYWORDS)


def negative_title(job):
    """Başlıkta istenmeyen bir kelime varsa True (ilan elenir)."""
    neg = getattr(cfg, "NEGATIVE_TITLE_KEYWORDS", [])
    title = job["title"].lower()
    return any(k.lower() in title for k in neg)


# Almanca-dil tespiti için sık geçen Almanca kelimeler
_GERMAN_WORDS = [
    " und ", " der ", " die ", " das ", " für ", " mit ", " wir ", " sie ",
    " ein ", " eine ", " sind ", " werden ", " bei ", " auf ", " im ", " zu ",
    " als ", " nicht ", " oder ", " von ", " des ", " dem ", " den ", " uns ",
    "aufgaben", "kenntnisse", "erfahrung", "fähigkeiten", "abgeschlossen",
    "bewerbung", "unbefristet", "mitarbeiter", "kunden", "unternehmen",
]


def looks_german(job):
    """Metinde yeterince Almanca kelime varsa True (iş dili Almanca)."""
    if not getattr(cfg, "DROP_GERMAN_ONLY", False):
        return False
    blob = " " + (job["title"] + " " + job["description"]).lower() + " "
    hits = sum(blob.count(w) for w in _GERMAN_WORDS)
    return hits >= 5


def is_phd(job):
    """Başlık/açıklama PhD/doktora sinyali içeriyor mu?"""
    sig = getattr(cfg, "PHD_SIGNALS", [])
    blob = (job["title"] + " " + job["description"]).lower()
    return any(s in blob for s in sig)


def location_ok(job):
    """Konum Almanya/remote/Avrupa mı? Konum boşsa elenmez."""
    if not getattr(cfg, "GERMANY_LOCATION_ONLY", False):
        return True
    loc = (job.get("location") or "").lower().strip()
    if not loc:
        return True  # konum bilinmiyor -> puanlayıcıya bırak
    return any(t in loc for t in cfg.LOCATION_ALLOW)


def fresh_enough(job):
    if job.get("posted") is None:
        return True
    age = dt.datetime.now() - job["posted"]
    return age.days <= cfg.MAX_AGE_DAYS


def append_history(matches):
    os.makedirs(DATA_DIR, exist_ok=True)
    new_file = not os.path.exists(HISTORY_CSV)
    with open(HISTORY_CSV, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["tarih", "puan", "baslik", "sirket", "konum", "kaynak", "url", "gerekce", "eksik_beceri"])
        today = dt.date.today().isoformat()
        for m in matches:
            w.writerow([today, m["score"], m["title"], m["company"], m["location"],
                        m["source"], m["url"], m["reason"], m.get("skill_gap", "")])


def applied_tool():
    applied = load_json(APPLIED_FILE, {})
    print("Başvurduğun ilanın URL'sini yapıştır (boş Enter = çık):")
    while True:
        url = input("> ").strip()
        if not url:
            break
        jid = hashlib.sha1(url.lower().encode("utf-8")).hexdigest()[:16]
        applied[jid] = {"url": url, "date": dt.date.today().isoformat()}
        save_json(APPLIED_FILE, applied)
        print(f"  ✓ kaydedildi. Bu ilan bir daha mail'e gelmeyecek. (toplam {len(applied)})")


def run(test_mode=False):
    print("=" * 60)
    print(f"İŞ & PhD BULUCU  —  {dt.datetime.now():%Y-%m-%d %H:%M}")
    print("=" * 60)

    ok, msg = scorer.check_backend(cfg)
    if not ok:
        print(f"HATA: {msg}")
        sys.exit(1)
    print(f"Puanlama motoru: {msg}\n")

    print("Kaynaklar taranıyor...")
    raw = sources.collect_all(cfg)
    if cfg.SOURCES.get("company_boards"):
        raw += sources.fetch_company_boards(cfg.COMPANY_BOARDS)
    print(f"Toplam ham ilan: {len(raw)}\n")

    # Anlamsal eşleştirme hazırlığı (opsiyonel)
    profile_emb = None
    if getattr(cfg, "SEMANTIC_MATCHING", False) and embeddings.check_embed_model(cfg):
        profile_emb = embeddings.get_embedding(cfg.PROFILE, cfg)
        if profile_emb:
            print(f"Anlamsal eşleştirme açık · model: {cfg.EMBED_MODEL}")
    elif getattr(cfg, "SEMANTIC_MATCHING", False):
        print(f"(Not: '{cfg.EMBED_MODEL}' kurulu değil — anlamsal eşleştirme atlandı. "
              f"Açmak için: ollama pull {cfg.EMBED_MODEL})")

    seen = load_json(SEEN_FILE, {})
    applied = load_json(APPLIED_FILE, {})
    candidates, ids_this_run = [], set()
    dropped_neg = 0
    dropped_de = 0
    dropped_loc = 0
    semantic_caught = 0
    for job in raw:
        jid = job_id(job)
        if jid in ids_this_run or jid in seen or jid in applied:
            continue
        if not fresh_enough(job):
            continue
        phd = is_phd(job)           # PhD'ler bazı filtrelerden muaf (her dilde yakala)
        if negative_title(job):     # >>> kesin eleme (istenmeyen başlık) <<<
            dropped_neg += 1
            continue
        if looks_german(job) and not phd:   # >>> Almanca-dil ilanı ele (PhD hariç) <<<
            dropped_de += 1
            continue
        if not location_ok(job):    # >>> Almanya/remote dışı ele (PhD dahil) <<<
            dropped_loc += 1
            continue
        # PhD ise her zaman geç; değilse anahtar kelime/anlamsal benzerliğe bak.
        if not phd and not keyword_ok(job):
            if profile_emb is None:
                continue
            jemb = embeddings.get_embedding(job["title"] + ". " + job["description"], cfg)
            sim = embeddings.cosine(profile_emb, jemb)
            if sim < cfg.SEMANTIC_THRESHOLD:
                continue
            semantic_caught += 1
            job["_semantic"] = round(sim, 2)
        ids_this_run.add(jid)
        job["_id"] = jid
        candidates.append(job)
    print(f"İstenmeyen başlık elendi: {dropped_neg} · Almanca ilan elendi: {dropped_de} · "
          f"Konum (Almanya/remote dışı) elendi: {dropped_loc}")
    if profile_emb is not None:
        print(f"Anlamsal yakalanan (kelime tutmadığı halde): {semantic_caught}")
    print(f"Puanlanacak yeni aday: {len(candidates)}\n")

    # Çalıştırma başına puanlama sınırı (özellikle Gemini ücretsiz limiti için)
    cap = getattr(cfg, "MAX_SCORE_PER_RUN", 0)
    to_score = candidates[:cap] if cap and len(candidates) > cap else candidates
    if to_score is not candidates:
        print(f"(Not: {len(candidates)} adaydan ilk {cap} tanesi puanlanıyor — limit koruması. "
              f"Kalanlar sonraki çalıştırmada.)")

    matches = []
    for i, job in enumerate(to_score, 1):
        score, reason, gap = scorer.score_job(job, cfg)
        if score < 0:
            continue
        print(f"  [{i}/{len(candidates)}] {score:>3}/100  {job['title'][:55]}")
        if score >= cfg.SCORE_THRESHOLD:
            job["score"], job["reason"], job["skill_gap"] = score, reason, gap
            matches.append(job)

    matches.sort(key=lambda m: m["score"], reverse=True)
    matches = matches[: cfg.MAX_RESULTS_IN_EMAIL]
    print(f"\nEşik ({cfg.SCORE_THRESHOLD}) üstü eşleşme: {len(matches)}")

    cover_letters = []
    if cfg.COVER_LETTER_FOR_TOP > 0 and matches:
        for m in matches[: cfg.COVER_LETTER_FOR_TOP]:
            print(f"  ✍️  ön yazı: {m['title'][:50]}")
            cover_letters.append({
                "title": m["title"], "company": m["company"],
                "text": scorer.generate_cover_letter(m, cfg),
            })

    stats = {"scanned": len(raw), "new": len(candidates),
             "matched": len(matches), "threshold": cfg.SCORE_THRESHOLD}

    # Görülenleri ve geçmişi SADECE iş bittikten sonra kaydeden yardımcı.
    # Böylece mail gönderilemezse ilanlar "görüldü" sayılmaz, sonraki çalıştırmada tekrar denenir.
    def _commit():
        if matches:
            append_history(matches)
        s = dict(seen)
        for job in to_score:   # sadece bu çalıştırmada gerçekten PUANLANANLAR işaretlenir
            s[job["_id"]] = {"title": job["title"], "date": dt.date.today().isoformat()}
        cutoff = (dt.date.today() - dt.timedelta(days=90)).isoformat()
        s = {k: v for k, v in s.items() if v.get("date", "9999") >= cutoff}
        save_json(SEEN_FILE, s)

    html_body = emailer.build_html(matches, cover_letters, stats)
    if test_mode:
        out = os.path.join(HERE, "onizleme.html")
        with open(out, "w", encoding="utf-8") as f:
            f.write(html_body)
        print(f"\n[TEST] Mail atılmadı (görülenler kaydedilmedi). Önizleme: {out}")
        return

    if not matches and not cfg.SEND_EMAIL_IF_EMPTY:
        _commit()  # puanlanıp elenenleri işaretle (tekrar puanlanmasın)
        print("\nYeni eşleşme yok — mail atlanıyor (SEND_EMAIL_IF_EMPTY=False).")
        return

    subject = f"🎯 {len(matches)} yeni iş/PhD eşleşmesi — {dt.date.today():%d.%m.%Y}"
    try:
        emailer.send_email(cfg, subject, html_body)
    except Exception as ex:
        print(f"\nHATA: mail gönderilemedi: {ex}")
        print("(İlanlar 'görüldü' olarak KAYDEDİLMEDİ — düzeltince tekrar denenecek.)")
        sys.exit(1)
    _commit()  # mail başarıyla gittikten SONRA kaydet
    print(f"\n✓ Mail gönderildi -> {cfg.EMAIL_TO}")


def weekly_summary(test_mode=False):
    """Son 7 günün eşleşmelerini history.csv'den okuyup özet mail atar."""
    rows = []
    if os.path.exists(HISTORY_CSV):
        cutoff = (dt.date.today() - dt.timedelta(days=7)).isoformat()
        with open(HISTORY_CSV, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("tarih", "") >= cutoff:
                    rows.append(r)
    rows.sort(key=lambda r: int(r.get("puan", 0) or 0), reverse=True)
    html = emailer.build_weekly_html(rows)
    if test_mode:
        out = os.path.join(HERE, "haftalik_onizleme.html")
        with open(out, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"[TEST] Haftalık önizleme: {out}")
        return
    try:
        emailer.send_email(cfg, f"📊 Haftalık iş/PhD özeti — {dt.date.today():%d.%m.%Y}", html)
        print(f"✓ Haftalık özet gönderildi -> {cfg.EMAIL_TO} ({len(rows)} ilan)")
    except Exception as ex:
        print(f"HATA: haftalık özet gönderilemedi: {ex}")
        sys.exit(1)


if __name__ == "__main__":
    try:
        if "--applied" in sys.argv:
            applied_tool()
        elif "--weekly" in sys.argv:
            weekly_summary(test_mode="--test" in sys.argv)
        else:
            run(test_mode="--test" in sys.argv)
    except SystemExit:
        raise  # beklenen çıkışlar (mail hatası vb.) — zaten mesaj verildi
    except Exception as ex:
        # Beklenmedik çökme: kısa bir uyarı maili at (ERROR_ALERT açıksa)
        import traceback
        tb = traceback.format_exc()
        print("BEKLENMEDİK HATA:\n" + tb)
        if getattr(cfg, "ERROR_ALERT", False) and "--test" not in sys.argv:
            try:
                emailer.send_error(cfg, tb)
                print("(Uyarı maili gönderildi.)")
            except Exception:
                pass
        sys.exit(1)
