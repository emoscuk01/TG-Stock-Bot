from fastapi import FastAPI, APIRouter, HTTPException, Query, Response
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import io
from openpyxl import Workbook

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI(title="Lastik Envanter API", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Mount static files for tire photos
MEDIA_DIR = ROOT_DIR / 'media' / 'tires'
MEDIA_DIR.mkdir(parents=True, exist_ok=True)

# Models
class TireSpecs(BaseModel):
    brand: Optional[str] = None
    model: Optional[str] = None
    width: Optional[int] = None
    aspect_ratio: Optional[int] = None
    diameter: Optional[int] = None
    load_speed_index: Optional[str] = None
    season: Optional[str] = None
    dot_year: Optional[str] = None
    quantity: Optional[int] = None
    price: Optional[float] = None
    condition_desc: Optional[str] = None

class TireRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    status: str = "in_stock"
    specs: TireSpecs
    photos: List[str] = []
    benimpos_id: Optional[str] = None
    telegram_user_id: Optional[int] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class TireUpdate(BaseModel):
    status: Optional[str] = None
    specs: Optional[TireSpecs] = None

class DashboardStats(BaseModel):
    total_items: int
    total_quantity: int
    total_value: float
    by_brand: dict
    by_season: dict
    recent_additions: int

# Routes
@api_router.get("/")
async def root():
    return {"message": "Lastik Envanter API v1.0"}

@api_router.get("/inventory", response_model=List[TireRecord])
async def get_inventory(
    search: Optional[str] = Query(None, description="Arama terimi"),
    brand: Optional[str] = Query(None, description="Marka filtresi"),
    season: Optional[str] = Query(None, description="Mevsim filtresi"),
    status: Optional[str] = Query(None, description="Durum filtresi"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100)
):
    """Envanter listesini getir"""
    query = {}
    
    if search:
        query["$or"] = [
            {"specs.brand": {"$regex": search, "$options": "i"}},
            {"specs.model": {"$regex": search, "$options": "i"}},
            {"specs.load_speed_index": {"$regex": search, "$options": "i"}}
        ]
    
    if brand:
        query["specs.brand"] = {"$regex": brand, "$options": "i"}
    
    if season:
        query["specs.season"] = season
    
    if status:
        query["status"] = status
    
    cursor = db.inventory.find(query, {"_id": 0}).skip(skip).limit(limit).sort("created_at", -1)
    items = await cursor.to_list(length=limit)
    return items

@api_router.get("/inventory/count")
async def get_inventory_count(
    search: Optional[str] = Query(None),
    brand: Optional[str] = Query(None),
    season: Optional[str] = Query(None),
    status: Optional[str] = Query(None)
):
    """Toplam kayıt sayısını getir"""
    query = {}
    
    if search:
        query["$or"] = [
            {"specs.brand": {"$regex": search, "$options": "i"}},
            {"specs.model": {"$regex": search, "$options": "i"}}
        ]
    
    if brand:
        query["specs.brand"] = {"$regex": brand, "$options": "i"}
    
    if season:
        query["specs.season"] = season
    
    if status:
        query["status"] = status
    
    count = await db.inventory.count_documents(query)
    return {"count": count}

@api_router.get("/inventory/{item_id}", response_model=TireRecord)
async def get_inventory_item(item_id: str):
    """Tek bir envanter kaydını getir"""
    item = await db.inventory.find_one({"id": item_id}, {"_id": 0})
    if not item:
        raise HTTPException(status_code=404, detail="Kayıt bulunamadı")
    return item

@api_router.patch("/inventory/{item_id}")
async def update_inventory_item(item_id: str, update: TireUpdate):
    """Envanter kaydını güncelle"""
    update_data = {}
    
    if update.status:
        update_data["status"] = update.status
    
    if update.specs:
        specs_dict = update.specs.model_dump(exclude_none=True)
        for key, value in specs_dict.items():
            update_data[f"specs.{key}"] = value
    
    if not update_data:
        raise HTTPException(status_code=400, detail="Güncellenecek veri yok")
    
    result = await db.inventory.update_one(
        {"id": item_id},
        {"$set": update_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Kayıt bulunamadı")
    
    return {"message": "Güncellendi", "modified": result.modified_count}

@api_router.delete("/inventory/{item_id}")
async def delete_inventory_item(item_id: str):
    """Envanter kaydını sil"""
    result = await db.inventory.delete_one({"id": item_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Kayıt bulunamadı")
    
    return {"message": "Silindi"}

@api_router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats():
    """Dashboard istatistiklerini getir"""
    # Toplam kayıt
    total_items = await db.inventory.count_documents({})
    
    # Toplam adet ve değer
    pipeline = [
        {"$group": {
            "_id": None,
            "total_quantity": {"$sum": "$specs.quantity"},
            "total_value": {"$sum": {"$multiply": ["$specs.quantity", "$specs.price"]}}
        }}
    ]
    agg_result = await db.inventory.aggregate(pipeline).to_list(1)
    
    if agg_result:
        total_quantity = agg_result[0].get("total_quantity", 0) or 0
        total_value = agg_result[0].get("total_value", 0) or 0
    else:
        total_quantity = 0
        total_value = 0
    
    # Marka dağılımı
    brand_pipeline = [
        {"$group": {"_id": "$specs.brand", "count": {"$sum": "$specs.quantity"}}},
        {"$sort": {"count": -1}},
        {"$limit": 10}
    ]
    brands = await db.inventory.aggregate(brand_pipeline).to_list(10)
    by_brand = {b["_id"] or "Bilinmiyor": b["count"] for b in brands}
    
    # Mevsim dağılımı
    season_pipeline = [
        {"$group": {"_id": "$specs.season", "count": {"$sum": "$specs.quantity"}}}
    ]
    seasons = await db.inventory.aggregate(season_pipeline).to_list(10)
    by_season = {s["_id"] or "Belirtilmemiş": s["count"] for s in seasons}
    
    # Son 7 gün eklenenler
    from datetime import timedelta
    week_ago = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    recent = await db.inventory.count_documents({"created_at": {"$gte": week_ago}})
    
    return DashboardStats(
        total_items=total_items,
        total_quantity=total_quantity,
        total_value=total_value,
        by_brand=by_brand,
        by_season=by_season,
        recent_additions=recent
    )

@api_router.get("/brands")
async def get_brands():
    """Tüm markaları getir"""
    pipeline = [
        {"$group": {"_id": "$specs.brand"}},
        {"$match": {"_id": {"$ne": None}}},
        {"$sort": {"_id": 1}}
    ]
    brands = await db.inventory.aggregate(pipeline).to_list(100)
    return [b["_id"] for b in brands if b["_id"]]

@api_router.get("/export/excel")
async def export_excel():
    """Envanter verilerini Excel olarak dışa aktar"""
    items = await db.inventory.find({}, {"_id": 0}).to_list(10000)
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Lastik Envanteri"
    
    # Headers
    headers = ["ID", "Marka", "Model", "Boyut", "Hız Endeksi", "Mevsim", 
               "DOT", "Adet", "Fiyat (TL)", "Toplam Değer", "Durum", "Oluşturma Tarihi"]
    ws.append(headers)
    
    # Data
    for item in items:
        specs = item.get("specs", {})
        size = f"{specs.get('width', '-')}/{specs.get('aspect_ratio', '-')}R{specs.get('diameter', '-')}"
        quantity = specs.get("quantity", 0) or 0
        price = specs.get("price", 0) or 0
        
        ws.append([
            item.get("id", ""),
            specs.get("brand", ""),
            specs.get("model", ""),
            size,
            specs.get("load_speed_index", ""),
            specs.get("season", ""),
            specs.get("dot_year", ""),
            quantity,
            price,
            quantity * price,
            item.get("status", ""),
            item.get("created_at", "")[:10] if item.get("created_at") else ""
        ])
    
    # Save to bytes
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    return Response(
        content=output.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=lastik_envanter_{datetime.now().strftime('%Y%m%d')}.xlsx"}
    )

@api_router.get("/export/csv")
async def export_csv():
    """Envanter verilerini CSV olarak dışa aktar"""
    items = await db.inventory.find({}, {"_id": 0}).to_list(10000)
    
    import csv
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Headers
    headers = ["ID", "Marka", "Model", "Genişlik", "Oran", "Çap", "Hız Endeksi", 
               "Mevsim", "DOT", "Adet", "Fiyat", "Durum", "Tarih"]
    writer.writerow(headers)
    
    # Data
    for item in items:
        specs = item.get("specs", {})
        writer.writerow([
            item.get("id", ""),
            specs.get("brand", ""),
            specs.get("model", ""),
            specs.get("width", ""),
            specs.get("aspect_ratio", ""),
            specs.get("diameter", ""),
            specs.get("load_speed_index", ""),
            specs.get("season", ""),
            specs.get("dot_year", ""),
            specs.get("quantity", ""),
            specs.get("price", ""),
            item.get("status", ""),
            item.get("created_at", "")[:10] if item.get("created_at") else ""
        ])
    
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=lastik_envanter_{datetime.now().strftime('%Y%m%d')}.csv"}
    )

@api_router.get("/photo/{filename:path}")
async def get_photo(filename: str):
    """Lastik fotoğrafını getir"""
    from pathlib import Path
    
    # Eğer tam yol geldiyse direkt kullan, değilse MEDIA_DIR'e bak
    if os.path.isabs(filename):
        filepath = Path(filename)
    else:
        # Sadece dosya adını al (path içindeyse)
        clean_filename = filename.replace("\\", "/").split("/")[-1]
        filepath = MEDIA_DIR / clean_filename
    
    if not filepath.exists():
        raise HTTPException(status_code=404, detail=f"Fotoğraf bulunamadı: {filepath}")
    
    with open(filepath, "rb") as f:
        content = f.read()
    
    return Response(content=content, media_type="image/jpeg")

# Include the router
app.include_router(api_router)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
