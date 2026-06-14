# -*- coding: utf-8 -*-
"""
Kaynaklardan ilan çeken fonksiyonlar.
Her kaynak ortak bir sözlük döndürür:
  {title, company, location, url, description, source, posted}
Her kaynak kendi içinde hata yakalar; biri çökerse diğerleri çalışmaya devam eder.
"""
import datetime as _dt
import html as _html
import re as _re

import requests

try:
    import feedparser
except ImportError:
    feedparser = None

UA = {"User-Agent": "Mozilla/5.0 (compatible; JobFinder/1.0)"}
TIMEOUT = 25


def _clean(text):
    if not text:
        return ""
    text = _re.sub(r"<[^>]+>", " ", text)
    text = _html.unescape(text)
    text = _re.sub(r"\s+", " ", text).strip()
    return text[:1200]


def _entry(title, company, location, url, description, source, posted=None):
    return {
        "title": (title or "").strip(),
        "company": (company or "").strip(),
        "location": (location or "").strip(),
        "url": (url or "").strip(),
        "description": _clean(description),
        "source": source,
        "posted": posted,
    }


# ----------------------------------------------------------------------
# JSON API kaynakları
# ----------------------------------------------------------------------
def fetch_remoteok():
    out = []
    r = requests.get("https://remoteok.com/api", headers=UA, timeout=TIMEOUT)
    data = r.json()
    for j in data:
        if not isinstance(j, dict) or "position" not in j:
            continue
        posted = None
        if j.get("date"):
            try:
                posted = _dt.datetime.fromisoformat(j["date"].replace("Z", "+00:00")).replace(tzinfo=None)
            except Exception:
                pass
        out.append(_entry(
            j.get("position"), j.get("company"),
            j.get("location") or "Remote",
            j.get("url") or j.get("apply_url"),
            (j.get("description") or "") + " " + " ".join(j.get("tags", [])),
            "RemoteOK", posted,
        ))
    return out


def fetch_arbeitnow():
    out = []
    r = requests.get("https://www.arbeitnow.com/api/job-board-api", headers=UA, timeout=TIMEOUT)
    for j in r.json().get("data", []):
        posted = None
        if j.get("created_at"):
            try:
                posted = _dt.datetime.fromtimestamp(int(j["created_at"]))
            except Exception:
                pass
        tags = " ".join(j.get("tags", []) + j.get("job_types", []))
        remote = "Remote" if j.get("remote") else ""
        out.append(_entry(
            j.get("title"), j.get("company_name"),
            (j.get("location") or "") + (" / " + remote if remote else ""),
            j.get("url"),
            (j.get("description") or "") + " " + tags,
            "Arbeitnow", posted,
        ))
    return out


def fetch_himalayas():
    out = []
    r = requests.get("https://himalayas.app/jobs/api", headers=UA, timeout=TIMEOUT)
    for j in r.json().get("jobs", []):
        posted = None
        if j.get("pubDate"):
            try:
                posted = _dt.datetime.fromtimestamp(int(j["pubDate"]))
            except Exception:
                pass
        locs = j.get("locationRestrictions") or []
        out.append(_entry(
            j.get("title"), j.get("companyName"),
            ", ".join(locs) if locs else "Remote",
            j.get("applicationLink") or j.get("guid"),
            j.get("description") or " ".join(j.get("categories", [])),
            "Himalayas", posted,
        ))
    return out


def fetch_adzuna(app_id, app_key, country="de", query="machine learning"):
    out = []
    if not app_id or not app_key:
        return out
    url = (f"https://api.adzuna.com/v1/api/jobs/{country}/search/1"
           f"?app_id={app_id}&app_key={app_key}&results_per_page=50"
           f"&what={requests.utils.quote(query)}&content-type=application/json")
    r = requests.get(url, headers=UA, timeout=TIMEOUT)
    for j in r.json().get("results", []):
        posted = None
        if j.get("created"):
            try:
                posted = _dt.datetime.fromisoformat(j["created"].replace("Z", "+00:00")).replace(tzinfo=None)
            except Exception:
                pass
        loc = (j.get("location") or {}).get("display_name", "")
        out.append(_entry(
            j.get("title"), (j.get("company") or {}).get("display_name"),
            loc, j.get("redirect_url"), j.get("description"),
            "Adzuna", posted,
        ))
    return out


