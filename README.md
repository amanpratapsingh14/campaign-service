# Campaign Management Service

Discount campaign management API with budget tracking, customer targeting, and concurrency-safe operations.

**Tech Stack:** FastAPI, PostgreSQL, SQLAlchemy, Docker

**Quick Start:**
```bash
# Start the application
docker-compose up -d --build

# Verify API is running
curl http://localhost:8000/campaigns

# Run all tests (37 tests in tests/ folder)
docker-compose exec api pytest -v

# Run with coverage report
docker-compose exec api pytest -v --tb=short

# Generate test reports
docker-compose exec api pytest --junitxml=/code/test-results.xml -v
docker cp campaign-service-api-1:/code/test-results.xml ./test-results.xml
```

**Interactive API Documentation:** http://localhost:8000/docs

---

## API Endpoints

### Base URL: `http://localhost:8000`

### swagger Documentation: `http://localhost:8000/docs`

---

## Campaign CRUD Operations

### 1. Create Campaign
**`POST /campaigns`**

Create a new discount campaign with budget, duration, and targeting constraints.

**Request Body:**
```json
{
  "name": "Black Friday Sale",
  "description": "20% off on all cart orders",
  "discount_type": "cart",           // "cart" or "delivery"
  "discount_value": 20,               // Percentage or flat amount
  "discount_is_percent": true,        // true = percentage, false = flat
  "budget": 10000,                    // Total budget (null = unlimited)
  "duration_days": 7,                 // Campaign duration (null = no expiry)
  "max_uses_per_customer_per_day": 1, // Daily usage limit per customer
  "targeted_customer_ids": [101, 102] // Empty array = all customers
}
```

**Response:** `201 Created`
```json
{
  "id": 1,
  "name": "Black Friday Sale",
  "description": "20% off on all cart orders",
  "discount_type": "cart",
  "discount_value": 20.0,
  "discount_is_percent": true,
  "budget": 10000.0,
  "remaining_budget": 10000.0,
  "duration_days": 7,
  "max_uses_per_customer_per_day": 1,
  "targeted_customer_ids": [101, 102],
  "start_date": "2024-11-10T09:15:00",
  "created_at": "2024-11-10T09:15:00",
  "updated_at": "2024-11-10T09:15:00"
}
```

**Validation Rules:**
- `name`: Required, non-empty string
- `discount_type`: Must be `"cart"` or `"delivery"`
- `discount_value`: Must be > 0
- `budget`: Must be > 0 or `null` (unlimited)
- `duration_days`: Must be ≥ 1 or `null` (no expiry)
- `max_uses_per_customer_per_day`: Must be ≥ 1

---

### 2. Get Campaign by ID
**`GET /campaigns/{campaign_id}`**

Retrieve details of a specific campaign.

**Response:** `200 OK`
```json
{
  "id": 1,
  "name": "Black Friday Sale",
  "remaining_budget": 8500.0,
  "discount_type": "cart",
  "discount_value": 20.0,
  "discount_is_percent": true,
  "budget": 10000.0,
  "duration_days": 7,
  "max_uses_per_customer_per_day": 1,
  "targeted_customer_ids": [101, 102],
  "start_date": "2024-11-10T09:15:00",
  "created_at": "2024-11-10T09:15:00",
  "updated_at": "2024-11-10T09:15:00"
}
```

**Error:** `404 Not Found` if campaign doesn't exist

---

### 3. List All Campaigns
**`GET /campaigns?skip=0&limit=100`**

Retrieve paginated list of all campaigns.

**Query Parameters:**
- `skip` (optional): Number of records to skip (default: 0)
- `limit` (optional): Max records to return (default: 100)

**Response:** `200 OK`
```json
[
  {
    "id": 1,
    "name": "Black Friday Sale",
    "remaining_budget": 8500.0,
    "discount_type": "cart",
    "discount_value": 20.0,
    "discount_is_percent": true,
    "budget": 10000.0,
    "duration_days": 7,
    "max_uses_per_customer_per_day": 1,
    "targeted_customer_ids": [101, 102],
    "start_date": "2024-11-10T09:15:00",
    "created_at": "2024-11-10T09:15:00",
    "updated_at": "2024-11-10T09:15:00"
  }
]
```

