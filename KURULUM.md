# İş & PhD Bulucu — Kurulum Rehberi

Bilgisayarında çalışan, kaynakları tarayıp ilanları **Ollama ile puanlayan** ve sana
**Gmail'den özet yollayan** tamamen ücretsiz bir sistem. Sunucu yok, abonelik yok, API ücreti yok.

**Ne yapar?** Her 6 saatte bir 11+ kaynağı (Almanya iş panoları, remote tech, şirket kariyer
sayfaları, akademik/PhD kaynakları) tarar → senin CV'ne göre 0-100 puanlar → eşik üstü **yeni**
ilanları, kısa gerekçe + "öğrenmen gereken beceri" notu + en iyi 3'üne taslak ön yazı ile mailler.

---

## Gereksinimler

- **macOS** (sende var)
- **Python 3** (Mac'te kurulu gelir; kontrol: `python3 --version`)
- **Ollama** (sende kurulu) — bir model gerekir, aşağıda
- **Gmail hesabı** + bir "Uygulama Şifresi" (2 dakika, aşağıda anlatılıyor)

---

## Adım 1 — Klasörü yerine koy

Bu klasörü (`is-phd-bulucu`) ev dizinine taşı. Terminal'de:

```bash
mv ~/Downloads/is-phd-bulucu ~/is-phd-bulucu
cd ~/is-phd-bulucu
```

> Başka bir yere koyarsan, ileride `plist` dosyasındaki yolları ona göre düzelt.

---

## Adım 2 — Python paketlerini kur

```bash
cd ~/is-phd-bulucu
pip3 install -r requirements.txt --break-system-packages
```

(Sadece iki küçük paket: `requests` ve `feedparser`.)

---

## Adım 3 — Ollama modelini indir

Hızlı ve hafif bir model öneriyorum (config'de varsayılan: `llama3.2`):

```bash
ollama pull llama3.2
```

Zaten kurulu modellerini görmek için: `ollama list`.
Farklı bir model kullanmak istersen `config.py` içindeki `OLLAMA_MODEL` değerini değiştir.

> Daha isabetli puanlama istersen `llama3.1:8b` veya `qwen2.5:7b` gibi biraz daha büyük bir model
> de kullanabilirsin (biraz daha yavaş olur). İkisi de ücretsiz.

---

## Adım 4 — Gmail Uygulama Şifresi al (ÇOK ÖNEMLİ)

Normal Gmail şifren **çalışmaz**. Google'ın "Uygulama Şifresi" özelliği gerekir:

1. https://myaccount.google.com/security adresine git
2. **2 Adımlı Doğrulama**'yı (2-Step Verification) aç (kapalıysa). Uygulama şifresi bunsuz çıkmaz.
3. https://myaccount.google.com/apppasswords adresine git
4. İsim ver (örn. "is bulucu") → **Oluştur**
5. Çıkan **16 haneli** şifreyi kopyala (örn. `abcd efgh ijkl mnop`)

Bu şifreyi `config.py` içinde `GMAIL_APP_PASSWORD` alanına yapıştır.

---

## Adım 5 — config.py'yi düzenle

`config.py` dosyasını bir metin düzenleyiciyle aç. Senin için çoğunu doldurdum; kontrol et:

- **`GMAIL_APP_PASSWORD`** → Adım 4'teki 16 haneli şifre (TEK ZORUNLU alan)
- **`PROFILE`** → CV'nden dolduruldu; istersen ince ayar yap
- **`OLLAMA_MODEL`** → indirdiğin model adı (`llama3.2`)
- **`COMPANY_BOARDS`** → takip etmek istediğin şirketleri ekle (örnekleri kendi hedeflerinle değiştir)
- **`SCORE_THRESHOLD`** → kaç puan üstü mail'e girsin (varsayılan 60). Çok ilan gelirse 70 yap.

> `COMPANY_BOARDS` nasıl doldurulur: bir şirketin kariyer sayfası `jobs.lever.co/X`,
> `boards.greenhouse.io/X` veya `jobs.ashbyhq.com/X` şeklindeyse, `token` = `X`'tir.

---

## Adım 6 — Test et (mail atmadan)

```bash
cd ~/is-phd-bulucu
python3 main.py --test
```

Bu, mail **atmaz**; bunun yerine `onizleme.html` dosyası oluşturur. Çift tıklayıp tarayıcıda aç,
mailin nasıl görüneceğini gör. Puanlama mantığını ve eşiği burada ayarla.

Hazır olunca gerçek bir çalıştırma yap (mail atar):

```bash
python3 main.py
```

Gelen kutunu kontrol et. 🎉

---

## Adım 7 — Otomatik çalıştır (her 6 saatte bir)

1. `com.bekir.isbulucu.plist` dosyasını aç. İçindeki **4 yolu** kontrol et — `~/is-phd-bulucu`
   kullandıysan zaten doğru (`/Users/bekirbozoklar/is-phd-bulucu/...`). Farklı yere koyduysan düzelt.

2. plist'i LaunchAgents klasörüne kopyala ve yükle:

```bash
cp ~/is-phd-bulucu/com.bekir.isbulucu.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.bekir.isbulucu.plist
```

3. Çalıştığını doğrula:

```bash
launchctl list | grep isbulucu
```

Artık Mac açıkken her 6 saatte bir otomatik çalışır. Sadece **yeni** ilan varsa mail gelir
(boş mail gelmez).

**Durdurmak için:**
```bash
launchctl unload ~/Library/LaunchAgents/com.bekir.isbulucu.plist
```

> Not: Bu, **senin bilgisayarında** çalışır (Ollama yerel olduğu için). Mac uyku/kapalıysa o
> çalıştırma atlanır, ama bir sonraki çalıştırmada kaçırdığı son ilanları yine yakalar.

---

## Günlük kullanım

- **Bir ilana başvurdun mu?** Şunu çalıştır, URL'yi yapıştır — o ilan bir daha mail'e gelmez:
  ```bash
  python3 main.py --applied
  ```
- **Geçmiş:** Sana mail'lenen tüm eşleşmeler `data/history.csv` dosyasında birikir
  (Excel'de açabilirsin).
- **Loglar:** Çalıştırma kayıtları `data/run.log` içinde.

---

## Sık sorunlar

| Sorun | Çözüm |
|---|---|
| `Ollama'ya bağlanılamadı` | Ollama uygulamasını aç, ya da terminalde `ollama serve` çalıştır. |
| `'llama3.2' modeli yok` | `ollama pull llama3.2` çalıştır. |
| `mail gönderilemedi` | Uygulama Şifresi yanlış/eksik. Normal şifre çalışmaz; Adım 4'ü tekrar yap. |
| Çok fazla / az ilan geliyor | `config.py` → `SCORE_THRESHOLD` değerini yükselt/düşür. |
| Belirli bir kaynak hata veriyor | Sorun değil; o kaynak atlanır, diğerleri çalışır. `SOURCES`'ten `False` yapabilirsin. |

---

## Dosyalar ne işe yarıyor?

- `config.py` — **senin ayar dosyan** (tek düzenlemen gereken yer)
- `main.py` — ana akış (topla → filtrele → puanla → mail)
- `sources.py` — kaynak çekiciler (iş panoları, RSS, şirket kariyer sayfaları)
- `scorer.py` — Ollama puanlama + ön yazı üretimi
- `emailer.py` — Gmail HTML mail
- `run.sh` — launchd'nin çağırdığı çalıştırma betiği
- `com.bekir.isbulucu.plist` — 6 saatlik otomatik zamanlayıcı
- `data/` — `seen.json`, `applied.json`, `history.csv`, loglar (otomatik oluşur)
