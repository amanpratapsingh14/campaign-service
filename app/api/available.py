from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.campaign import Campaign, CampaignUsage
from app.schemas.campaign import CartRequest
from datetime import datetime, timedelta
from sqlalchemy import and_, func, or_

router = APIRouter(prefix="/available-campaigns", tags=["available-campaigns"])


@router.post("/", response_model=list[dict])
def get_available_campaigns(
    cart: CartRequest,
    db: Session = Depends(get_db)
):
    now = datetime.utcnow()
    today = now.date()

    # Base query - filter by start date and budget (Include campaigns with unlimited budget (remaining_budget is None) or budget > 0)
    q = db.query(Campaign).filter(
        Campaign.start_date <= now,
        or_(
            Campaign.remaining_budget.is_(None),
            Campaign.remaining_budget > 0
        )
    )

    # Get all campaigns - we'll filter duration and targeting in Python
    all_campaigns = q.all()
    
    # Filter by duration, targeting in Python
    filtered_campaigns = []
    for camp in all_campaigns:
        # Check duration
        if camp.duration_days is not None:
            expiry_date = camp.start_date + timedelta(days=camp.duration_days)
            if expiry_date < now:
                continue  # Campaign expired
        
        # Check customer targeting
        if camp.targeted_customer_ids and len(camp.targeted_customer_ids) > 0:
            if cart.customer_id not in camp.targeted_customer_ids:
                continue  # Customer not targeted
        
        filtered_campaigns.append(camp)
    
    campaigns = filtered_campaigns
    result = []

    for camp in campaigns:
        # per-customer daily limit
        usage = db.query(CampaignUsage).filter(
            CampaignUsage.campaign_id == camp.id,
            CampaignUsage.customer_id == cart.customer_id,
            func.date(CampaignUsage.usage_date) == today
        ).first()

        used_today = usage.count if usage else 0
        if used_today >= camp.max_uses_per_customer_per_day:
            continue

        # compute applicable discount
        base = cart.cart_total if camp.discount_type == "cart" else cart.delivery_charge
        if base <= 0:
            continue

        discount_amount = (base * camp.discount_value / 100) if camp.discount_is_percent else camp.discount_value
        discount_amount = min(discount_amount, base)

        if camp.budget is not None and discount_amount > camp.remaining_budget:
            continue  # not enough budget

        result.append({
            "campaign_id": camp.id,
            "name": camp.name,
            "discount_type": camp.discount_type,
            "discount_amount": round(discount_amount, 2),
            "is_percent": camp.discount_is_percent,
            "remaining_budget": camp.remaining_budget,
            "max_uses_left_today": camp.max_uses_per_customer_per_day - used_today
        })

    return result