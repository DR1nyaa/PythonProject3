from fastapi import FastAPI, HTTPException, Query, Depends
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional, List

from . import models, schemas
from .database import SessionLocal, engine

models.Base.metadata.create_all(bind=engine)

app = FastAPI()


# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.post("/advertisement/", response_model=schemas.Advertisement)
def create_advertisement(ad: schemas.AdvertisementCreate, db: Session = Depends(get_db)):
    db_ad = models.Advertisement(
        title=ad.title,
        description=ad.description,
        price=ad.price,
        author=ad.author,
        created_at=datetime.utcnow()
    )
    db.add(db_ad)
    db.commit()
    db.refresh(db_ad)
    return db_ad


@app.get("/advertisement/{advertisement_id}", response_model=schemas.Advertisement)
def read_advertisement(advertisement_id: int, db: Session = Depends(get_db)):
    db_ad = db.query(models.Advertisement).filter(models.Advertisement.id == advertisement_id).first()
    if db_ad is None:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    return db_ad


@app.patch("/advertisement/{advertisement_id}", response_model=schemas.Advertisement)
def update_advertisement(
        advertisement_id: int,
        ad: schemas.AdvertisementUpdate,
        db: Session = Depends(get_db)
):
    db_ad = db.query(models.Advertisement).filter(models.Advertisement.id == advertisement_id).first()
    if db_ad is None:
        raise HTTPException(status_code=404, detail="Advertisement not found")

    update_data = ad.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_ad, key, value)

    db.commit()
    db.refresh(db_ad)
    return db_ad


@app.delete("/advertisement/{advertisement_id}")
def delete_advertisement(advertisement_id: int, db: Session = Depends(get_db)):
    db_ad = db.query(models.Advertisement).filter(models.Advertisement.id == advertisement_id).first()
    if db_ad is None:
        raise HTTPException(status_code=404, detail="Advertisement not found")

    db.delete(db_ad)
    db.commit()
    return {"message": "Advertisement deleted successfully"}


@app.get("/advertisement/", response_model=List[schemas.Advertisement])
def search_advertisements(
        title: Optional[str] = Query(None),
        description: Optional[str] = Query(None),
        price_min: Optional[float] = Query(None),
        price_max: Optional[float] = Query(None),
        author: Optional[str] = Query(None),
        db: Session = Depends(get_db)
):
    query = db.query(models.Advertisement)

    if title:
        query = query.filter(models.Advertisement.title.ilike(f"%{title}%"))
    if description:
        query = query.filter(models.Advertisement.description.ilike(f"%{description}%"))
    if price_min is not None:
        query = query.filter(models.Advertisement.price >= price_min)
    if price_max is not None:
        query = query.filter(models.Advertisement.price <= price_max)
    if author:
        query = query.filter(models.Advertisement.author.ilike(f"%{author}%"))

    return query.all()