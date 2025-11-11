from sqlalchemy import select, update
from sqlalchemy.sql import func
from app.models.campaign import Campaign, CampaignUsage
from datetime import date


def decrement_budget(db, campaign: Campaign, amount: float) -> bool:
    """
    Atomically decrement remaining_budget using SELECT ... FOR UPDATE.
    Returns True if successful.
    """
    stmt = (
        update(Campaign)
        .where(
            Campaign.id == campaign.id,
            Campaign.remaining_budget >= amount
        )
        .values(remaining_budget=Campaign.remaining_budget - amount)
        .returning(Campaign.remaining_budget)
    )
    result = db.execute(stmt)
    db.commit()
    return result.scalar() is not None


def increment_usage(db, campaign_id: int, customer_id: int, usage_date: date) -> int:
    """
    Increment per-customer daily usage. Returns current count after increment.
    """
    stmt = (
        update(CampaignUsage)
        .where(
            CampaignUsage.campaign_id == campaign_id,
            CampaignUsage.customer_id == customer_id,
            func.date(CampaignUsage.usage_date) == usage_date
        )
        .values(count=CampaignUsage.count + 1)
        .returning(CampaignUsage.count)
    )
    result = db.execute(stmt)
    row = result.fetchone()
    if row:
        db.commit()
        return row[0]

    # insert new
    new_usage = CampaignUsage(
        campaign_id=campaign_id,
        customer_id=customer_id,
        usage_date=usage_date,
        count=1
    )
    db.add(new_usage)
    db.commit()
    return 1