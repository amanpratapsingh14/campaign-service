import pytest
import threading
from datetime import datetime, date
from app.utils.concurrency import decrement_budget, increment_usage
from app.models.campaign import Campaign, CampaignUsage
from app.db.session import SessionLocal


def test_concurrent_budget_decrement():
    """Test concurrent budget decrements are handled atomically"""
    # Create a separate session for setup that commits to the database
    setup_db = SessionLocal()
    try:
        campaign = Campaign(
            name="Concurrent Test",
            discount_type="cart",
            discount_value=10,
            budget=100,
            remaining_budget=100
        )
        setup_db.add(campaign)
        setup_db.commit()
        setup_db.refresh(campaign)
        campaign_id = campaign.id
    finally:
        setup_db.close()
    
    results = []
    
    def try_decrement(amount, cid):
        db = SessionLocal()
        try:
            # Get campaign in this thread's session
            camp = db.query(Campaign).filter(Campaign.id == cid).first()
            success = decrement_budget(db, camp, amount)
            results.append(success)
        finally:
            db.close()
    
    threads = [
        threading.Thread(target=try_decrement, args=(60, campaign_id)),
        threading.Thread(target=try_decrement, args=(60, campaign_id))
    ]
    
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    
    # Verify only one succeeded
    assert sum(results) == 1
    
    # Verify final budget
    verify_db = SessionLocal()
    try:
        campaign = verify_db.query(Campaign).filter(Campaign.id == campaign_id).first()
        assert campaign.remaining_budget == 40  # 100 - 60
    finally:
        verify_db.close()


def test_daily_limit_enforcement(client, db_session):
    """Test per-customer daily limit is enforced"""
    camp = {
        "name": "Daily Limit Test",
        "discount_type": "cart",
        "discount_value": 10,
        "budget": 1000,
        "max_uses_per_customer_per_day": 2,
        "targeted_customer_ids": []
    }
    r = client.post("/campaigns", json=camp)
    campaign_id = r.json()["id"]
    
    usage = CampaignUsage(
        campaign_id=campaign_id,
        customer_id=500,
        usage_date=datetime.utcnow(),
        count=2
    )
    db_session.add(usage)
    db_session.commit()
    
    cart = {
        "customer_id": 500,
        "cart_total": 100,
        "delivery_charge": 20
    }
    r2 = client.post("/available-campaigns", json=cart)
    res = r2.json()
    
    campaign_ids = [c["campaign_id"] for c in res]
    assert campaign_id not in campaign_ids
