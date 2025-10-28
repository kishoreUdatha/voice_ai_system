# 💳 Subscription System - Implementation Guide

## ✅ What's Been Added

### 1. Subscription Management Module
**File:** `src/modules/subscriptions.py`

**Features:**
- ✅ 3 Subscription tiers (Free, Pro, Enterprise)
- ✅ Usage tracking (queries per day)
- ✅ Stripe payment integration
- ✅ Subscription management (create, cancel, upgrade)
- ✅ Payment history
- ✅ Feature limits enforcement

### 2. Subscription Plans

| Feature | Free | Pro ($19/mo) | Enterprise ($99/mo) |
|---------|------|--------------|---------------------|
| **Queries/day** | 10 | Unlimited | Unlimited |
| **Databases** | 1 | 5 | Unlimited |
| **Voice Input** | ❌ | ✅ | ✅ |
| **Export** | ❌ | ✅ | ✅ |
| **Collaboration** | ❌ | ❌ | ✅ |
| **Scheduled Queries** | ❌ | ✅ | ✅ |
| **API Access** | ❌ | ❌ | ✅ |
| **Support** | Community | Email | Priority |

### 3. Dependencies Added
**File:** `requirements.txt`
- ✅ `stripe==7.8.0` - Payment processing

---

## 🔧 Next Steps to Complete

### Step 1: Install Stripe Package
```bash
pip install stripe==7.8.0
```

### Step 2: Get Stripe API Keys

1. **Sign up for Stripe:**
   - Go to https://stripe.com
   - Create account (free)
   - Get test keys first

2. **Get API Keys:**
   - Dashboard → Developers → API keys
   - **Secret Key** (starts with `sk_test_...`)
   - **Publishable Key** (starts with `pk_test_...`)

3. **Create Price IDs:**
   - Dashboard → Products → Create Product
   - Create "Pro Plan" - $19/month recurring
   - Copy Price ID (starts with `price_...`)
   - Create "Enterprise Plan" - $99/month recurring
   - Copy Price ID

### Step 3: Add Environment Variables

Create/Update `.env` file:
```env
# Stripe Configuration
STRIPE_SECRET_KEY=sk_test_your_secret_key_here
STRIPE_PUBLISHABLE_KEY=pk_test_your_publishable_key_here
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret_here

# Update these in subscriptions.py:
# Line 30: price_id for Pro plan
# Line 54: price_id for Enterprise plan
```

### Step 4: Update Subscription Module

Edit `src/modules/subscriptions.py`:

**Line 30:** Replace `'price_id': 'price_pro_monthly'` with your actual Price ID
**Line 54:** Replace `'price_id': 'price_enterprise_monthly'` with your actual Price ID

### Step 5: Initialize Database Tables

Run this Python script once:
```python
from modules.subscriptions import SubscriptionManager

# Initialize subscription tables
manager = SubscriptionManager()
print("Subscription tables created!")
```

Or restart your web app - it will auto-create tables.

---

## 📊 How to Use the Subscription System

### Check User's Plan
```python
from modules.subscriptions import SubscriptionManager

manager = SubscriptionManager()
subscription = manager.get_user_subscription(user_id=1)

print(f"Plan: {subscription['plan']}")
print(f"Status: {subscription['status']}")
```

### Check Usage Limits
```python
# Before allowing a query
limit_check = manager.check_usage_limit(user_id=1, usage_type='queries')

if limit_check['allowed']:
    # Allow query
    manager.increment_usage(user_id=1, usage_type='queries')
else:
    # Show upgrade message
    print(limit_check['reason'])
```

### Create Subscription
```python
# For Free plan
result = manager.create_subscription(user_id=1, plan='free')

# For Paid plans (requires Stripe customer ID)
customer_id = manager.create_stripe_customer(
    user_id=1,
    email='user@example.com',
    name='John Doe'
)

result = manager.create_subscription(
    user_id=1,
    plan='pro',
    stripe_customer_id=customer_id
)
```

---

## 🌐 Web Integration (Needed)

### 1. Add Routes to `web_app.py`

