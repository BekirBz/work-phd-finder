# -*- coding: utf-8 -*-
"""
============================================================
  AYAR DOSYASI  —  burayı kendine göre düzenle
============================================================
Sadece bu dosyayı düzenlemen yeterli. Kod dosyalarına dokunma.
Düzenledikten sonra kaydet (Cmd+S).
"""

# ------------------------------------------------------------
# 1) PROFİLİN  —  Ollama ilanları buna göre puanlayacak
# ------------------------------------------------------------
PROFILE = """
Describe yourself / your CV here in a few sentences (English works best for the LLM).
Example: I am a [role] with [degree]. I currently work at [company] doing [what].
Skills: [list]. Work eligibility: [e.g. I hold a German work permit, no sponsorship needed].
What I want: [target roles, level, location, language]. PhD interests: [topics].
What I DON'T want: [e.g. German-only roles, senior 4+ years, sales/marketing].
"""

# Anahtar kelimeler — ilanları kabaca ön-elemek için (puanlamadan ÖNCE).
# Bir ilanın başlığı/açıklaması bunlardan EN AZ BİRİNİ içermiyorsa Ollama'ya hiç sorulmaz.
# Boş liste [] = ön-eleme yok, her şey puanlanır.
KEYWORDS = [
    # AI / ML / veri
    "machine learning", "ml engineer", "deep learning", "nlp", "llm", "large language model",
    "genai", "generative ai", "ai engineer", "ai developer", "applied ai", "applied scientist",
    "artificial intelligence", "data scien", "data engineer", "data analyst", "analytics engineer",
    "computer vision", "cv engineer", "mlops", "ml ops", "research engineer", "ai researcher",
    "prompt engineer", "rag", "foundation model", "speech", "recommender",
    # alan-spesifik AI
    "medical ai", "healthcare ai", "health ai", "clinical ai", "biomedical", "bioinformatic",
    "ai for", "ai in",
    # yazılım / backend
    "software engineer", "software developer", "backend", "back-end", "python", "python developer",
    "fastapi", "api", "full stack", "fullstack", "developer", "engineer", "platform engineer",
    # başlangıç / graduate sinyalleri (Werkstudent ve intern İSTENMİYOR — listede yok)
    "graduate", "trainee", "junior", "entry level", "entry-level",
    "associate", "early career", "new grad",
    # akademik / PhD (çok farklı isimlerde olabiliyor)
    "phd", "ph.d", "ph d", "doctoral", "doctorate", "doctoral researcher", "doctoral candidate",
    "doctoral student", "doctoral position", "doctoral fellow", "phd candidate", "phd student",
    "phd position", "phd researcher", "predoctoral", "pre-doctoral", "early stage researcher",
    "researcher", "research assistant", "research fellow", "research associate", "research scientist",
    # Almanca PhD karşılıkları
    "promotion", "promotionsstelle", "doktorand", "wissenschaftliche", "wissenschaftlicher",
    "wissenschaftliche*r", "stipendium",
]

# PhD/doktora sinyali içeren başlıklar — bunlar Almanca filtresinden MUAF tutulur
# (araştırma İngilizce olabilir; her dildeki PhD ilanını yakalamak için).
PHD_SIGNALS = [
    "phd", "ph.d", "ph d", "doctoral", "doctorate", "doktorand", "promotionsstelle",
    "predoctoral", "pre-doctoral", "early stage researcher",
    "doctoral researcher", "phd candidate", "phd student", "phd position",
]

# >>> YENİ <<< Kesin ELEME listesi (kod seviyesinde, Ollama'ya gitmeden atılır).
# Başlık bunlardan herhangi birini içeriyorsa ilan tamamen elenir. İstemediklerini buraya koy.
# Çok agresif gelirse bir satırı silerek gevşetebilirsin.
NEGATIVE_TITLE_KEYWORDS = [
    # istenmeyen seviyeler
    "intern", "internship", "praktik", "working student", "werkstudent",
    "senior", "principal", "staff ", " lead", "lead ", "director", "head of",
    "vice president", " vp ", "chief", "manager", "consultant", "consulting",
    # alakasız fonksiyonlar
    "sales", "account executive", "account manager", "marketing", "recruit",
    "human resources", "attorney", "legal", "counsel", "radiolog", "physician",
    "medical affairs", "nurse", "accountant", "controller", "customer experience",
    "customer success", "client success", "client value", "client engagement",
    " partner", "pre-sales", "presales", "brand", "content writer", "seo",
    "copywriter", "value engineer", "solution consult", "designer",
    "trustee", "handyman", "sandwich", "barista", "babysitter", "caregiver",
    "social media", "litigator", "paralegal", "bookkeeper",
]