# ----------------------------------------------------------------------
# RSS kaynakları
# ----------------------------------------------------------------------
def _fetch_rss(url, source, default_location=""):
    out = []
    if feedparser is None:
        return out
    r = requests.get(url, headers=UA, timeout=TIMEOUT)
    feed = feedparser.parse(r.content)
    for e in feed.entries:
        posted = None
        if getattr(e, "published_parsed", None):
            try:
                posted = _dt.datetime(*e.published_parsed[:6])
            except Exception:
                pass
        company = getattr(e, "author", "") or ""
        out.append(_entry(
            getattr(e, "title", ""), company, default_location,
            getattr(e, "link", ""),
            getattr(e, "summary", "") or getattr(e, "description", ""),
            source, posted,
        ))
    return out


def fetch_weworkremotely():
    out = []
    for cat in ["remote-programming-jobs", "remote-devops-sysadmin-jobs",
                "remote-back-end-programming-jobs", "remote-full-stack-programming-jobs"]:
        try:
            out += _fetch_rss(f"https://weworkremotely.com/categories/{cat}.rss",
                              "WeWorkRemotely", "Remote")
        except Exception:
            pass
    return out


def fetch_berlinstartupjobs():
    return _fetch_rss("https://berlinstartupjobs.com/feed/", "BerlinStartupJobs", "Berlin, Germany")


def fetch_englishjobs():
    return _fetch_rss("https://www.englishjobs.de/jobs.rss", "EnglishJobs.de", "Germany")


def fetch_germantechjobs():
    return _fetch_rss("https://germantechjobs.de/en/jobs.rss", "GermanTechJobs", "Germany")


def fetch_academics():
    out = []
    for u in ["https://www.academics.de/rss", "https://www.academics.com/rss"]:
        try:
            out += _fetch_rss(u, "academics.de (akademik)", "Germany")
        except Exception:
            pass
    return out


def fetch_jobrxiv():
    return _fetch_rss("https://jobrxiv.org/?feed=job_feed", "jobRxiv (akademik)", "")


# Almanya konum işaretleri (jobs.ac.uk sonuçlarını Almanya'ya süzmek için)
_DE_TERMS = [
    "germany", "deutschland", "berlin", "munich", "münchen", "muenchen", "hamburg",
    "frankfurt", "cologne", "köln", "koeln", "potsdam", "stuttgart", "düsseldorf",
    "duesseldorf", "leipzig", "dresden", "heidelberg", "karlsruhe", "tübingen",
    "tuebingen", "darmstadt", "aachen", "bonn", "freiburg", "saarbrücken", "jülich",
    "bremen", "hannover", "mannheim", "ulm", "erlangen", "göttingen", "goettingen",
]
# jobs.ac.uk'te PhD/araştırma sinyali içeren slug'lar
_ACAD_SLUG = ["phd", "doctoral", "studentship", "promotion", "research-associate",
              "research-fellow", "research-assistant", "postdoc"]


def fetch_jobsacuk(queries):
    """jobs.ac.uk araması; SADECE konumu Almanya olan PhD/araştırma ilanlarını döndürür."""
    out, seen = [], set()
    for q in queries:
        try:
            url = (f"https://www.jobs.ac.uk/search/?keywords={requests.utils.quote(q)}"
                   f"&sortOrder=1&pageSize=50")
            r = requests.get(url, headers=UA, timeout=TIMEOUT)
            html = r.text
            ms = list(_re.finditer(r'/job/([A-Z0-9]+)/([a-z0-9\-]+)', html))
            for i, m in enumerate(ms):
                code, slug = m.group(1), m.group(2)
                if code in seen:
                    continue
                start = m.end()
                end = ms[i + 1].start() if i + 1 < len(ms) else min(len(html), start + 1300)
                chunk = html[start:end].lower()
                if not any(s in slug for s in _ACAD_SLUG):   # sadece PhD/araştırma
                    continue
                if not any(t in chunk for t in _DE_TERMS):   # sadece Almanya konumu
                    continue
                seen.add(code)
                title = slug.replace("-", " ").strip().title()
                link = f"https://www.jobs.ac.uk/job/{code}/{slug}"
                out.append(_entry(title, "jobs.ac.uk", "Germany", link, title,
                                  "jobs.ac.uk (PhD)", None))
        except Exception as ex:
            print(f"  [jobsacuk:{q}] HATA atlandı: {ex}")
    return out


def fetch_euraxess():
    urls = [
        "https://euraxess.ec.europa.eu/jobs/search/field_research_field/computer-science-19/rss.xml",
        "https://euraxess.ec.europa.eu/jobs/search/field_country/germany-911/rss.xml",
    ]
    out = []
    for u in urls:
        try:
            out += _fetch_rss(u, "EURAXESS (akademik)", "Europe")
        except Exception:
            pass
    return out


