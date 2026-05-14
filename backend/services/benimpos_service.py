"""
BenimPOS API Service - ERP Integration
imgbb Image Hosting + BenimPOS Entegrasyonu
"""
import os
import requests
import logging
import base64
from dotenv import load_dotenv
from pathlib import Path
import time

load_dotenv(Path(__file__).parent.parent / '.env')

logger = logging.getLogger(__name__)

# BenimPOS API Configuration
BENIMPOS_API_URL = "https://dev.benimpos.com/api/products"
BRANCH_ID = os.environ.get('BENIMPOS_BRANCH_ID')
API_KEY = os.environ.get('BENIMPOS_API_KEY')
SECRET_KEY = os.environ.get('BENIMPOS_SECRET_KEY')

# imgbb API Configuration
IMGBB_API_KEY = os.environ.get('IMGBB_API_KEY', '58348b2a19d695e0e8d82a3387f30228')
IMGBB_UPLOAD_URL = "https://api.imgbb.com/1/upload"


def get_headers() -> dict:
    """BenimPOS API header'ları"""
    return {
        "Content-Type": "application/json",
        "branch_id": BRANCH_ID,
        "api_key": API_KEY,
        "secret_key": SECRET_KEY
    }


def upload_image_to_imgbb(image_path: str) -> str:
    """
    Görseli imgbb'ye yükle ve URL döndür
    """
    try:
        photo_path = Path(image_path)
        if not photo_path.exists():
            logger.error(f"Image not found: {image_path}")
            return None
        
        # Dosyayı base64'e çevir
        with open(photo_path, 'rb') as f:
            image_bytes = f.read()
        
        base64_str = base64.b64encode(image_bytes).decode('utf-8')
        
        # imgbb'ye yükle
        payload = {
            "key": IMGBB_API_KEY,
            "image": base64_str,
            "name": f"tire_{int(time.time())}"
        }
        
        response = requests.post(IMGBB_UPLOAD_URL, data=payload, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                image_url = result['data']['url']
                logger.info(f"Image uploaded to imgbb: {image_url}")
                return image_url
            else:
                logger.error(f"imgbb upload failed: {result}")
                return None
        else:
            logger.error(f"imgbb HTTP error: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"imgbb upload error: {e}")
        return None


async def create_product(tire_data: dict, cover_photo_path: str = None) -> dict:
    """
    BenimPOS'a yeni ürün ekle
    Görsel varsa önce imgbb'ye yükle, sonra URL'i BenimPOS'a gönder
    """
    specs = tire_data
    
    # Boyut string oluştur
    width = specs.get('width', '')
    aspect_ratio = specs.get('aspect_ratio', '')
    diameter = specs.get('diameter', '')
    size_str = f"{width}/{aspect_ratio}R{diameter}" if width else ""
    
    # Ürün adı oluştur (DOT dahil)
    brand = specs.get('brand', 'Bilinmiyor')
    model = specs.get('model', '')
    load_speed = specs.get('load_speed_index', '')
    dot_year = specs.get('dot_year', '')
    season = specs.get('season', '')
    
    # Format: Hankook Ventus Evo S1 225/50R17 94Y 2325 Yazlık
    product_name = f"{brand} {model} {size_str} {load_speed} {dot_year} {season}".strip()
    product_name = ' '.join(product_name.split())
    
    # Barkod oluştur
    barcode = f"TIRE{int(time.time())}"
    
    # Fiyat bilgileri
    sale_price = float(specs.get('price', 0))
    buying_price = 300.0
    quantity = int(specs.get('quantity', 1))
    
    # DOT bilgisi
    dot_year = specs.get('dot_year', '')
    condition = specs.get('condition_desc', '')
    note = f"DOT: {dot_year}" if dot_year else ""
    if condition:
        note += f" | {condition}"
    
    # BenimPOS API formatı
    product_data = {
        "barcode": barcode,
        "name": product_name,
        "salePrice1": sale_price,
        "salePrice1Currency": "TRY",
        "buyingPrice": buying_price,
        "buyingPriceCurrency": "TRY",
        "quantity": float(quantity),
        "taxRate": 20,
        "criticalQuantity": 4.0,
        "note": note,
        "isOnline": True
    }
    
    # Kapak fotoğrafını imgbb'ye yükle ve URL al
    image_url = None
    if cover_photo_path:
        image_url = upload_image_to_imgbb(cover_photo_path)
        if image_url:
            product_data["image"] = image_url
            logger.info(f"Image URL added to product: {image_url}")
    
    payload = {
        "processType": "add",
        "data": [product_data]
    }
    
    headers = get_headers()
    logger.info(f"BenimPOS Request: barcode={barcode}, name={product_name}, image={image_url}")
    
    try:
        response = requests.post(
            BENIMPOS_API_URL,
            headers=headers,
            json=payload,
            timeout=30
        )
        
        logger.info(f"BenimPOS Response Status: {response.status_code}")
        logger.info(f"BenimPOS Response Body: {response.text[:500]}")
        
        if response.status_code == 200:
            result = response.json()
            if result.get('status') == True:
                return {
                    "success": True, 
                    "barcode": barcode,
                    "image_url": image_url,
                    "message": result.get('message', 'Ürün eklendi'),
                    "data": result
                }
            else:
                return {
                    "success": False, 
                    "error": result.get('message', 'Bilinmeyen hata'),
                    "data": result
                }
        else:
            return {
                "success": False, 
                "error": f"HTTP {response.status_code}: {response.text[:200]}",
                "status_code": response.status_code
            }
            
    except requests.exceptions.RequestException as e:
        logger.error(f"BenimPOS connection error: {e}")
        return {"success": False, "error": str(e)}


async def update_stock(barcode: str, quantity: int) -> dict:
    """BenimPOS'ta stok güncelle"""
    payload = {
        "processType": "update",
        "data": [{"barcode": barcode, "quantity": float(quantity)}]
    }
    
    try:
        response = requests.post(
            BENIMPOS_API_URL,
            headers=get_headers(),
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            return {"success": result.get('status', False), "data": result}
        else:
            return {"success": False, "error": response.text}
            
    except requests.exceptions.RequestException as e:
        logger.error(f"BenimPOS update error: {e}")
        return {"success": False, "error": str(e)}