---

### 4. Update Campaign
**`PATCH /campaigns/{campaign_id}`**

Update campaign fields. All fields are optional.

**Request Body:**
```json
{
  "name": "Updated Sale",
  "discount_value": 25,
  "budget": 15000  // Resets remaining_budget to new value
}
```

**Response:** `200 OK`
```json
{
  "id": 1,
  "name": "Updated Sale",
  "discount_value": 25.0,
  "remaining_budget": 15000.0,  // Reset when budget updated
  "budget": 15000.0,
  "discount_type": "cart",
  "discount_is_percent": true,
  "duration_days": 7,
  "max_uses_per_customer_per_day": 1,
  "targeted_customer_ids": [101, 102],
  "start_date": "2024-11-10T09:15:00",
  "created_at": "2024-11-10T09:15:00",
  "updated_at": "2024-11-10T10:30:00"
}
```

---

### 5. Delete Campaign
**`DELETE /campaigns/{campaign_id}`**

Delete a campaign and all associated usage records (cascade delete).

**Response:** `204 No Content`

**Error:** `404 Not Found` if campaign doesn't exist

---

## Get Available Campaigns (Core Logic)

### `POST /available-campaigns`

**The most important endpoint** — fetches all applicable discount campaigns for a given cart based on:
- Budget availability
- Campaign expiry (start_date + duration_days)
- Customer targeting
- Daily usage limits per customer
- Cart/delivery discount applicability

**Request Body:**
```json
{
  "customer_id": 101,
  "cart_total": 1200.0,
  "delivery_charge": 80.0
}
```

**Response:** `200 OK`
```json
[
  {
    "campaign_id": 1,
    "name": "Black Friday Sale",
    "discount_type": "cart",
    "discount_amount": 240.0,        // Calculated discount
    "is_percent": true,
    "remaining_budget": 8500.0,
    "max_uses_left_today": 1         // Remaining uses for this customer today
  },
  {
    "campaign_id": 2,
    "name": "Free Delivery",
    "discount_type": "delivery",
    "discount_amount": 50.0,
    "is_percent": false,
    "remaining_budget": 500.0,
    "max_uses_left_today": 2
  }
]
```

### Filtering Logic

Campaigns are filtered in this order:

#### 1. **Active Campaigns**
- `start_date <= current_time`
- If `duration_days` is set: `start_date + duration_days >= current_time`

#### 2. **Budget Check**
- Campaign has `remaining_budget > 0` OR `budget is null` (unlimited)

#### 3. **Customer Targeting**
- If `targeted_customer_ids` is empty: Available to all customers
- If `targeted_customer_ids` has values: Only available if `customer_id` is in the list

#### 4. **Daily Usage Limit**
- Check `CampaignUsage` table for customer's usage today
- If `used_today >= max_uses_per_customer_per_day`: Campaign excluded

#### 5. **Discount Calculation**

**For Cart Discounts (`discount_type = "cart"`):**
```python
if discount_is_percent:
    discount = cart_total * (discount_value / 100)
else:
    discount = discount_value

# Cap discount at cart total
discount = min(discount, cart_total)
```

**For Delivery Discounts (`discount_type = "delivery"`):**
```python
if discount_is_percent:
    discount = delivery_charge * (discount_value / 100)
else:
    discount = discount_value

# Cap discount at delivery charge
discount = min(discount, delivery_charge)
```

#### 6. **Budget Sufficiency**
- If campaign has budget: `calculated_discount <= remaining_budget`
- Otherwise, campaign is excluded

## Key Parameters Explained

