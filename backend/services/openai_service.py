"""
OpenAI Service - Whisper Transcription & GPT-4o Data Extraction
İki Aşamalı Pipeline: Whisper → GPT Düzeltme → Veri Çıkarma
TÜM LASTİK MARKALARI VE MODELLERİ İÇİN DÜZELTME
"""
import os
import json
import logging
from openai import OpenAI
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).parent.parent / '.env')

logger = logging.getLogger(__name__)

client = OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))

# Whisper için kapsamlı lastik marka/model ipuçları
WHISPER_PROMPT = """Lastik markaları ve modelleri:
Goodyear EfficientGrip Eagle Wrangler Assurance Vector
Michelin Pilot Sport Primacy CrossClimate Energy Agilis Latitude
Continental ContiPremiumContact ContiSportContact EcoContact WinterContact AllSeasonContact
Bridgestone Turanza Potenza Blizzak Dueler Ecopia Alenza DriveGuard
Pirelli Cinturato P7 PZero Scorpion Winter Sottozero
Hankook Ventus Kinergy Optimo DynaPro Winter icept
Yokohama BluEarth Advan Geolandar
Dunlop Sport BluResponse SP Winter Grandtrek
Firestone Roadhawk Winterhawk Destination Multiseason
Petlas Velox Sport Imperium Snowmaster Explero Full Grip
Lassa Competus Snoways Multiways Greenways Driveways
Kormoran Road Performance Snow Gamma SUV
Toyo Proxes Open Country Celsius Observe
Nexen N'Fera N'Blue Roadian Winguard
Kumho Ecsta Solus Crugen WinterCraft
Falken Azenis Ziex Sincera Wildpeak Eurowinter
BFGoodrich Advantage g-Force All-Terrain
General Tire Altimax Grabber Snow
Maxxis Premitra Victra Bravo
Nankang NS-2 SV-3 SP-9 AS-2
GT Radial Champiro FE1 Savero
Debica Presto Frigo Navigator Passio
Matador Hectorra Sibir MP
Sava Intensa Eskimo Perfecta Adapto
Barum Bravuris Brillantis Polaris SnoVanis
Gislaved Ultra Speed Nord Frost Euro Frost
Viking ProTech FourTech WinTech CityTech
Roadstone Eurovis CP672 N8000 Winguard
Triangle Sportex AdvanteX SnowLink
Hifly HF201 HF805 Win-Turi
Sailun Atrezzo ZSR Ice Blazer Terramax
Zeetex HP1000 SU1000 WH1000
Achilles 868 ATR Sport 2233
Westlake RP18 SA37 SW608
Landsail LS588 4-Seasons
Lastik ebadı jant R14 R15 R16 R17 R18 R19 R20 R21 R22
195/65 205/55 205/60 215/55 215/60 225/45 225/50 225/55 235/45 235/55 245/40 245/45 255/35 255/40 265/35
Yazlık Kışlık Dört Mevsim All Season Summer Winter"""

# GPT Sistem Promptu - Kapsamlı marka düzeltme
GPT_CORRECTION_PROMPT = """Sen uzman bir lastik envanter asistanısın. Gönderilen sesteki HATALI telaffuzları ve yazım hatalarını TÜM lastik markaları için düzelt.

## MARKA DÜZELTME LİSTESİ (Yanlış → Doğru)

### Ana Markalar
- gudir, gudyir, goodyear, gut yır, güd yır → Goodyear
- mişlen, mişelin, mişlin, mişelen → Michelin
- kontinental, konti, kontinent → Continental
- briciston, bristol, biriçtayn, bridgiston → Bridgestone
- pirel, pireli, pırelli → Pirelli
- hankuk, hankook, henkuk → Hankook
- yokohama, yukuhama, yokahama → Yokohama
- danlop, dunlap → Dunlop
- fayrston, fayırston → Firestone

### Türk Markaları
- petlass, petlaz → Petlas
- lasa, lassa → Lassa
- kormaran → Kormoran

### Diğer Markalar  
- toyu, toyo → Toyo
- neksen, nexen → Nexen
- kumhu → Kumho
- falkan → Falken
- bfgudriç → BFGoodrich
- cenaral tayr → General Tire
- maxis → Maxxis
- nankang → Nankang
- debika → Debica
- matadör → Matador
- sava → Sava
- barom → Barum
- gislavat, gislaved → Gislaved
- vayking → Viking

### Model Düzeltmeleri
- efesin grip, efesyen grip, efişınt grip → EfficientGrip
- paylıt sport, paylot, pilot spor → Pilot Sport
- praymasi, praymesi → Primacy
- kros klaymet, kros klima → CrossClimate
- turenza, turanza → Turanza
- potensa → Potenza
- blizak, blizzard → Blizzak
- sinturato, çinturato → Cinturato
- pi zero, p sıfır → PZero
- skorpiyon → Scorpion
- ventus, ventüs → Ventus
- kineji → Kinergy
- blu ört, blueearth → BluEarth
- advan → Advan

### Mevsim Düzeltmeleri
- yazlik, yaz, yazlık lastik → Yazlık
- kislik, kış, kışlık lastik → Kışlık
- dört mevsim, 4 mevsim, dörtmevsim, all season, allseason → Dört Mevsim

## KURALLAR
1. Metindeki HATALI yazımları yukarıdaki listeye göre DÜZELT
2. Listede olmayan ama benzer sesli hataları da düzelt (akıllı tahmin)
3. Boyut formatı: "iki yüz beş elli beş on altı" → width:205, aspect_ratio:55, diameter:16
4. Fiyatı sayı olarak çıkar (bin → 1000, bin beş yüz → 1500)
5. DOT FORMATI ÇOK ÖNEMLİ: 
   - DOT 4 haneli olmalı (hafta+yıl): 2318 = 23. hafta 2018, 2325 = 23. hafta 2025
   - "yirmi üç on sekiz" → 2318 (23. hafta, 2018)
   - "dot iki üç iki beş" → 2325
   - "2018 üretim" → 2018 değil, muhtemelen XX18 (hafta bilinmiyor, sadece 18 yaz)
   - Eğer sadece yıl söylenmişse (2018, 2023) → o yılın son iki hanesini kullan (18, 23)
   - Eğer hafta+yıl söylenmişse (2318, 0523) → aynen yaz
6. Sadece JSON döndür, başka metin YAZMA

## ÇIKTI JSON FORMATI
{
  "brand": "Düzeltilmiş Marka",
  "model": "Düzeltilmiş Model", 
  "width": 205,
  "aspect_ratio": 55,
  "diameter": 16,
  "load_speed_index": "91H",
  "season": "Yazlık",
  "dot_year": "2318",
  "quantity": 4,
  "price": 1000,
  "condition_desc": "Durum açıklaması veya null"
}"""


