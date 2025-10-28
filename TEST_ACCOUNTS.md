# Test Accounts - Voice AI Database System

## Account Credentials

### Existing Account (Already Created)
```
Email: demo@example.com
Password: demo123
Plan: PRO (Unlimited queries)
Status: Active
```

### New Test Accounts (Just Created)

#### 1. Free Plan Test Account
```
Email: test@example.com
Password: test123
Username: testuser
Plan: FREE
Queries Per Day: 10
Database Connections: 1
```

#### 2. Pro Plan Test Account
```
Email: pro@example.com
Password: pro123
Username: prouser
Plan: PRO
Queries Per Day: UNLIMITED
Database Connections: 5
Features: Voice input, Export, Scheduled queries
```

#### 3. Enterprise Plan Test Account
```
Email: enterprise@example.com
Password: enterprise123
Username: enterprise
Plan: ENTERPRISE
Queries Per Day: UNLIMITED
Database Connections: UNLIMITED
Features: All Pro features + Team collaboration + API access
```

---

## How to Login

1. **Open Login Page:**
   ```
   http://localhost:5000/auth
   ```

2. **Enter Credentials:**
   - Use any email/password combination from above
   - Click "Login"

3. **Dashboard Access:**
   - After login, you'll be redirected to `/dashboard`
   - Your plan and query limits will be displayed in the top right corner

---

## Subscription Button Fixes Applied

### Issue #1: Stripe IntegrationError ✅ FIXED
**Problem:** JavaScript error "Please call Stripe() with your publishable key. You used an empty string."

**Solution:** Disabled Stripe initialization in demo mode
- File: `src/templates/pricing.html` (line 409-411)
- Stripe not needed for demo subscriptions
- Can be re-enabled for production

### Issue #2: 500 Internal Server Error ✅ FIXED
**Problem:** Subscription API endpoint returning 500 errors

**Solution:** Implemented demo mode subscription system
- File: `src/web_app.py` (lines 3023-3048)
- Bypasses Stripe payment gateway
- Direct database updates
- No payment required

### Issue #3: Missing Error Logging ✅ FIXED
**Problem:** Couldn't debug subscription failures

**Solution:** Added detailed error logging
- File: `src/web_app.py` (lines 3088-3095)
- Prints full traceback on errors
- Helps identify issues quickly

---

## Testing Subscription Buttons

### Step 1: Login with Test Account
```
1. Go to http://localhost:5000/auth
2. Login with any test account above
3. You'll be redirected to dashboard
```

### Step 2: Go to Pricing Page
```
1. Click "Pricing" in navigation OR
2. Go directly to http://localhost:5000/pricing
```

### Step 3: Click Subscribe Button
```
1. Choose a plan (Free, Pro, or Enterprise)
2. Click "Subscribe Now" or "Get Started"
3. Watch for success message
4. Auto-redirect to dashboard after 2 seconds
```

### Expected Behavior
- ✅ No Stripe error in browser console
- ✅ Loading spinner appears
- ✅ Success message: "Successfully subscribed to [PLAN] plan!"
- ✅ Automatic redirect to dashboard
- ✅ Plan updated in database immediately
- ✅ New query limits active

---

## Subscription Plans Comparison

| Feature | Free | Pro | Enterprise |
|---------|------|-----|------------|
| **Queries/Day** | 10 | ✅ Unlimited | ✅ Unlimited |
| **DB Connections** | 1 | 5 | ✅ Unlimited |
| **Voice Input** | ❌ | ✅ | ✅ |
| **Export Data** | ❌ | ✅ CSV/JSON/Excel | ✅ CSV/JSON/Excel |
| **Scheduled Queries** | ❌ | ✅ | ✅ |
| **Team Collaboration** | ❌ | ❌ | ✅ |
| **API Access** | ❌ | ❌ | ✅ |
| **Support** | Community | Email | Priority |
| **Price** | $0 | $19/month | $99/month |

---

## Verifying Subscription Status

### Method 1: Dashboard UI
1. Login to account
2. Look at top right corner
3. Should show: "Current Plan: [PLAN NAME]"

### Method 2: Database Query
```bash
cd "C:\Users\Lekhana\Desktop\College Projects\Chakri\voice_ai_system"
sqlite3 ./data/database.db "SELECT email, subscription_plan, subscription_status FROM users;"
```

