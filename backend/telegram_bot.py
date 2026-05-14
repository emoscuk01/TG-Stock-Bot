"""
Telegram Bot - Lastik Envanter Yönetim Botu
Güncellenmiş: 5 Görev Entegrasyonu
"""
import os
import logging
import asyncio
import shutil
import re
import platform
from pathlib import Path
from datetime import datetime, timezone
from telegram import Update, Bot
from telegram.ext import (
    Application, 
    CommandHandler, 
    MessageHandler, 
    ContextTypes,
    filters
)
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import aiofiles
import uuid

# Load environment
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Import services
from services.openai_service import (
    transcribe_audio, 
    extract_tire_data, 
    validate_tire_data,
    merge_tire_data
)
from services.benimpos_service import create_product

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# MongoDB connection (opsiyonel - hata verirse devam et)
mongo_url = os.environ.get('MONGO_URL')
db_name = os.environ.get('DB_NAME', 'tire_inventory')
try:
    mongo_client = AsyncIOMotorClient(mongo_url, serverSelectionTimeoutMS=5000)
    db = mongo_client[db_name]
    MONGO_ENABLED = True
except Exception as e:
    logger.warning(f"MongoDB connection failed: {e}. Continuing without MongoDB.")
    MONGO_ENABLED = False
    db = None

# Bot token
BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')

# Media directory
MEDIA_DIR = ROOT_DIR / 'media' / 'tires'
MEDIA_DIR.mkdir(parents=True, exist_ok=True)

# User session states
user_sessions = {}


def sanitize_folder_name(name: str) -> str:
    """
    Windows klasör isimlendirmesinde hata verecek karakterleri temizle
    Geçersiz karakterler: / \\ : * ? " < > |
    """
    invalid_chars = r'[/\\:*?"<>|]'
    sanitized = re.sub(invalid_chars, '-', name)
    sanitized = re.sub(r'-+', '-', sanitized)
    sanitized = sanitized.strip(' -')
    
    if not sanitized:
        sanitized = f"urun_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    return sanitized


def generate_product_name(specs: dict) -> str:
    """
    Lastik verilerinden temiz ürün adı oluştur
    """
    brand = specs.get('brand', '')
    model = specs.get('model', '')
    width = specs.get('width', '')
    aspect_ratio = specs.get('aspect_ratio', '')
    diameter = specs.get('diameter', '')
    load_speed = specs.get('load_speed_index', '')
    season = specs.get('season', '')
    
    size_str = ""
    if width and aspect_ratio and diameter:
        size_str = f"{width}-{aspect_ratio}R{diameter}"
    
    parts = [brand, model, size_str, load_speed, season]
    product_name = ' '.join(str(p) for p in parts if p and str(p).lower() != 'none')
    
    return product_name.strip()


class UserSession:
    """Kullanıcı oturumu - fotoğraf ve veri toplama durumu"""
    def __init__(self, user_id: int):
        self.user_id = user_id
        self.photos = []
        self.voice_files = []  # Tüm ses dosyaları listesi (ses_1.ogg, ses_2.ogg...)
        self.tire_data = {}
        self.session_id = str(uuid.uuid4())[:8]
        self.created_at = datetime.now(timezone.utc)
        self.awaiting_missing_info = False
        self.voice_count = 0  # Ses dosyası sayacı
    
    def reset(self):
        self.photos = []
        self.voice_files = []
        self.tire_data = {}
        self.session_id = str(uuid.uuid4())[:8]
        self.awaiting_missing_info = False
        self.voice_count = 0
    
    def add_voice(self, voice_path: str):
        """Yeni ses dosyası ekle"""
        self.voice_count += 1
        self.voice_files.append(voice_path)
        return self.voice_count


