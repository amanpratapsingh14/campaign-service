from pydantic import BaseModel, Field, validator, ConfigDict
from typing import Optional, List
from datetime import datetime

class CampaignBase(BaseModel):
    name: str = Field(..., min_length=1)
    description: Optional[str] = None
    discount_type: str = Field(..., pattern="^(cart|delivery)$")
    discount_value: float = Field(..., gt=0)
    discount_is_percent: bool = True

    duration_days: Optional[int] = Field(None, ge=1)
    budget: Optional[float] = Field(None, gt=0)

    max_uses_per_customer_per_day: int = Field(1, ge=1)
    targeted_customer_ids: List[int] = Field(default_factory=list)

class CampaignCreate(CampaignBase):
    pass

class CampaignUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1)
    description: Optional[str] = None
    discount_type: Optional[str] = Field(None, pattern="^(cart|delivery)$")
    discount_value: Optional[float] = Field(None, gt=0)
    discount_is_percent: Optional[bool] = None
    duration_days: Optional[int] = Field(None, ge=1)
    budget: Optional[float] = Field(None, gt=0)
    max_uses_per_customer_per_day: Optional[int] = Field(None, ge=1)
    targeted_customer_ids: Optional[List[int]] = None

class CampaignResponse(CampaignBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    remaining_budget: Optional[float]
    start_date: datetime
    created_at: datetime
    updated_at: datetime

# Request for available campaigns
class CartRequest(BaseModel):
    customer_id: int
    cart_total: float
    delivery_charge: float