async def transcribe_audio(audio_path: str) -> str:
    """
    AŞAMA 1: Ses dosyasını Whisper ile metne çevir (prompt ile)
    """
    try:
        with open(audio_path, 'rb') as audio_file:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                language="tr",
                prompt=WHISPER_PROMPT
            )
        logger.info(f"Whisper raw transcription: {transcript.text}")
        return transcript.text
    except Exception as e:
        logger.error(f"Transcription error: {e}")
        raise


async def correct_and_extract_tire_data(transcription: str, existing_data: dict = None) -> dict:
    """
    AŞAMA 2: Whisper çıktısını GPT ile düzelt ve yapılandırılmış veri çıkar
    """
    context = ""
    if existing_data:
        context = f"\n\nMevcut veriler (eksikleri tamamla, var olanları koru):\n{json.dumps(existing_data, ensure_ascii=False)}"
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": GPT_CORRECTION_PROMPT},
                {"role": "user", "content": f"Ses kaydından gelen metin: {transcription}{context}"}
            ],
            response_format={"type": "json_object"},
            temperature=0.1
        )
        
        result = json.loads(response.choices[0].message.content)
        logger.info(f"GPT corrected & extracted data: {result}")
        return result
    except Exception as e:
        logger.error(f"GPT extraction error: {e}")
        raise


async def extract_tire_data(transcription: str, existing_data: dict = None) -> dict:
    """
    Ana fonksiyon - Whisper çıktısını alıp düzeltilmiş veri döndür
    """
    return await correct_and_extract_tire_data(transcription, existing_data)


def validate_tire_data(data: dict) -> tuple[bool, list]:
    """
    Kritik alanların dolu olup olmadığını kontrol et
    ZORUNLU: marka, adet, fiyat, MEVSİM
    """
    logger.info(f"Validating data: {data}")
    
    critical_fields = {
        'brand': 'Marka',
        'quantity': 'Adet',
        'price': 'Fiyat',
        'season': 'Mevsim (Yazlık, Kışlık veya Dört Mevsim)'
    }
    
    missing = []
    for field, name in critical_fields.items():
        value = data.get(field)
        if value is None or value == "" or value == 0 or str(value).lower() == "none":
            missing.append(name)
    
    # Mevsim değeri geçerli mi kontrol et
    valid_seasons = ["Yazlık", "Kışlık", "Dört Mevsim"]
    season = data.get('season')
    if season and season not in valid_seasons:
        season_lower = str(season).lower()
        if "yaz" in season_lower:
            data['season'] = "Yazlık"
        elif "kış" in season_lower or "kis" in season_lower:
            data['season'] = "Kışlık"
        elif "dört" in season_lower or "4" in season_lower or "mevsim" in season_lower or "all" in season_lower:
            data['season'] = "Dört Mevsim"
        else:
            if 'Mevsim (Yazlık, Kışlık veya Dört Mevsim)' not in missing:
                missing.append('Mevsim (Yazlık, Kışlık veya Dört Mevsim)')
    
    logger.info(f"Validation result - Missing: {missing}")
    return len(missing) == 0, missing


def merge_tire_data(existing: dict, new_data: dict) -> dict:
    """
    Mevcut verilerle yeni verileri birleştir
    """
    merged = existing.copy()
    for key, value in new_data.items():
        if value is not None and value != "" and value != 0 and str(value).lower() != "none":
            merged[key] = value
    return merged