async def create_product_folder(specs: dict, photo_paths: list, voice_files: list, summary_text: str) -> dict:
    """
    media/tires klasörü altında ürün için alt klasör oluştur
    - Fotoğrafları (1.jpg-4.jpg)
    - Tüm ses dosyalarını (ses_1.ogg, ses_2.ogg...)
    - Özet txt dosyasını (lastik_ozellikleri.txt)
    """
    try:
        product_name = generate_product_name(specs)
        safe_folder_name = sanitize_folder_name(product_name)
        
        product_dir = MEDIA_DIR / safe_folder_name
        
        if product_dir.exists():
            timestamp = datetime.now().strftime('%H%M%S')
            safe_folder_name = f"{safe_folder_name}_{timestamp}"
            product_dir = MEDIA_DIR / safe_folder_name
        
        product_dir.mkdir(parents=True, exist_ok=True)
        
        # Fotoğrafları kopyala (1.jpg, 2.jpg, 3.jpg, 4.jpg)
        copied_files = []
        first_photo_path = None
        
        for idx, photo_path in enumerate(photo_paths, start=1):
            source = Path(photo_path)
            if source.exists():
                dest = product_dir / f"{idx}.jpg"
                shutil.copy2(source, dest)
                copied_files.append(str(dest))
                if idx == 1:
                    first_photo_path = str(dest)
                logger.info(f"Photo copied: {source} -> {dest}")
        
        # TÜM ses dosyalarını kopyala (ses_1.ogg, ses_2.ogg, ...)
        voice_copied = 0
        for idx, voice_path in enumerate(voice_files, start=1):
            voice_source = Path(voice_path)
            if voice_source.exists():
                voice_dest = product_dir / f"ses_{idx}.ogg"
                shutil.copy2(voice_source, voice_dest)
                voice_copied += 1
                logger.info(f"Voice copied: {voice_source} -> {voice_dest}")
        
        # GÖREV 5: Özet mesajını TXT olarak kaydet
        txt_path = product_dir / "lastik_ozellikleri.txt"
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write(summary_text)
        logger.info(f"Summary saved: {txt_path}")
        
        logger.info(f"Product folder created: {product_dir}")
        
        return {
            "success": True,
            "folder_path": str(product_dir),
            "folder_name": safe_folder_name,
            "first_photo": first_photo_path,
            "copied_files": len(copied_files),
            "voice_copied": voice_copied,
            "message": f"Klasör oluşturuldu: {safe_folder_name}"
        }
        
    except Exception as e:
        logger.error(f"Product folder creation error: {e}")
        return {
            "success": False,
            "folder_path": None,
            "first_photo": None,
            "message": f"Klasör oluşturma hatası: {str(e)}"
        }


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Bot başlatma komutu"""
    user_id = update.effective_user.id
    user_sessions[user_id] = UserSession(user_id)
    
    welcome_message = """
🚗 *Lastik Envanter Botuna Hoş Geldiniz!*

Bu bot ile lastik stokunuzu kolayca yönetebilirsiniz.

*Nasıl Kullanılır:*
1️⃣ 4 adet lastik fotoğrafı gönderin
2️⃣ Sesli mesaj ile lastik bilgilerini söyleyin:
   - Marka ve model
   - Boyut (225/45R17 gibi)
   - Hız endeksi (91V, 94W gibi)
   - *Mevsim (Yazlık, Kışlık, Dört Mevsim)* ← ZORUNLU!
   - Adet ve fiyat

*Komutlar:*
/start - Botu yeniden başlat
/done - Fotoğraf göndermeyi bitir
/cancel - İşlemi iptal et
/status - Oturum durumunu gör

Hadi başlayalım! 📸 Fotoğrafları göndermeye başlayın.
"""
    await update.message.reply_text(welcome_message, parse_mode='Markdown')


async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """İşlemi iptal et"""
    user_id = update.effective_user.id
    if user_id in user_sessions:
        user_sessions[user_id].reset()
    await update.message.reply_text("❌ İşlem iptal edildi. Yeni bir kayıt için /start yazın.")


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Oturum durumunu göster"""
    user_id = update.effective_user.id
    session = user_sessions.get(user_id)
    
    if not session:
        await update.message.reply_text("Aktif oturum yok. /start ile başlayın.")
        return
    
    status = f"""
📊 *Oturum Durumu*
━━━━━━━━━━━━━━━
📷 Fotoğraf: {len(session.photos)}/4
🎤 Ses Kaydı: {len(session.voice_files)} adet
📝 Veri: {'Var' if session.tire_data else 'Yok'}
🕐 Başlangıç: {session.created_at.strftime('%H:%M')}
"""
    await update.message.reply_text(status, parse_mode='Markdown')


