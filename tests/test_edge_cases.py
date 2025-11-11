import pytest
from datetime import datetime, timedelta


def test_campaign_future_start_date(client, db_session):
    """Test campaign with future start date is not shown"""
    
    camp = {
        "name": "Future Campaign",
        "discount_type": "cart",
        "discount_value": 20,
        "budget": 1000,
        "targeted_customer_ids": []
    }
    r = client.post("/campaigns", json=camp)
    campaign_id = r.json()["id"]
    
    # Set start date to future
    from app.models.campaign import Campaign
    campaign = db_session.query(Campaign).filter(Campaign.id == campaign_id).first()
    campaign.start_date = datetime.utcnow() + timedelta(days=5)
    db_session.commit()
    
    # Get available campaigns
    cart = {
        "customer_id": 1200,
        "cart_total": 100,
        "delivery_charge": 20
    }
    r2 = client.post("/available-campaigns", json=cart)
    res = r2.json()
    
    # Campaign should not appear
    campaign_ids = [c["campaign_id"] for c in res]
    assert campaign_id not in campaign_ids


def test_negative_cart_total(client):
    """Test handling of negative cart total"""
    camp = {
        "name": "Test Campaign",
        "discount_type": "cart",
        "discount_value": 10,
        "budget": 1000,
        "targeted_customer_ids": []
    }
    client.post("/campaigns", json=camp)
    
    cart = {
        "customer_id": 1300,
        "cart_total": -50,  # Negative
        "delivery_charge": 20
    }
    r = client.post("/available-campaigns", json=cart)
    res = r.json()
    
    # No cart campaigns should appear
    assert len(res) == 0


def test_very_large_discount_percentage(client):
    """Test handling of percentage > 100"""
    camp = {
        "name": "Over 100%",
        "discount_type": "cart",
        "discount_value": 150,  # 150%
        "discount_is_percent": True,
        "budget": 1000,
        "targeted_customer_ids": []
    }
    r = client.post("/campaigns", json=camp)
    campaign_id = r.json()["id"]
    
    cart = {
        "customer_id": 1400,
        "cart_total": 100,
        "delivery_charge": 20
    }
    r2 = client.post("/available-campaigns", json=cart)
    res = r2.json()
    
    # Find our specific campaign
    matching = [c for c in res if c["campaign_id"] == campaign_id]
    assert len(matching) == 1
    # Discount should be capped at cart total (150% of 100 = 150, capped to 100)
    assert matching[0]["discount_amount"] == 100  # Capped at cart_total


def test_delete_campaign_cascades_usage(client, db_session):
    """Test deleting campaign also deletes usage records"""
    from app.models.campaign import Campaign, CampaignUsage
    
    # Create campaign
    camp = {
        "name": "To Delete",
        "discount_type": "cart",
        "discount_value": 10,
        "budget": 1000,
        "targeted_customer_ids": []
    }
    r = client.post("/campaigns", json=camp)
    campaign_id = r.json()["id"]
    
    # Add usage record
    usage = CampaignUsage(
        campaign_id=campaign_id,
        customer_id=1500,
        usage_date=datetime.utcnow(),
        count=1
    )
    db_session.add(usage)
    db_session.commit()
    
    # Verify usage exists
    usage_count = db_session.query(CampaignUsage).filter(
        CampaignUsage.campaign_id == campaign_id
    ).count()
    assert usage_count == 1
    
    # Delete campaign
    client.delete(f"/campaigns/{campaign_id}")
    
    # Verify usage is also deleted (cascade)
    usage_count = db_session.query(CampaignUsage).filter(
        CampaignUsage.campaign_id == campaign_id
    ).count()
    assert usage_count == 0


def test_update_budget_resets_remaining(client):
    """Test updating budget resets remaining_budget"""
    # Create campaign
    camp = {
        "name": "Budget Update Test",
        "discount_type": "cart",
        "discount_value": 10,
        "budget": 500,
        "targeted_customer_ids": []
    }
    r = client.post("/campaigns", json=camp)
    campaign_id = r.json()["id"]
    data = r.json()
    assert data["remaining_budget"] == 500
    
    # Update budget
    update = {
        "name": "Budget Update Test",
        "discount_type": "cart",
        "discount_value": 10,
        "budget": 1000
    }
    r2 = client.patch(f"/campaigns/{campaign_id}", json=update)
    data2 = r2.json()
    assert data2["remaining_budget"] == 1000  # Should reset


def test_pagination_campaigns_list(client):
    """Test pagination of campaigns list"""
    # Create 10 campaigns
    for i in range(10):
        camp = {
            "name": f"Campaign {i}",
            "discount_type": "cart",
            "discount_value": 10,
            "budget": 1000,
            "targeted_customer_ids": []
        }
        client.post("/campaigns", json=camp)
    
    # Get first 5
    r1 = client.get("/campaigns?skip=0&limit=5")
    assert len(r1.json()) >= 5
    
    # Get next 5
    r2 = client.get("/campaigns?skip=5&limit=5")
    assert len(r2.json()) >= 5


def test_empty_name_validation(client):
    """Test campaign creation with empty name fails"""
    camp = {
        "name": "",  # Empty name
        "discount_type": "cart",
        "discount_value": 10,
        "budget": 1000
    }
    r = client.post("/campaigns", json=camp)
    # Should fail validation
    assert r.status_code == 422


def test_missing_required_fields(client):
    """Test campaign creation with missing required fields"""
    camp = {
        "name": "Incomplete"
        # Missing discount_type and discount_value
    }
    r = client.post("/campaigns", json=camp)
    assert r.status_code == 422