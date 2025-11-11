import pytest
from datetime import datetime, timedelta
import threading
import time


def test_available_campaigns_basic(client):
    """Test basic available campaigns functionality"""
    # Create campaign
    camp = {
        "name": "Free Delivery",
        "discount_type": "delivery",
        "discount_value": 50,
        "discount_is_percent": False,  # Flat $50 discount
        "budget": 200,
        "duration_days": 3,
        "max_uses_per_customer_per_day": 1,
        "targeted_customer_ids": [999]
    }
    r = client.post("/campaigns", json=camp)
    cid = r.json()["id"]

    # Request available campaigns
    cart = {
        "customer_id": 999,
        "cart_total": 1200,
        "delivery_charge": 80
    }
    r2 = client.post("/available-campaigns", json=cart)
    assert r2.status_code == 200
    res = r2.json()
    assert len(res) == 1
    assert res[0]["campaign_id"] == cid
    assert res[0]["discount_amount"] == 50


def test_available_campaigns_percentage_discount(client):
    """Test percentage-based discount calculation"""
    camp = {
        "name": "10% Off Cart",
        "discount_type": "cart",
        "discount_value": 10,
        "discount_is_percent": True,
        "budget": 1000,
        "targeted_customer_ids": []
    }
    r = client.post("/campaigns", json=camp)
    cid = r.json()["id"]

    cart = {
        "customer_id": 100,
        "cart_total": 500,
        "delivery_charge": 50
    }
    r2 = client.post("/available-campaigns", json=cart)
    res = r2.json()
    assert len(res) == 1
    assert res[0]["discount_amount"] == 50  # 10% of 500


def test_available_campaigns_flat_discount(client):
    """Test flat discount calculation"""
    camp = {
        "name": "$25 Off",
        "discount_type": "cart",
        "discount_value": 25,
        "discount_is_percent": False,
        "budget": 500,
        "targeted_customer_ids": []
    }
    r = client.post("/campaigns", json=camp)
    cid = r.json()["id"]

    cart = {
        "customer_id": 101,
        "cart_total": 100,
        "delivery_charge": 20
    }
    r2 = client.post("/available-campaigns", json=cart)
    res = r2.json()
    assert len(res) == 1
    assert res[0]["discount_amount"] == 25


def test_available_campaigns_flat_discount_exceeds_base(client):
    """Test flat discount doesn't exceed base amount"""
    camp = {
        "name": "$100 Off",
        "discount_type": "cart",
        "discount_value": 100,
        "discount_is_percent": False,
        "budget": 500,
        "targeted_customer_ids": []
    }
    r = client.post("/campaigns", json=camp)

    cart = {
        "customer_id": 102,
        "cart_total": 50,  # Less than discount
        "delivery_charge": 20
    }
    r2 = client.post("/available-campaigns", json=cart)
    res = r2.json()
    assert len(res) == 1
    assert res[0]["discount_amount"] == 50  # Capped at cart total


def test_available_campaigns_targeted_customers(client):
    """Test campaign targeting specific customers"""
    camp = {
        "name": "VIP Only",
        "discount_type": "cart",
        "discount_value": 20,
        "budget": 1000,
        "targeted_customer_ids": [200, 201, 202]
    }
    client.post("/campaigns", json=camp)

    # Targeted customer should see campaign
    cart_targeted = {
        "customer_id": 200,
        "cart_total": 100,
        "delivery_charge": 10
    }
    r1 = client.post("/available-campaigns", json=cart_targeted)
    assert len(r1.json()) == 1

    # Non-targeted customer should NOT see campaign
    cart_not_targeted = {
        "customer_id": 999,
        "cart_total": 100,
        "delivery_charge": 10
    }
    r2 = client.post("/available-campaigns", json=cart_not_targeted)
    assert len(r2.json()) == 0


def test_available_campaigns_all_customers(client):
    """Test campaign available to all customers (empty targeting)"""
    camp = {
        "name": "Everyone Welcome",
        "discount_type": "delivery",
        "discount_value": 10,
        "budget": 500,
        "targeted_customer_ids": []
    }
    client.post("/campaigns", json=camp)

    # Any customer should see it
    for customer_id in [1, 100, 999, 5000]:
        cart = {
            "customer_id": customer_id,
            "cart_total": 100,
            "delivery_charge": 50
        }
        r = client.post("/available-campaigns", json=cart)
        assert len(r.json()) >= 1