async def done_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Fotoğraf göndermeyi bitir"""
    user_id = update.effective_user.id
    session = user_sessions.get(user_id)
    
    if not session or len(session.photos) == 0:
        await update.message.reply_text("⚠️ Henüz fotoğraf göndermediniz. Önce fotoğraf gönderin.")
        return
    
    await update.message.reply_text(
        f"📷 {len(session.photos)} fotoğraf alındı.\n"
        "Şimdi sesli mesaj ile lastik bilgilerini söyleyin. 🎤\n\n"
        "*ÖNEMLİ:* Mevsim bilgisini (Yazlık/Kışlık/Dört Mevsim) söylemeyi unutmayın!",
        parse_mode='Markdown'
    )


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Fotoğraf işleme"""
    user_id = update.effective_user.id
    
    if user_id not in user_sessions:
        user_sessions[user_id] = UserSession(user_id)
    
    session = user_sessions[user_id]
    
    if len(session.photos) >= 4:
        await update.message.reply_text("⚠️ Zaten 4 fotoğraf aldık. Sesli mesaj gönderin veya /cancel ile iptal edin.")
        return
    
    photo = update.message.photo[-1]
    file = await context.bot.get_file(photo.file_id)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"{session.session_id}_{timestamp}_{len(session.photos)+1}.jpg"
    filepath = MEDIA_DIR / filename
    
    await file.download_to_drive(filepath)
    session.photos.append(str(filepath))
    
    count = len(session.photos)
    if count < 4:
        await update.message.reply_text(f"📷 {count}/4 fotoğraf alındı. Devam edin...")
    else:
        await update.message.reply_text(
            "✅ *4 fotoğraf tamamlandı!*\n\n"
            "Şimdi sesli mesaj ile lastik bilgilerini söyleyin. 🎤\n\n"
            "*ÖNEMLİ:* Mevsim bilgisini söylemeyi unutmayın!\n"
            "_(Yazlık, Kışlık veya Dört Mevsim)_",
            parse_mode='Markdown'
        )


async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Sesli mesaj işleme - Tüm ses dosyalarını kaydet"""
    user_id = update.effective_user.id
    session = user_sessions.get(user_id)
    
    if not session:
        await update.message.reply_text("Önce /start ile başlayın.")
        return
    
    if len(session.photos) == 0 and not session.awaiting_missing_info:
        await update.message.reply_text("⚠️ Önce fotoğraf gönderin!")
        return
    
    await update.message.reply_text("🎤 Ses analiz ediliyor...")
    
    # Ses dosyasını indir
    voice = update.message.voice
    file = await context.bot.get_file(voice.file_id)
    
    # GÖREV 3: Ses dosyasını numaralı kaydet
    voice_num = session.add_voice("")  # Sayacı artır
    voice_filename = f"{session.session_id}_ses_{voice_num}.ogg"
    voice_path = MEDIA_DIR / voice_filename
    await file.download_to_drive(voice_path)
    
    # Ses dosyası yolunu güncelle
    session.voice_files[-1] = str(voice_path)
    
    try:
        # AŞAMA 1: Whisper ile transkript (prompt ile)
        transcription = await transcribe_audio(str(voice_path))
        await update.message.reply_text(f"📝 *Transkript:*\n_{transcription}_", parse_mode='Markdown')
        
        # AŞAMA 2: GPT ile düzeltme ve veri çıkarma
        existing_data = session.tire_data if session.awaiting_missing_info else None
        extracted = await extract_tire_data(transcription, existing_data)
        
        # Verileri birleştir
        if session.awaiting_missing_info:
            session.tire_data = merge_tire_data(session.tire_data, extracted)
        else:
            session.tire_data = extracted
        
        # Validasyon (mevsim dahil!)
        is_valid, missing_fields = validate_tire_data(session.tire_data)
        
        if not is_valid:
            session.awaiting_missing_info = True
            missing_str = ", ".join(missing_fields)
            
            # Özel mevsim uyarısı
            if "Mevsim" in missing_str:
                await update.message.reply_text(
                    f"⚠️ *Eksik Bilgiler:* {missing_str}\n\n"
                    "🌡️ *Lütfen lastiğin mevsimini sesli mesaj olarak gönderin:*\n"
                    "• Yazlık\n"
                    "• Kışlık\n"
                    "• Dört Mevsim",
                    parse_mode='Markdown'
                )
            else:
                await update.message.reply_text(
                    f"⚠️ *Eksik Bilgiler:* {missing_str}\n\n"
                    "Lütfen eksik bilgileri sesli mesaj ile gönderin.",
                    parse_mode='Markdown'
                )
            return
        
        # Kayıt işlemi
        await save_tire_record(update, session)
        
    except Exception as e:
        logger.error(f"Voice processing error: {e}")
        await update.message.reply_text(f"❌ Hata oluştu: {str(e)}")


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Metin mesajı işleme (eksik bilgi tamamlama)"""
    user_id = update.effective_user.id
    session = user_sessions.get(user_id)
    
    if not session or not session.awaiting_missing_info:
        await update.message.reply_text("Merhaba! /start ile başlayın veya fotoğraf gönderin.")
        return
    
    text = update.message.text
    logger.info(f"Processing text input: {text}")
    
    try:
        # GPT ile metin analizi
        extracted = await extract_tire_data(text, session.tire_data)
        session.tire_data = merge_tire_data(session.tire_data, extracted)
        
        # Tekrar validasyon
        is_valid, missing_fields = validate_tire_data(session.tire_data)
        
        if not is_valid:
            missing_str = ", ".join(missing_fields)
            await update.message.reply_text(
                f"⚠️ *Hala Eksik:* {missing_str}\n\n"
                "Lütfen bu bilgileri de ekleyin.",
                parse_mode='Markdown'
            )
            return
        
        # Kayıt işlemi
        await save_tire_record(update, session)
        
    except Exception as e:
        logger.error(f"Text processing error: {e}")
        await update.message.reply_text(f"❌ Hata: {str(e)}")


