# 🚗 Lastik Envanter Botu - Windows Kurulum Rehberi

## Gereksinimler

1. **Python 3.9+** - [python.org](https://www.python.org/downloads/) adresinden indir
2. **MongoDB** - [mongodb.com](https://www.mongodb.com/try/download/community) adresinden indir
3. **FFmpeg** (ses işleme için) - [ffmpeg.org](https://ffmpeg.org/download.html)

---

## Adım 1: Python Kurulumu

1. Python'u indir ve kur
2. Kurulum sırasında **"Add Python to PATH"** seçeneğini işaretle ✅
3. Kontrol et:
```cmd
python --version
```

---

## Adım 2: MongoDB Kurulumu

1. MongoDB Community Server'ı indir ve kur
2. Kurulum sırasında "Install MongoDB as a Service" seçeneğini işaretle
3. MongoDB Compass'ı da kurabilirsin (GUI için)

---

## Adım 3: FFmpeg Kurulumu

1. [ffmpeg.org](https://ffmpeg.org/download.html) → Windows builds → indir
2. Zip'i çıkar (örn: `C:\ffmpeg`)
3. Sistem PATH'e ekle:
   - Windows Arama → "Ortam Değişkenleri" → Path → Düzenle
   - Yeni ekle: `C:\ffmpeg\bin`

---

## Adım 4: Projeyi Klonla

```cmd
cd C:\Users\KULLANICI_ADIN\Desktop
git clone https://github.com/KULLANICI_ADIN/REPO_ADIN.git
cd REPO_ADIN
```

---

## Adım 5: Sanal Ortam Oluştur

```cmd
cd backend
python -m venv venv
venv\Scripts\activate
```

---

## Adım 6: Bağımlılıkları Yükle

```cmd
pip install python-telegram-bot openai pymongo motor python-dotenv aiofiles pydub openpyxl requests
```

---

## Adım 7: .env Dosyasını Düzenle

`backend\.env` dosyasını aç ve şu bilgileri gir:

```env
MONGO_URL=mongodb://localhost:27017
DB_NAME=tire_inventory
TELEGRAM_BOT_TOKEN=YOUR_TELEGRAM_TOKEN
OPENAI_API_KEY=YOUR_OPENAI_KEY
BENIMPOS_BRANCH_ID=YOUR_BRANCH_ID
BENIMPOS_API_KEY=YOUR_BENIMPOS_KEY
BENIMPOS_SECRET_KEY=YOUR_BENIMPOS_SECRET
```

---

## Adım 8: Botu Çalıştır

```cmd
cd backend
venv\Scripts\activate
python telegram_bot.py
```

Şu mesajı görmelisin:
```
2024-XX-XX - __main__ - INFO - Starting Telegram Bot...
2024-XX-XX - telegram.ext.Application - INFO - Application started
```

---

## Adım 9: Test Et

1. Telegram'da `@emoscuk_bot` aç
2. `/start` yaz
3. 4 fotoğraf gönder
4. Sesli mesaj gönder: "Petlas 205/55R16 91H 4 adet 1000 lira"
5. Masaüstünde `sahibinden` klasörünü kontrol et 📁

---

## Otomatik Başlatma (Opsiyonel)

Windows açılışında otomatik başlaması için:

1. `Win + R` → `shell:startup` yaz → Enter
2. Bu klasöre `start_bot.bat` dosyası oluştur:

```bat
@echo off
cd /d C:\Users\KULLANICI_ADIN\Desktop\REPO_ADIN\backend
call venv\Scripts\activate
python telegram_bot.py
```

---

## Sorun Giderme

### "python bulunamadı" hatası
- Python'u PATH'e ekle veya tam yol kullan: `C:\Python311\python.exe`

### MongoDB bağlantı hatası
- MongoDB servisinin çalıştığından emin ol:
```cmd
net start MongoDB
```

### FFmpeg hatası
- FFmpeg'in PATH'e eklendiğinden emin ol:
```cmd
ffmpeg -version
```

### Bot mesajlara yanıt vermiyor
- `.env` dosyasındaki TELEGRAM_BOT_TOKEN'ı kontrol et
- İnternet bağlantını kontrol et

---

## Klasör Yapısı

```
Desktop/
├── sahibinden/                    ← Otomatik oluşur
│   ├── Petlas 205-55R16 91H/
│   │   ├── 1.jpg
│   │   ├── 2.jpg
│   │   ├── 3.jpg
│   │   └── 4.jpg
│   └── Continental 225-45R17 94W/
│       ├── 1.jpg
│       └── ...
```

---

## Yardım

Sorun yaşarsan:
1. `telegram_bot.py` çalıştırırken hata mesajını kopyala
2. Emergent'e geri dön ve hatayı paylaş