# Tercih edilen konumlar (puanlamaya ipucu olarak verilir + remote her zaman geçerli).
PREFERRED_LOCATIONS = ["Germany", "Deutschland", "Berlin", "Munich", "München",
                       "Potsdam", "Hamburg", "Frankfurt", "Cologne", "Remote", "EU"]

# Dil tercihi (puanlama ipucu)
LANGUAGE_PREFERENCE = ("Postings with English as the working language are strongly preferred. "
                       "Roles conducted only in German should score low (German is beginner level).")

# ------------------------------------------------------------
# 2) OLLAMA AYARLARI
# ------------------------------------------------------------
OLLAMA_URL = "http://localhost:11434"
# Daha isabetli puanlama için daha güçlü bir model öneririm (ücretsiz):
#   ollama pull qwen2.5:7b      (önerilen)   ya da   ollama pull llama3.1:8b
# Küçük llama3.2 hızlıdır ama alakasız ilanları daha çok geçirir.
OLLAMA_MODEL = "llama3.2"

# ------------------------------------------------------------
# 2b) PUANLAMA MOTORU  —  "ollama" (yerel) ya da "gemini" (bulut, ücretsiz, daha kaliteli)
# ------------------------------------------------------------
# "ollama" = tamamen yerel/gizli, internet yok (model: OLLAMA_MODEL yukarıda)
# "gemini" = Google'ın ÜCRETSİZ Gemini API'si. Çok daha isabetli puanlar ve ön yazılar.
#            Gereken: internet + ücretsiz API anahtarı (https://aistudio.google.com/apikey).
#            Not: puanlanan ilan başlık/açıklaması Google'a gider.
SCORER_BACKEND = "gemini"            # anahtarı girince "gemini" yap
GEMINI_API_KEY = "BURAYA_GEMINI_ANAHTARI"
GEMINI_MODEL = "gemini-2.5-flash"    # alternatif (daha yüksek limit): "gemini-2.5-flash-lite"
# Ücretsiz limiti aşmamak için koruma (sadece gemini'de etkili):
MAX_SCORE_PER_RUN = 80               # bir çalıştırmada en fazla kaç ilan puanlansın
SLEEP_BETWEEN_SCORES = 0.5           # puanlamalar arası bekleme (saniye)
GEMINI_FALLBACK_TO_OLLAMA = True     # Gemini limiti dolarsa otomatik yerel Ollama'ya düş

# --- Anlamsal eşleştirme (embeddings) ---
# Anahtar kelime tutmasa bile CV'ne ANLAMCA yakın ilanları yakalar.
# Açmak için bir kez:  ollama pull nomic-embed-text
SEMANTIC_MATCHING = True
EMBED_MODEL = "nomic-embed-text"
# 0-1 arası benzerlik eşiği. Anahtar kelime tutmayan bir ilan, CV'ne bu kadar
# benziyorsa yine de puanlamaya alınır. Düşük olursa alakasız ilan gelir.
SEMANTIC_THRESHOLD = 0.70

# İş dili Almanca olan ilanları (metinde çok Almanca kelime varsa) tamamen ele.
# Almancan başlangıç seviyesi olduğu için bu ilanlar zaten uygun değil.
DROP_GERMAN_ONLY = True

# Konum filtresi: sadece Almanya'daki (veya remote/Avrupa) ilanları al.
# Konumu bu terimlerden birini içermeyen ilanlar elenir. Konumu boş olanlar elenmez
# (bilinmiyor -> puanlayıcıya bırakılır). PhD için Almanya dışını da istersen bunu False yap.
GERMANY_LOCATION_ONLY = True
LOCATION_ALLOW = [
    "german", "deutschland", "berlin", "münchen", "munich", "hamburg", "frankfurt",
    "köln", "cologne", "potsdam", "stuttgart", "düsseldorf", "leipzig", "dresden",
    "nuremberg", "nürnberg", "karlsruhe", "heidelberg", "bonn", "essen", "bremen",
    "hannover", "mannheim", "aachen", "freiburg", "darmstadt", "ulm",
    "remote", "europe", "emea", "eu ", "anywhere", "hybrid",
]