async def save_tire_record(update: Update, session: UserSession):
    """Lastik kaydını kaydet - MongoDB, BenimPOS, Klasör, TXT"""
    await update.message.reply_text("💾 Kayıt yapılıyor...")
    
    # MongoDB kaydı (opsiyonel)
    if MONGO_ENABLED and db is not None:
        tire_doc = {
            "id": str(uuid.uuid4()),
            "status": "in_stock",
            "specs": session.tire_data,
            "photos": session.photos,
            "voice_files": session.voice_files,
            "telegram_user_id": session.user_id,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        try:
            await db.inventory.insert_one(tire_doc)
            logger.info(f"MongoDB record created: {tire_doc['id']}")
        except Exception as e:
            logger.error(f"MongoDB error: {e}")
    
    # BenimPOS kaydı (ilk fotoğraf ile)
    first_photo = session.photos[0] if session.photos else None
    benimpos_result = await create_product(session.tire_data, first_photo)
    
    if benimpos_result.get('success'):
        benimpos_barcode = benimpos_result.get('barcode')
        benimpos_status = f"✅ BenimPOS: {benimpos_barcode}"
    else:
        benimpos_status = f"⚠️ BenimPOS: {benimpos_result.get('error', 'Bağlantı hatası')}"
    
    # Özet mesaj oluştur
    specs = session.tire_data
    size = f"{specs.get('width', '-')}/{specs.get('aspect_ratio', '-')}R{specs.get('diameter', '-')}"
    
    # GÖREV 5: Bu özet hem Telegram'a gidecek hem TXT olarak kaydedilecek
    summary_text = f"""✅ KAYIT BAŞARILI!
━━━━━━━━━━━━━━━━━
🏷️ {specs.get('brand', '-')} {specs.get('model', '-')}
📐 Boyut: {size} {specs.get('load_speed_index', '-')}
🌡️ Mevsim: {specs.get('season', '-')}
📅 DOT: {specs.get('dot_year', '-')}
📦 Adet: {specs.get('quantity', '-')}
💰 Fiyat: {specs.get('price', '-')} TL
━━━━━━━━━━━━━━━━━
📷 {len(session.photos)} fotoğraf kaydedildi
🎤 {len(session.voice_files)} ses kaydı kaydedildi
{benimpos_status}
"""
    
    # Ürün klasörü oluştur (fotoğraflar + TÜM ses dosyaları + TXT)
    folder_result = await create_product_folder(
        session.tire_data, 
        session.photos, 
        session.voice_files,
        summary_text
    )
    
    if folder_result.get('success'):
        folder_status = f"📁 Klasör: {folder_result.get('folder_name')}"
    else:
        folder_status = f"⚠️ Klasör: {folder_result.get('message', 'Oluşturulamadı')}"
    
    # Final özet mesajı (Markdown olmadan - özel karakter hatası önleme)
    final_summary = f"""✅ KAYIT BAŞARILI!
━━━━━━━━━━━━━━━━━
🏷️ {specs.get('brand', '-')} {specs.get('model', '-')}
📐 Boyut: {size} {specs.get('load_speed_index', '-')}
🌡️ Mevsim: {specs.get('season', '-')}
📅 DOT: {specs.get('dot_year', '-')}
📦 Adet: {specs.get('quantity', '-')}
💰 Fiyat: {specs.get('price', '-')} TL
━━━━━━━━━━━━━━━━━
📷 {len(session.photos)} fotoğraf kaydedildi
🎤 {len(session.voice_files)} ses kaydı kaydedildi
{benimpos_status}
{folder_status}

Yeni kayıt için /start yazın.
"""
    await update.message.reply_text(final_summary)
    
    # Oturumu sıfırla
    session.reset()


def run_bot():
    """Botu çalıştır"""
    logger.info("Starting Telegram Bot...")
    
    app = Application.builder().token(BOT_TOKEN).build()
    
    # Handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("cancel", cancel_command))
    app.add_handler(CommandHandler("status", status_command))
    app.add_handler(CommandHandler("done", done_command))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.VOICE, handle_voice))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    
    logger.info("Bot is running...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    run_bot()