# ----------------------------------------------------------------------
# Şirket kariyer sayfaları (Greenhouse / Lever / Ashby) — ücretsiz açık API
# ----------------------------------------------------------------------
def fetch_greenhouse(token):
    out = []
    url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"
    r = requests.get(url, headers=UA, timeout=TIMEOUT)
    data = r.json()
    if not isinstance(data, dict):
        return out
    for j in data.get("jobs", []):
        posted = None
        if j.get("updated_at"):
            try:
                posted = _dt.datetime.fromisoformat(j["updated_at"].replace("Z", "+00:00")).replace(tzinfo=None)
            except Exception:
                pass
        out.append(_entry(
            j.get("title"), token, (j.get("location") or {}).get("name", ""),
            j.get("absolute_url"), j.get("content", ""),
            f"{token} (kariyer sayfası)", posted,
        ))
    return out


def fetch_lever(token):
    out = []
    url = f"https://api.lever.co/v0/postings/{token}?mode=json"
    r = requests.get(url, headers=UA, timeout=TIMEOUT)
    data = r.json()
    if not isinstance(data, list):     # geçersiz token -> hata sözlüğü döner, atla
        return out
    for j in data:
        if not isinstance(j, dict):
            continue
        posted = None
        if j.get("createdAt"):
            try:
                posted = _dt.datetime.fromtimestamp(int(j["createdAt"]) / 1000)
            except Exception:
                pass
        cats = j.get("categories", {}) or {}
        out.append(_entry(
            j.get("text"), token, cats.get("location", ""),
            j.get("hostedUrl"),
            (j.get("descriptionPlain") or j.get("description") or ""),
            f"{token} (kariyer sayfası)", posted,
        ))
    return out


def fetch_ashby(token):
    out = []
    url = f"https://api.ashbyhq.com/posting-api/job-board/{token}?includeCompensation=false"
    r = requests.get(url, headers=UA, timeout=TIMEOUT)
    data = r.json()
    if not isinstance(data, dict):
        return out
    for j in data.get("jobs", []):
        out.append(_entry(
            j.get("title"), token, j.get("location", ""),
            j.get("jobUrl") or j.get("applyUrl"),
            j.get("descriptionPlain") or j.get("description") or "",
            f"{token} (kariyer sayfası)", None,
        ))
    return out


def fetch_company_boards(boards):
    out = []
    fns = {"greenhouse": fetch_greenhouse, "lever": fetch_lever, "ashby": fetch_ashby}
    for b in boards:
        fn = fns.get(b.get("platform"))
        if not fn or not b.get("token"):
            continue
        try:
            got = fn(b["token"])
            print(f"  [{b['platform']}:{b['token']}] {len(got)} ilan")
            out += got
        except Exception as ex:
            print(f"  [{b['platform']}:{b['token']}] HATA atlandı: {ex}")
    return out


# ----------------------------------------------------------------------
# Hepsini topla
# ----------------------------------------------------------------------
def collect_all(cfg):
    s = cfg.SOURCES
    jobs = []
    runners = [
        ("remoteok",          fetch_remoteok),
        ("arbeitnow",         fetch_arbeitnow),
        ("himalayas",         fetch_himalayas),
        ("weworkremotely",    fetch_weworkremotely),
        ("berlinstartupjobs", fetch_berlinstartupjobs),
        ("englishjobs",       fetch_englishjobs),
        ("germantechjobs",    fetch_germantechjobs),
        ("jobrxiv",           fetch_jobrxiv),
        ("euraxess",          fetch_euraxess),
        ("academics",         fetch_academics),
    ]
    for name, fn in runners:
        if not s.get(name):
            continue
        try:
            got = fn()
            print(f"  [{name}] {len(got)} ilan")
            jobs += got
        except Exception as ex:
            print(f"  [{name}] HATA atlandı: {ex}")

    if s.get("jobsacuk"):
        try:
            got = fetch_jobsacuk(getattr(cfg, "JOBSACUK_QUERIES",
                                         ["machine learning", "artificial intelligence", "deep learning"]))
            print(f"  [jobsacuk] {len(got)} Almanya PhD ilanı")
            jobs += got
        except Exception as ex:
            print(f"  [jobsacuk] HATA atlandı: {ex}")

    if s.get("adzuna"):
        try:
            got = fetch_adzuna(cfg.ADZUNA_APP_ID, cfg.ADZUNA_APP_KEY,
                               cfg.ADZUNA_COUNTRY, cfg.ADZUNA_QUERY)
            print(f"  [adzuna] {len(got)} ilan")
            jobs += got
        except Exception as ex:
            print(f"  [adzuna] HATA atlandı: {ex}")
    return jobs
