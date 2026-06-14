# -*- coding: utf-8 -*-
"""Gmail SMTP ile HTML özet maili gönderir."""
import html
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def _esc(s):
    return html.escape(s or "")


def _score_color(score):
    if score >= 80:
        return "#1a7f37"
    if score >= 65:
        return "#9a6700"
    return "#57606a"


def build_html(matches, cover_letters, stats):
    rows = []
    for m in matches:
        sc = m["score"]
        gap = m.get("skill_gap", "")
        gap_html = ""
        if gap and gap.lower() not in ("yok", "none", "-", ""):
            gap_html = (f"<div style='margin-top:4px;font-size:13px;color:#8250df;'>"
                        f"📚 Öğren: {_esc(gap)}</div>")
        rows.append(f"""
        <div style="border:1px solid #d0d7de;border-radius:10px;padding:14px 16px;margin-bottom:12px;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <a href="{_esc(m['url'])}" style="font-size:16px;font-weight:600;color:#0969da;text-decoration:none;">
              {_esc(m['title'])}</a>
            <span style="background:{_score_color(sc)};color:#fff;border-radius:20px;padding:2px 10px;
              font-size:13px;font-weight:600;white-space:nowrap;margin-left:10px;">{sc}/100</span>
          </div>
          <div style="font-size:13px;color:#57606a;margin-top:4px;">
            {_esc(m['company'])} · {_esc(m['location']) or '—'} · <em>{_esc(m['source'])}</em>
          </div>
          <div style="font-size:14px;color:#24292f;margin-top:6px;">💡 {_esc(m['reason'])}</div>
          {gap_html}
          <a href="{_esc(m['url'])}" style="display:inline-block;margin-top:8px;font-size:13px;
            color:#0969da;">İlana git →</a>
        </div>""")

    cover_html = ""
    if cover_letters:
        blocks = []
        for c in cover_letters:
            blocks.append(f"""
            <div style="border-left:3px solid #8250df;padding:6px 14px;margin-bottom:14px;background:#faf8ff;">
              <div style="font-weight:600;font-size:14px;color:#24292f;">{_esc(c['title'])} — {_esc(c['company'])}</div>
              <div style="font-size:13px;color:#24292f;margin-top:6px;white-space:pre-wrap;">{_esc(c['text'])}</div>
            </div>""")
        cover_html = f"""
        <h2 style="font-size:18px;color:#24292f;margin-top:28px;">✍️ En iyi {len(cover_letters)} ilan için taslak ön yazı</h2>
        <p style="font-size:13px;color:#57606a;">Ollama'nın ürettiği başlangıç taslakları — göndermeden önce gözden geçir.</p>
        {''.join(blocks)}"""

    return f"""<!DOCTYPE html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"></head>
<body style="font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
  max-width:680px;margin:0 auto;padding:16px;color:#24292f;">
  <h1 style="font-size:22px;margin-bottom:4px;">🎯 Bugünün İş & PhD Eşleşmeleri</h1>
  <p style="font-size:13px;color:#57606a;margin-top:0;">
    {stats['scanned']} ilan tarandı · {stats['new']} yeni · {stats['matched']} eşleşme (eşik {stats['threshold']}/100)
  </p>
  {''.join(rows) if rows else "<p>Bu çalıştırmada eşik üstü yeni ilan yok.</p>"}
  {cover_html}
  <hr style="border:none;border-top:1px solid #d0d7de;margin:24px 0;">
  <p style="font-size:12px;color:#8c959f;">Bu mail senin bilgisayarında çalışan yerel iş-bulucu tarafından
  Ollama ile puanlanıp gönderildi. Ayarları config.py'den değiştirebilirsin.</p>
</body></html>"""


def build_weekly_html(rows):
    """rows: history.csv'den son 7 günün satırları (dict)."""
    items = []
    for r in rows[:50]:
        items.append(f"""
        <div style="border-bottom:1px solid #eaecef;padding:8px 0;">
          <a href="{_esc(r.get('url',''))}" style="font-weight:600;color:#0969da;text-decoration:none;">
            {_esc(r.get('baslik',''))}</a>
          <span style="color:#57606a;"> · {_esc(r.get('puan',''))}/100 · {_esc(r.get('sirket',''))}
            · {_esc(r.get('kaynak',''))} · {_esc(r.get('tarih',''))}</span>
        </div>""")
    body = "".join(items) if items else "<p>Bu hafta eşik üstü eşleşme kaydı yok.</p>"
    return f"""<!DOCTYPE html>
<html lang="tr"><head><meta charset="utf-8"></head>
<body style="font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
  max-width:680px;margin:0 auto;padding:16px;color:#24292f;">
  <h1 style="font-size:22px;">📊 Haftalık İş & PhD Özeti</h1>
  <p style="font-size:13px;color:#57606a;">Son 7 günde puanlanan {len(rows)} eşleşme (puana göre sıralı):</p>
  {body}
  <hr style="border:none;border-top:1px solid #d0d7de;margin:24px 0;">
  <p style="font-size:12px;color:#8c959f;">Detaylı geçmiş: data/history.csv</p>
</body></html>"""


def send_error(cfg, traceback_text):
    """Çalıştırma çökerse kısa bir uyarı maili."""
    html_body = f"""<!DOCTYPE html>
<html lang="tr"><head><meta charset="utf-8"></head>
<body style="font-family:-apple-system,Segoe UI,monospace;padding:16px;color:#24292f;">
  <h2 style="color:#cf222e;">⚠️ İş & PhD Bulucu — çalıştırma hatası</h2>
  <p>Son çalıştırma beklenmedik bir hatayla durdu. Detay:</p>
  <pre style="background:#f6f8fa;padding:12px;border-radius:8px;white-space:pre-wrap;
    font-size:12px;overflow:auto;">{_esc(traceback_text)}</pre>
  <p style="font-size:13px;color:#57606a;">data/run.log dosyasına da bakabilirsin.</p>
</body></html>"""
    send_email(cfg, "⚠️ İş & PhD Bulucu hata verdi", html_body)


def send_email(cfg, subject, html_body):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = cfg.GMAIL_ADDRESS
    msg["To"] = cfg.EMAIL_TO
    # ÖNEMLİ: utf-8 belirt — Türkçe karakterler ve emojiler bozulmasın
    msg.attach(MIMEText("HTML görüntüleyici gerekli.", "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    # macOS'ta Python CA sertifikaları kurulu olmayabilir -> certifi paketini kullan
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        ctx = ssl.create_default_context()
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ctx) as server:
        server.login(cfg.GMAIL_ADDRESS, cfg.GMAIL_APP_PASSWORD.replace(" ", ""))
        server.sendmail(cfg.GMAIL_ADDRESS, [cfg.EMAIL_TO], msg.as_string())
