from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean,
    JSON, ForeignKey, UniqueConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base
from datetime import datetime
from typing import List


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(String)

    # discount type "cart" or "delivery"
    discount_type = Column(String, nullable=False)
    # % or flat amount
    discount_value = Column(Float, nullable=False)         
    discount_is_percent = Column(Boolean, default=True)

    # constraints
    start_date = Column(DateTime, nullable=False, default=func.now())
    duration_days = Column(Integer)                       # None = unlimited
    budget = Column(Float)
    remaining_budget = Column(Float)

    # per-customer daily limit
    max_uses_per_customer_per_day = Column(Integer, default=1)

    # targeting (list of customer IDs, empty = all)
    targeted_customer_ids = Column(JSON, default=list)

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # track usage per customer per day
    usages = relationship("CampaignUsage", back_populates="campaign", cascade="all, delete-orphan")


class CampaignUsage(Base):
    __tablename__ = "campaign_usages"
    __table_args__ = (UniqueConstraint('campaign_id', 'customer_id', 'usage_date', name='uq_campaign_customer_date'),)

    id = Column(Integer, primary_key=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"))
    customer_id = Column(Integer, nullable=False)
    usage_date = Column(DateTime, nullable=False, default=func.now())   # truncated to date
    count = Column(Integer, default=1)

    campaign = relationship("Campaign", back_populates="usages")