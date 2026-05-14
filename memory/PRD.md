# Lastik Envanter Yönetim Botu - PRD

## Orijinal Problem Statement
Telegram botu ile lastik envanteri yönetimi. Kullanıcı 4 fotoğraf + sesli mesaj gönderir. Bot, Whisper ile ses transkripti, GPT-4o ile veri çıkarımı yapar, eksik alanları kontrol eder, MongoDB ve BenimPOS'a kaydeder.

## Mimari
- **Backend:** FastAPI + Python
- **Database:** MongoDB
- **Telegram Bot:** python-telegram-bot v22+
- **AI:** OpenAI Whisper (transkript) + GPT-4o (veri çıkarımı)
- **Frontend:** React + Shadcn UI + Tailwind
- **ERP:** BenimPOS API entegrasyonu

## Kullanıcı Personaları
1. **Lastik Dükkanı Sahibi:** Stok takibi, fiyat yönetimi
2. **Satış Personeli:** Hızlı kayıt ekleme, arama

## Temel Gereksinimler
- [x] Telegram bot ile fotoğraf toplama (4 adet)
- [x] Sesli mesaj transkripti (Whisper)
- [x] GPT-4o ile yapılandırılmış veri çıkarımı
- [x] Eksik alan validasyonu (marka, hız endeksi, DOT, adet, fiyat)
- [x] MongoDB'ye kayıt
- [x] BenimPOS API entegrasyonu
- [x] Web Dashboard (istatistikler, grafikler)
- [x] Envanter listesi (arama, filtreleme, sayfalama)
- [x] Excel/CSV export
- [x] Docker Compose yapılandırması

## Uygulanan Özellikler (17 Şubat 2026)
- Backend API: FastAPI ile tüm CRUD işlemleri
- Dashboard: İstatistik kartları, marka/mevsim grafikleri
- Envanter: Tablo görünümü, arama, filtre, detay modal
- Export: Excel ve CSV indirme
- Docker: Bot, API, MongoDB, Mongo Express servisleri

## Öncelikli Backlog
### P0 (Kritik)
- [ ] Telegram bot'u ayrı servis olarak çalıştırma
- [ ] Gerçek BenimPOS API test etme

### P1 (Yüksek)
- [ ] Fotoğraf önizleme modal'da
- [ ] Stok düzenleme özelliği
- [ ] Toplu stok güncelleme

### P2 (Orta)
- [ ] Sahibinden.com bot entegrasyonu
- [ ] Fiyat geçmişi takibi
- [ ] Bildirim sistemi

## Sonraki Adımlar
1. Telegram bot'u test et (@tire_inventory_bot)
2. Gerçek lastik verisi ekle
3. BenimPOS API bağlantısını doğrula
