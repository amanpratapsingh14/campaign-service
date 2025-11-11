import pytest
from datetime import datetime


def test_create_campaign_success(client):
    """Test successful campaign creation with all fields"""
    payload = {
        "name": "Test 10% Off",
        "discount_type": "cart",
        "discount_value": 10,
        "discount_is_percent": True,
        "budget": 1000,
        "duration_days": 7,
        "max_uses_per_customer_per_day": 2,
        "targeted_customer_ids": [101, 102]
    }
    r = client.post("/campaigns", json=payload)
    assert r.status_code == 201
    data = r.json()
    assert data["name"] == payload["name"]
    assert data["remaining_budget"] == 1000
    assert data["discount_type"] == "cart"
    assert data["discount_value"] == 10
    assert data["budget"] == 1000
    assert data["duration_days"] == 7
    assert "id" in data
    assert "created_at" in data


def test_get_campaign_by_id(client):
    """Test retrieving a campaign by ID"""
    payload = {
        "name": "Test Campaign",
        "discount_type": "delivery",
        "discount_value": 50,
        "budget": 500
    }
    r = client.post("/campaigns", json=payload)
    campaign_id = r.json()["id"]
    
    r2 = client.get(f"/campaigns/{campaign_id}")
    assert r2.status_code == 200
    data = r2.json()
    assert data["id"] == campaign_id
    assert data["name"] == "Test Campaign"


def test_get_nonexistent_campaign(client):
    """Test retrieving a campaign that doesn't exist"""
    r = client.get("/campaigns/99999")
    assert r.status_code == 404
    assert "not found" in r.json()["detail"].lower()


def test_create_campaign_invalid_discount_type(client):
    """Test campaign creation with invalid discount type"""
    payload = {
        "name": "Invalid Campaign",
        "discount_type": "invalid_type",  # Should be 'cart' or 'delivery'
        "discount_value": 10,
        "budget": 100
    }
    r = client.post("/campaigns", json=payload)
    assert r.status_code == 422  # Validation error


def test_create_campaign_negative_discount(client):
    """Test campaign creation with negative discount value"""
    payload = {
        "name": "Negative Discount",
        "discount_type": "cart",
        "discount_value": -10,  # Should be > 0
        "budget": 100
    }
    r = client.post("/campaigns", json=payload)
    assert r.status_code == 422


def test_create_campaign_zero_budget(client):
    """Test campaign creation with zero budget"""
    payload = {
        "name": "Zero Budget",
        "discount_type": "cart",
        "discount_value": 10,
        "budget": 0  # Should be > 0 if provided
    }
    r = client.post("/campaigns", json=payload)
    assert r.status_code == 422


def test_create_campaign_no_budget(client):
    """Test campaign creation without budget (unlimited)"""
    payload = {
        "name": "Unlimited Budget",
        "discount_type": "cart",
        "discount_value": 10
    }
    r = client.post("/campaigns", json=payload)
    assert r.status_code == 201
    data = r.json()
    assert data["budget"] is None
    assert data["remaining_budget"] is None


def test_create_campaign_no_duration(client):
    """Test campaign creation without duration (unlimited)"""
    payload = {
        "name": "Unlimited Duration",
        "discount_type": "delivery",
        "discount_value": 25,
        "budget": 1000
    }
    r = client.post("/campaigns", json=payload)
    assert r.status_code == 201
    data = r.json()
    assert data["duration_days"] is None


def test_list_campaigns(client):
    """Test listing all campaigns"""
    # Create multiple campaigns
    for i in range(3):
        payload = {
            "name": f"Campaign {i}",
            "discount_type": "cart",
            "discount_value": 10 + i,
            "budget": 100 * (i + 1)
        }
        client.post("/campaigns", json=payload)
    
    r = client.get("/campaigns")
    assert r.status_code == 200
    data = r.json()
    assert len(data) >= 3


def test_update_campaign(client):
    """Test updating a campaign"""
    # Create campaign
    payload = {
        "name": "Original Name",
        "discount_type": "cart",
        "discount_value": 10,
        "budget": 500
    }
    r = client.post("/campaigns", json=payload)
    campaign_id = r.json()["id"]
    
    # Update campaign
    update_payload = {
        "name": "Updated Name",
        "discount_type": "delivery",
        "discount_value": 20,
        "budget": 1000
    }
    r2 = client.patch(f"/campaigns/{campaign_id}", json=update_payload)
    assert r2.status_code == 200
    data = r2.json()
    assert data["name"] == "Updated Name"
    assert data["discount_value"] == 20
    assert data["remaining_budget"] == 1000  # Should reset when budget is updated


def test_update_nonexistent_campaign(client):
    """Test updating a campaign that doesn't exist"""
    update_payload = {
        "name": "Updated Name"
    }
    r = client.patch("/campaigns/99999", json=update_payload)
    assert r.status_code == 404


def test_delete_campaign(client):
    """Test deleting a campaign"""
    # Create campaign
    payload = {
        "name": "To Be Deleted",
        "discount_type": "cart",
        "discount_value": 10,
        "budget": 100
    }
    r = client.post("/campaigns", json=payload)
    campaign_id = r.json()["id"]
    
    # Delete campaign
    r2 = client.delete(f"/campaigns/{campaign_id}")
    assert r2.status_code == 204
    
    # Verify it's deleted
    r3 = client.get(f"/campaigns/{campaign_id}")
    assert r3.status_code == 404


def test_create_campaign_with_targeted_customers(client):
    """Test campaign creation with specific customer targeting"""
    payload = {
        "name": "VIP Campaign",
        "discount_type": "cart",
        "discount_value": 25,
        "budget": 5000,
        "targeted_customer_ids": [100, 200, 300]
    }
    r = client.post("/campaigns", json=payload)
    assert r.status_code == 201
    data = r.json()
    assert data["targeted_customer_ids"] == [100, 200, 300]


def test_create_campaign_empty_targeted_customers(client):
    """Test campaign creation with empty targeted customers (available to all)"""
    payload = {
        "name": "All Customers Campaign",
        "discount_type": "delivery",
        "discount_value": 15,
        "budget": 2000,
        "targeted_customer_ids": []
    }
    r = client.post("/campaigns", json=payload)
    assert r.status_code == 201
    data = r.json()
    assert data["targeted_customer_ids"] == []


def test_create_flat_discount_campaign(client):
    """Test campaign with flat discount (not percentage)"""
    payload = {
        "name": "Flat $50 Off",
        "discount_type": "cart",
        "discount_value": 50,
        "discount_is_percent": False,
        "budget": 1000
    }
    r = client.post("/campaigns", json=payload)
    assert r.status_code == 201
    data = r.json()
    assert data["discount_is_percent"] is False
    assert data["discount_value"] == 50