```python
from modules.subscriptions import SubscriptionManager, SUBSCRIPTION_PLANS

# Initialize subscription manager
subscription_manager = SubscriptionManager()

# Pricing page
@app.route('/pricing')
def pricing():
    plans = SUBSCRIPTION_PLANS
    return render_template('pricing.html', plans=plans)

# Subscription management
@app.route('/api/subscription', methods=['GET'])
@login_required
def get_subscription():
    user = get_current_user()
    subscription = subscription_manager.get_user_subscription(user['user_id'])
    usage = subscription_manager.get_usage_today(user['user_id'])

    return jsonify({
        'success': True,
        'subscription': subscription,
        'usage': usage
    })

# Create subscription
@app.route('/api/subscription/create', methods=['POST'])
@login_required
def create_subscription():
    user = get_current_user()
    data = request.get_json()
    plan = data.get('plan')

    # Create Stripe customer if doesn't exist
    if not user.get('stripe_customer_id'):
        customer_id = subscription_manager.create_stripe_customer(
            user_id=user['user_id'],
            email=user['email'],
            name=user.get('full_name')
        )
    else:
        customer_id = user['stripe_customer_id']

    # Create subscription
    result = subscription_manager.create_subscription(
        user_id=user['user_id'],
        plan=plan,
        stripe_customer_id=customer_id
    )

    return jsonify(result)

# Cancel subscription
@app.route('/api/subscription/cancel', methods=['POST'])
@login_required
def cancel_subscription():
    user = get_current_user()
    result = subscription_manager.cancel_subscription(user['user_id'])
    return jsonify(result)

# Stripe webhook (for payment notifications)
@app.route('/webhook/stripe', methods=['POST'])
def stripe_webhook():
    payload = request.get_data(as_text=True)
    sig_header = request.headers.get('Stripe-Signature')

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, os.environ.get('STRIPE_WEBHOOK_SECRET')
        )

        # Handle different event types
        if event['type'] == 'customer.subscription.updated':
            # Update subscription status
            pass
        elif event['type'] == 'customer.subscription.deleted':
            # Cancel subscription
            pass
        elif event['type'] == 'invoice.payment_succeeded':
            # Record payment
            pass

        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 400
```

### 2. Enforce Limits in Query Execution

Update the query execution route:

```python
@app.route('/api/query', methods=['POST'])
@login_required
def process_query():
    user = get_current_user()

    # Check usage limits
    limit_check = subscription_manager.check_usage_limit(
        user_id=user['user_id'],
        usage_type='queries'
    )

    if not limit_check['allowed']:
        return jsonify({
            'success': False,
            'error': limit_check['reason'],
            'upgrade_required': True,
            'current_plan': subscription_manager.get_user_subscription(user['user_id'])['plan']
        }), 403

    # Process query...
    # ... your existing code ...

    # Increment usage counter
    subscription_manager.increment_usage(user['user_id'], 'queries')

    # Return results
    return jsonify(results)
```

---

## 🎨 Create Pricing Page

**File:** `src/templates/pricing.html`

```html
<!DOCTYPE html>
<html>
<head>
    <title>Pricing - Voice AI Database</title>
    <script src="https://js.stripe.com/v3/"></script>
</head>
<body>
    <h1>Choose Your Plan</h1>

    <div class="pricing-cards">
        {% for plan_id, plan in plans.items() %}
        <div class="pricing-card">
            <h2>{{ plan.name }}</h2>
            <div class="price">
                {% if plan.price == 0 %}
                    Free
                {% else %}
                    ${{ plan.price }}/month
                {% endif %}
            </div>

            <ul class="features">
                {% for feature in plan.features %}
                <li>{{ feature }}</li>
                {% endfor %}
            </ul>

            <button onclick="selectPlan('{{ plan_id }}')">
                {% if plan.price == 0 %}
                    Get Started
                {% else %}
                    Subscribe Now
                {% endif %}
            </button>
        </div>
        {% endfor %}
    </div>

    <script>
        const stripe = Stripe('{{ stripe_publishable_key }}');

        async function selectPlan(plan) {
            if (plan === 'free') {
                // Redirect to signup
                window.location.href = '/auth?signup=true';
            } else {
                // Create subscription
                const response = await fetch('/api/subscription/create', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ plan: plan })
                });

                const data = await response.json();

                if (data.success) {
                    alert('Subscription created!');
                    window.location.href = '/dashboard';
                } else {
                    alert('Error: ' + data.error);
                }
            }
        }
    </script>
</body>
</html>
```

---

## 📱 Usage Dashboard

Add to `dashboard.html`:

```html
<div class="subscription-widget">
    <h3>Your Plan: <span id="current-plan"></span></h3>
    <p>Queries today: <span id="queries-used"></span> / <span id="queries-limit"></span></p>
    <div class="progress-bar">
        <div id="usage-progress"></div>
    </div>
    <a href="/pricing">Upgrade Plan</a>
</div>

<script>
async function loadSubscription() {
    const response = await fetch('/api/subscription');
    const data = await response.json();

    document.getElementById('current-plan').textContent = data.subscription.plan_details.name;
    document.getElementById('queries-used').textContent = data.usage.queries_count;

    const limit = data.subscription.plan_details.limits.queries_per_day;
    document.getElementById('queries-limit').textContent = limit === -1 ? 'Unlimited' : limit;

    if (limit !== -1) {
        const percent = (data.usage.queries_count / limit) * 100;
        document.getElementById('usage-progress').style.width = percent + '%';
    }
}

loadSubscription();
</script>
```

