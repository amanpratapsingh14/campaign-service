from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.crud import campaign as crud
from app import schemas
from app.db.session import get_db

router = APIRouter(prefix="/campaigns", tags=["campaigns"])


@router.post("/", response_model=schemas.CampaignResponse, status_code=201)
def create_campaign(payload: schemas.CampaignCreate, db: Session = Depends(get_db)):
    return crud.create_campaign(db=db, obj_in=payload)


@router.get("/{campaign_id}", response_model=schemas.CampaignResponse)
def read_campaign(campaign_id: int, db: Session = Depends(get_db)):
    db_obj = crud.get_campaign(db, campaign_id)
    if not db_obj:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return db_obj


@router.get("/", response_model=list[schemas.CampaignResponse])
def read_campaigns(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_campaigns(db, skip=skip, limit=limit)


@router.patch("/{campaign_id}", response_model=schemas.CampaignResponse)
def update_campaign(campaign_id: int, payload: schemas.CampaignUpdate, db: Session = Depends(get_db)):
    db_obj = crud.update_campaign(db, campaign_id, payload)
    if not db_obj:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return db_obj


@router.delete("/{campaign_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_campaign(campaign_id: int, db: Session = Depends(get_db)):
    crud.delete_campaign(db, campaign_id)
    return None