# 0-100 arası. Sadece bu puanın ÜSTÜNDEKİ ilanlar mail'e girer.
SCORE_THRESHOLD = 70

# Her sabah mail'de en fazla kaç ilan olsun
MAX_RESULTS_IN_EMAIL = 20

# ------------------------------------------------------------
# 3) E-POSTA AYARLARI  (Gmail)
# ------------------------------------------------------------
GMAIL_ADDRESS = "you@gmail.com"
GMAIL_APP_PASSWORD = "BURAYA_16_HANELI_UYGULAMA_SIFRESI"  # Gmail Uygulama Şifresi
EMAIL_TO = "you@gmail.com"

# ------------------------------------------------------------
# 4) KAYNAKLAR  —  istemediğini False yap
# ------------------------------------------------------------
SOURCES = {
    "remoteok":          True,
    "arbeitnow":         True,
    "weworkremotely":    True,
    "himalayas":         True,
    "berlinstartupjobs": True,
    "englishjobs":       True,
    "germantechjobs":    True,
    "jobrxiv":           True,
    "euraxess":          True,
    "academics":         True,
    "jobsacuk":          True,
    "company_boards":    True,
    "adzuna":            False,
}

# jobs.ac.uk'te aranacak PhD konuları (sadece Almanya konumlu sonuçlar tutulur)
JOBSACUK_QUERIES = ["machine learning", "artificial intelligence", "deep learning",
                    "computer vision", "natural language processing"]

# ------------------------------------------------------------
# 4b) ŞİRKET KARİYER SAYFALARI  (Greenhouse / Lever / Ashby — hepsi ücretsiz açık API)
# ------------------------------------------------------------
# Bu, en taze ve en alakalı kaynaktır. Token = kariyer sayfası URL'sindeki şirket adı:
#   Greenhouse: boards.greenhouse.io/X  -> token = X
#   Lever:      jobs.lever.co/X         -> token = X
#   Ashby:      jobs.ashbyhq.com/X      -> token = X
# Aşağıdakileri KENDİ hedef şirketlerinle değiştir. Çalışmayan otomatik atlanır.
COMPANY_BOARDS = [
    # --- DOĞRULANMIŞ, İNGİLİZCE-ÖNCELİKLİ (Almanca bilmeyenleri işe alan) şirketler ---
    {"platform": "greenhouse", "token": "celonis"},       # Münih · process mining / AI
    {"platform": "greenhouse", "token": "n26"},           # Berlin · fintech (bol backend/eng)
    {"platform": "greenhouse", "token": "getyourguide"},  # Berlin · travel tech
    {"platform": "greenhouse", "token": "huggingface"},   # remote/EU · AI/ML (NLP/LLM)
    {"platform": "greenhouse", "token": "adahealth"},     # Berlin · MEDICAL AI
    {"platform": "greenhouse", "token": "contentful"},    # Berlin · dev platform
    {"platform": "greenhouse", "token": "sumup"},         # Berlin · fintech
    {"platform": "ashby",      "token": "langfuse"},      # Berlin · LLM gözlemleme
    # --- Kendi hedeflerini buraya ekle (token = kariyer sayfası URL'sindeki şirket adı) ---
    # {"platform": "greenhouse", "token": "SENIN_SIRKETIN"},
    # {"platform": "lever",      "token": "SENIN_SIRKETIN"},
    # {"platform": "ashby",      "token": "SENIN_SIRKETIN"},
]

ADZUNA_APP_ID = ""
ADZUNA_APP_KEY = ""
ADZUNA_COUNTRY = "de"
ADZUNA_QUERY = "machine learning"

# Kaç gün geriye kadar olan ilanlar dikkate alınsın. 6 saatte bir çalıştığımız için 2 gün güvenli.
MAX_AGE_DAYS = 2

# Yeni (daha önce görülmemiş) ilan yoksa boş mail atılmasın.
SEND_EMAIL_IF_EMPTY = False

# ------------------------------------------------------------
# 5) ÖZELLİKLER
# ------------------------------------------------------------
SKILL_GAP_ANALYSIS = True        # her ilan için "şunu öğrenmen lazım" notu
COVER_LETTER_FOR_TOP = 0         # ön yazı KAPALI (token tasarrufu). İstersen 3 yap.
ERROR_ALERT = True               # çalıştırma çökerse sana kısa bir uyarı maili at
WEEKLY_SUMMARY = True            # haftalık özet maili (python3 main.py --weekly ya da haftalık plist)