---

## 🧪 Testing

### Test in Development

1. **Use Stripe Test Mode:**
   - Use test API keys (starting with `sk_test_` and `pk_test_`)
   - Use test card: `4242 4242 4242 4242`
   - Any future expiry date
   - Any CVC

2. **Test Scenarios:**
   ```python
   # Test free plan limits
   for i in range(15):
       result = manager.check_usage_limit(user_id=1, usage_type='queries')
       if result['allowed']:
           manager.increment_usage(user_id=1, 'queries')
           print(f"Query {i+1}: Allowed")
       else:
           print(f"Query {i+1}: Blocked - {result['reason']}")
   ```

3. **Test Subscription Flow:**
   - Sign up new user
   - Check they're on Free plan
   - Upgrade to Pro
   - Verify unlimited queries
   - Cancel subscription
   - Verify downgrade to Free

---

## 🚀 Production Deployment

### Before Launch:

1. **Switch to Live Stripe Keys:**
   - Get live API keys (starting with `sk_live_` and `pk_live_`)
   - Update `.env` file
   - Test with real $1 transaction

2. **Set Up Webhook:**
   - Stripe Dashboard → Developers → Webhooks
   - Add endpoint: `https://yourdomain.com/webhook/stripe`
   - Select events: `customer.subscription.*`, `invoice.*`
   - Copy webhook secret to `.env`

3. **Legal Requirements:**
   - Add Terms of Service
   - Add Privacy Policy
   - Add Refund Policy
   - Display clearly on pricing page

4. **Email Notifications:**
   - Subscription confirmed
   - Payment received
   - Subscription cancelled
   - Payment failed

---

## 💰 Pricing Recommendations

### Current Setup:
- **Free:** $0 (10 queries/day)
- **Pro:** $19/month (unlimited)
- **Enterprise:** $99/month (unlimited + teams)

### Alternative Pricing Models:

**Option A: Usage-Based**
- Free: 10 queries/day
- Starter: $9/month (100 queries/day)
- Pro: $29/month (unlimited)
- Enterprise: $99/month (unlimited + teams)

**Option B: Annual Discount**
- Pro: $19/month or $190/year (save $38)
- Enterprise: $99/month or $990/year (save $198)

---

## 📊 Analytics to Track

1. **Conversion Rate:**
   - Free → Pro upgrades
   - Pro → Enterprise upgrades

2. **Churn Rate:**
   - Monthly cancellations
   - Reasons for cancellation

3. **Usage Patterns:**
   - Queries per user
   - Feature usage by plan
   - Most valuable features

4. **Revenue Metrics:**
   - Monthly Recurring Revenue (MRR)
   - Customer Lifetime Value (LTV)
   - Average Revenue Per User (ARPU)

---

## ✅ Implementation Checklist

- [x] Create subscription module
- [x] Define subscription plans
- [x] Add Stripe dependency
- [ ] Get Stripe API keys
- [ ] Update price IDs in code
- [ ] Add subscription routes to web_app.py
- [ ] Create pricing page HTML
- [ ] Add usage limits to query execution
- [ ] Create subscription dashboard
- [ ] Test with Stripe test cards
- [ ] Set up webhook endpoint
- [ ] Add email notifications
- [ ] Create Terms of Service
- [ ] Switch to live Stripe keys
- [ ] Launch!

---

## 🆘 Troubleshooting

### Stripe Connection Failed
```python
# Check if API key is set
import os
print(os.environ.get('STRIPE_SECRET_KEY'))

# Test connection
import stripe
stripe.api_key = 'your_key_here'
customers = stripe.Customer.list(limit=1)
print("✅ Stripe connected!")
```

### Usage Limits Not Working
```python
# Check subscription status
sub = manager.get_user_subscription(user_id=1)
print(f"Plan: {sub['plan']}, Status: {sub['status']}")

# Check today's usage
usage = manager.get_usage_today(user_id=1)
print(f"Queries today: {usage['queries_count']}")
```

### Database Migration Needed
```bash
# Backup database first
cp data/database.db data/database.backup.db

# Run migration (automatically done on app start)
python -c "from modules.subscriptions import SubscriptionManager; SubscriptionManager()"
```

---

## 🎯 Next Steps

**Immediate (Today):**
1. Install Stripe: `pip install stripe`
2. Sign up for Stripe account
3. Get test API keys

**This Week:**
1. Add subscription routes to web_app.py
2. Create pricing page
3. Test with test cards
4. Add usage limits to queries

**Before Launch:**
1. Switch to live Stripe keys
2. Set up webhooks
3. Add legal pages
4. Test end-to-end

---

**Need help with any step? Ask me!** 🚀

I can help you:
- Set up Stripe account
- Create the pricing page
- Add the routes to web_app.py
- Test the subscription flow
- Deploy to production