def test_available_campaigns_insufficient_budget(client):
    """Test campaign not shown when budget is insufficient"""
    camp = {
        "name": "Low Budget",
        "discount_type": "cart",
        "discount_value": 100,
        "discount_is_percent": False,
        "budget": 50,  # Less than discount
        "targeted_customer_ids": []
    }
    client.post("/campaigns", json=camp)

    cart = {
        "customer_id": 300,
        "cart_total": 200,
        "delivery_charge": 20
    }
    r = client.post("/available-campaigns", json=cart)
    # Campaign should not appear because discount (100) > remaining_budget (50)
    assert len(r.json()) == 0


def test_available_campaigns_zero_cart_total(client):
    """Test cart discount not shown when cart total is zero"""
    camp = {
        "name": "Cart Discount",
        "discount_type": "cart",
        "discount_value": 10,
        "budget": 500,
        "targeted_customer_ids": []
    }
    client.post("/campaigns", json=camp)

    cart = {
        "customer_id": 400,
        "cart_total": 0,
        "delivery_charge": 50
    }
    r = client.post("/available-campaigns", json=cart)
    assert len(r.json()) == 0


def test_available_campaigns_zero_delivery_charge(client):
    """Test delivery discount not shown when delivery charge is zero"""
    camp = {
        "name": "Delivery Discount",
        "discount_type": "delivery",
        "discount_value": 10,
        "budget": 500,
        "targeted_customer_ids": []
    }
    client.post("/campaigns", json=camp)

    cart = {
        "customer_id": 500,
        "cart_total": 100,
        "delivery_charge": 0
    }
    r = client.post("/available-campaigns", json=cart)
    assert len(r.json()) == 0


def test_available_campaigns_multiple_applicable(client):
    """Test multiple campaigns can be returned"""
    # Create multiple campaigns
    camp1 = {
        "name": "Cart 10%",
        "discount_type": "cart",
        "discount_value": 10,
        "budget": 1000,
        "targeted_customer_ids": []
    }
    camp2 = {
        "name": "Delivery Free",
        "discount_type": "delivery",
        "discount_value": 100,
        "discount_is_percent": True,
        "budget": 1000,
        "targeted_customer_ids": []
    }
    client.post("/campaigns", json=camp1)
    client.post("/campaigns", json=camp2)

    cart = {
        "customer_id": 600,
        "cart_total": 200,
        "delivery_charge": 50
    }
    r = client.post("/available-campaigns", json=cart)
    res = r.json()
    assert len(res) >= 2


def test_available_campaigns_delivery_discount_type(client):
    """Test delivery-specific discount"""
    camp = {
        "name": "Free Delivery",
        "discount_type": "delivery",
        "discount_value": 100,
        "discount_is_percent": True,
        "budget": 500,
        "targeted_customer_ids": []
    }
    client.post("/campaigns", json=camp)

    cart = {
        "customer_id": 700,
        "cart_total": 300,
        "delivery_charge": 75
    }
    r = client.post("/available-campaigns", json=cart)
    res = r.json()
    assert len(res) == 1
    assert res[0]["discount_type"] == "delivery"
    assert res[0]["discount_amount"] == 75  # 100% of 75


def test_available_campaigns_response_structure(client):
    """Test the response structure contains all required fields"""
    camp = {
        "name": "Test Campaign",
        "discount_type": "cart",
        "discount_value": 15,
        "budget": 1000,
        "max_uses_per_customer_per_day": 3,
        "targeted_customer_ids": []
    }
    r = client.post("/campaigns", json=camp)
    cid = r.json()["id"]

    cart = {
        "customer_id": 800,
        "cart_total": 100,
        "delivery_charge": 20
    }
    r2 = client.post("/available-campaigns", json=cart)
    res = r2.json()
    assert len(res) == 1
    
    campaign = res[0]
    assert "campaign_id" in campaign
    assert "name" in campaign
    assert "discount_type" in campaign
    assert "discount_amount" in campaign
    assert "is_percent" in campaign
    assert "remaining_budget" in campaign
    assert "max_uses_left_today" in campaign
    assert campaign["campaign_id"] == cid
    assert campaign["max_uses_left_today"] == 3