### Method 3: API Call
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" http://localhost:5000/api/subscription
```

---

## Troubleshooting

### Button Still Shows Error?

**1. Clear Browser Cache:**
```
Press Ctrl + Shift + Delete
Select "Cached images and files"
Click "Clear data"
Refresh page (Ctrl + F5)
```

**2. Check Browser Console:**
```
Press F12
Go to "Console" tab
Look for any JavaScript errors
Should see NO Stripe errors
```

**3. Check Server Logs:**
```
Look for: "[SUBSCRIPTION] User X upgraded to Y plan (demo mode)"
If errors: Check traceback printed in console
```

**4. Verify Login:**
```
Open browser console (F12)
Type: localStorage.getItem('token')
Should return a JWT token (not null)
If null: Login again
```

### Database Schema Issues?

**Check if subscription columns exist:**
```bash
cd "C:\Users\Lekhana\Desktop\College Projects\Chakri\voice_ai_system"
sqlite3 ./data/database.db "PRAGMA table_info(users);"
```

**Should see columns:**
- subscription_plan
- subscription_status
- subscription_start_date
- subscription_end_date
- stripe_customer_id
- stripe_subscription_id

If missing, run:
```bash
python -c "
import sys
sys.path.insert(0, './src')
from modules.subscriptions import SubscriptionManager
sm = SubscriptionManager('./data/database.db')
print('Subscription tables initialized!')
"
```

---

## For Production Deployment

When you want to enable REAL Stripe payments:

### 1. Get Stripe Keys
```
Sign up at: https://stripe.com
Get keys from: Dashboard → Developers → API keys
```

### 2. Set Environment Variables
```bash
export STRIPE_SECRET_KEY=sk_live_...
export STRIPE_PUBLISHABLE_KEY=pk_live_...
```

### 3. Update Code

**In `src/web_app.py` (lines 3023-3086):**
- Remove demo mode code (lines 3023-3048)
- Uncomment production code (lines 3050-3086)

**In `src/templates/pricing.html` (line 409-411):**
- Uncomment: `const stripe = Stripe('{{ stripe_publishable_key }}');`
- Remove demo mode comment

### 4. Configure Price IDs

**In `src/modules/subscriptions.py`:**
```python
SUBSCRIPTION_PLANS = {
    'pro': {
        'price_id': 'price_XXX...',  # Real Stripe price ID
        ...
    },
    'enterprise': {
        'price_id': 'price_YYY...',  # Real Stripe price ID
        ...
    }
}
```

---

## Server Status

**Running:** ✅ http://localhost:5000

**Endpoints Working:**
- ✅ `/auth` - Login/Register
- ✅ `/dashboard` - Main dashboard
- ✅ `/pricing` - Subscription plans
- ✅ `/api/subscription/create` - Create subscription (demo mode)
- ✅ `/api/subscription` - Get current subscription
- ✅ `/api/subscription/cancel` - Cancel subscription

---

## Quick Start Guide

### New User Registration
```
1. Go to http://localhost:5000/auth
2. Click "Sign Up" tab
3. Enter details
4. Default plan: FREE
5. Can upgrade from /pricing page
```

### Existing User Login
```
1. Go to http://localhost:5000/auth
2. Enter one of the test account emails above
3. Enter corresponding password
4. Click "Login"
5. Redirected to dashboard
```

### Upgrade Subscription
```
1. Login to account
2. Go to http://localhost:5000/pricing
3. Click "Subscribe Now" on desired plan
4. Instant activation (no payment in demo mode)
5. Enjoy new features!
```

---

## Summary

✅ **3 new test accounts created**
✅ **Stripe JavaScript error fixed**
✅ **500 server error fixed**
✅ **Demo mode subscriptions working**
✅ **Error logging enabled**
✅ **All subscription buttons functional**

**Status:** READY FOR TESTING

**Next Steps:**
1. Try logging in with test accounts
2. Test subscription upgrades on /pricing page
3. Verify query limits based on plan
4. Test switching between plans

---

**Created:** 2025-10-22
**Version:** Demo Mode v1.0
**Purpose:** Testing & Development

---

*All test accounts are for demonstration purposes only. No real payment processing in demo mode.*
