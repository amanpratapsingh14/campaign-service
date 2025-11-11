from sqlalchemy.orm import Session
from app.models.campaign import Campaign, CampaignUsage
from app.schemas.campaign import CampaignCreate, CampaignUpdate
from datetime import datetime, date
from sqlalchemy import func, and_


def create_campaign(db: Session, obj_in: CampaignCreate):
    db_obj = Campaign(
        **obj_in.dict(exclude={"targeted_customer_ids"}),
        remaining_budget=obj_in.budget,
        targeted_customer_ids=obj_in.targeted_customer_ids or []
    )
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def get_campaign(db: Session, campaign_id: int):
    return db.query(Campaign).filter(Campaign.id == campaign_id).first()


def get_campaigns(db: Session, skip: int = 0, limit: int = 100):
    return db.query(Campaign).offset(skip).limit(limit).all()


def update_campaign(db: Session, campaign_id: int, obj_in: CampaignUpdate):
    db_obj = get_campaign(db, campaign_id)
    if not db_obj:
        return None
    update_data = obj_in.dict(exclude_unset=True)
    for key, val in update_data.items():
        setattr(db_obj, key, val)
    if "budget" in update_data:
        db_obj.remaining_budget = update_data["budget"]
    db.commit()
    db.refresh(db_obj)
    return db_obj


def delete_campaign(db: Session, campaign_id: int):
    db_obj = get_campaign(db, campaign_id)
    if db_obj:
        db.delete(db_obj)
        db.commit()
    return db_obj