| Parameter | Type | Description | Example |
|-----------|------|-------------|---------|
| `discount_type` | String | Target of discount: `"cart"` (cart total) or `"delivery"` (shipping) | `"cart"` |
| `discount_value` | Float | Discount amount (percentage if `discount_is_percent=true`, otherwise flat) | `20` (20% or $20) |
| `discount_is_percent` | Boolean | `true` = percentage discount, `false` = flat amount | `true` |
| `budget` | Float/Null | Total campaign budget. `null` = unlimited | `10000` |
| `remaining_budget` | Float/Null | Budget left after redemptions. Updated atomically on each use | `8500` |
| `duration_days` | Int/Null | Campaign validity in days from `start_date`. `null` = no expiry | `7` |
| `max_uses_per_customer_per_day` | Int | Max times a customer can use this campaign per day | `1` |
| `targeted_customer_ids` | Array | Customer IDs eligible for this campaign. Empty = all customers | `[101, 102]` |
| `start_date` | DateTime | Campaign start timestamp (auto-set to creation time) | `2024-11-10T09:15:00` |

---

##  Concurrency Safety

**Budget and usage tracking use atomic database updates** to prevent race conditions:

```sql
-- Atomic budget decrement
UPDATE campaigns 
SET remaining_budget = remaining_budget - :amount 
WHERE id = :id AND remaining_budget >= :amount

-- Atomic usage increment
INSERT INTO campaign_usage (...) 
ON CONFLICT (campaign_id, customer_id, date) 
DO UPDATE SET count = count + 1
```

This ensures:
-  No budget over-spending even with concurrent requests
-  Accurate daily usage limits per customer
-  Thread-safe operations without application-level locks

---

## 📝 Sample Usage Flow

### 1. Create a Campaign
```bash
curl -X POST http://localhost:8000/campaigns \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Flash Sale",
    "discount_type": "cart",
    "discount_value": 15,
    "discount_is_percent": true,
    "budget": 5000,
    "duration_days": 1,
    "max_uses_per_customer_per_day": 1,
    "targeted_customer_ids": []
  }'
```

### 2. Check Available Campaigns for Cart
```bash
curl -X POST http://localhost:8000/available-campaigns \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 999,
    "cart_total": 1200,
    "delivery_charge": 80
  }'
```

### 3. Apply Discount (Frontend Logic)
```javascript
// Frontend calculates final price based on API response
const campaigns = await fetchAvailableCampaigns(cartData);
const selectedCampaign = campaigns[0]; // User selects or auto-apply
const finalPrice = cartTotal - selectedCampaign.discount_amount;
```

### 4. Record Usage (After Payment)
```python
# Backend records campaign usage and decrements budget
from app.utils.concurrency import decrement_budget, increment_usage

decrement_budget(db, campaign, discount_amount)  # Atomic
increment_usage(db, campaign_id, customer_id, today)  # Atomic
```

---

## Testing

**Test Suite:** 37 comprehensive tests covering CRUD, business logic, edge cases, and concurrency

**Test Structure:**
```
tests/
├── conftest.py              # Test fixtures and database setup
├── test_crud.py            # 15 CRUD operation tests
├── test_available.py       # 12 available campaigns filtering tests
├── test_concurrency.py     # 2 atomic operation tests
└── test_edge_cases.py      # 8 edge case and validation tests
```

**Run Tests:**
```bash
# All tests
docker-compose exec api pytest -v

# Specific test file
docker-compose exec api pytest tests/test_available.py -v

# Single test
docker-compose exec api pytest tests/test_available.py::test_available_campaigns_basic -v

# With detailed output
docker-compose exec api pytest -v --tb=short
```

**Generated Reports:**
- `test-results.xml` - JUnit XML format (CI/CD integration)
- `test-report.json` - Detailed JSON report with timings

**View Interactive Test Dashboard:**
```bash
# Generate JSON report (if not already generated)
docker-compose exec api pip install pytest-json-report
docker-compose exec api pytest --json-report --json-report-file=/code/test-report.json -v
docker cp campaign-service-api-1:/code/test-report.json ./test-report.json

# Open test-dashboard.html in your browser
start test-dashboard.html  # Windows
# or open test-dashboard.html  # Mac
# or xdg-open test-dashboard.html  # Linux
```

The dashboard provides:
- ✅ Visual test pass/fail statistics
- 📊 Test execution times and metrics
- 🔍 Search and filter by module
- 📦 Grouped by test categories (CRUD, Available Campaigns, Concurrency, Edge Cases)
- 🎨 Professional, client-ready presentation

---

## License

MIT
