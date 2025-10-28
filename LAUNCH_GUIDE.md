# 🚀 LAUNCH GUIDE - Go Live TODAY with Test Payments

## ⏱️ Total Time: 2 Hours

---

## 📋 **PRE-LAUNCH CHECKLIST**

### ✅ What's Already Done:
- [x] Subscription system implemented
- [x] Stripe package installed
- [x] Payment integration ready
- [x] Pricing page created
- [x] Usage tracking enabled
- [x] Procfile created for deployment

---

## 🔥 **STEP 1: Get Stripe Test Keys** (10 minutes)

### A. Sign Up for Stripe
1. Go to https://stripe.com
2. Click "Start now" → Sign up
3. Use your business email
4. **Skip activation** (we're using test mode)

### B. Get Test API Keys
1. Go to https://dashboard.stripe.com/test/apikeys
2. Click "Developers" → "API keys"
3. **Copy these keys:**
   - **Secret key** (starts with `sk_test_...`)
   - **Publishable key** (starts with `pk_test_...`)

### C. Create Test Products
1. Go to https://dashboard.stripe.com/test/products
2. Click "Add product"

**Pro Plan:**
- Name: `Pro Plan`
- Description: `Unlimited queries, voice input, export`
- Price: `$19.00 USD`
- Billing: `Recurring` → `Monthly`
- Click "Save" → **Copy the Price ID** (starts with `price_...`)

**Enterprise Plan:**
- Name: `Enterprise Plan`
- Description: `All Pro features + collaboration, API access`
- Price: `$99.00 USD`
- Billing: `Recurring` → `Monthly`
- Click "Save" → **Copy the Price ID** (starts with `price_...`)

---

## 🔧 **STEP 2: Update Configuration** (5 minutes)

### A. Update Stripe Price IDs

Open `src/modules/subscriptions.py` and update:

**Line 43** (Pro Plan):
```python
'price_id': 'price_YOUR_PRO_PRICE_ID_HERE',  # Replace with actual Stripe price ID
```

**Line 69** (Enterprise Plan):
```python
'price_id': 'price_YOUR_ENTERPRISE_PRICE_ID_HERE',  # Replace with actual Stripe price ID
```

### B. Create .env File

Create a file called `.env` in the project root with:

```env
# Stripe Test Keys
STRIPE_SECRET_KEY=sk_test_your_key_from_stripe_dashboard
STRIPE_PUBLISHABLE_KEY=pk_test_your_key_from_stripe_dashboard
STRIPE_WEBHOOK_SECRET=whsec_leave_empty_for_now

# Flask Secret (generate random string)
SECRET_KEY=change_this_to_random_string_xyz123

# Environment
FLASK_ENV=production
```

---

## 🚂 **STEP 3: Deploy to Railway** (30 minutes)

### A. Sign Up for Railway
1. Go to https://railway.app
2. Sign up with GitHub (free, no credit card)
3. Connect your GitHub account

### B. Push to GitHub
If you haven't already:

```bash
cd "C:\Users\Lekhana\Desktop\College Projects\Chakri\voice_ai_system"

# Initialize git (if not done)
git init
git add .
git commit -m "Initial commit - Voice AI Database System"

# Create GitHub repo and push
# (Or use GitHub Desktop app)
```

### C. Deploy on Railway
1. Click "New Project" on Railway
2. Select "Deploy from GitHub repo"
3. Choose your repository
4. Railway will auto-detect Python and deploy

### D. Add Environment Variables
In Railway dashboard:
1. Click your project → "Variables"
2. Add each variable:
   - `STRIPE_SECRET_KEY`: Your sk_test_... key
   - `STRIPE_PUBLISHABLE_KEY`: Your pk_test_... key
   - `SECRET_KEY`: Random string
   - `FLASK_ENV`: `production`

3. Click "Deploy" to restart with new variables

### E. Get Your Live URL
- Railway will give you a URL like: `https://your-app.up.railway.app`
- **This is your live website!**

---

## 🧪 **STEP 4: Test Your Live App** (20 minutes)

### A. Access Your Live Site
1. Open your Railway URL
2. You should see the landing page

### B. Test Free Plan
1. Click "Get Started" or "Sign Up"
2. Create an account
3. Go to Dashboard
4. Try 5-10 queries
5. **Verify:** You can see query count in subscription widget

### C. Test Pro Plan Upgrade
1. Click on subscription widget or go to `/pricing`
2. Click "Subscribe Now" on Pro plan
3. Use **Stripe test card:**
   - Card: `4242 4242 4242 4242`
   - Expiry: Any future date (e.g., `12/25`)
   - CVC: Any 3 digits (e.g., `123`)
   - ZIP: Any 5 digits (e.g., `12345`)

4. **Verify:**
   - Subscription widget shows "Pro"
   - You can run unlimited queries
   - Check Stripe dashboard → Customers (you'll see test payment)

### D. Test Features
- ✅ Voice input (if enabled in Pro plan)
- ✅ Export results (CSV/JSON/Excel)
- ✅ Query history
- ✅ Database connections

---

## 📊 **STEP 5: Monitor in Stripe Dashboard** (5 minutes)

1. Go to https://dashboard.stripe.com/test/payments
2. You'll see all test payments
3. Check customers, subscriptions, invoices

**Everything with "test" in the URL is fake money!**

---

## 🎯 **WHAT YOU HAVE NOW:**

✅ **Live Website** - Accessible from anywhere
✅ **Test Payments** - Users can subscribe with test cards
✅ **Full Features** - All subscription tiers working
✅ **Usage Tracking** - Free plan limited to 10 queries/day
✅ **Beautiful UI** - Professional dashboard and pricing page

---

## 🔄 **NEXT STEPS (Later):**

### To Accept Real Payments (Optional):
1. Complete Stripe activation (business details, bank)
2. Switch to **Live API keys** (sk_live_ and pk_live_)
3. Update Railway environment variables
4. Test with real $1 transaction
5. Set up webhook: `https://your-app.up.railway.app/webhook/stripe`

### Marketing:
1. Share your live URL with users/investors
2. Collect feedback
3. Monitor usage in Stripe dashboard
4. Iterate based on user feedback

---

## 🆘 **TROUBLESHOOTING**

### Server Won't Start:
- Check Railway logs for errors
- Verify all environment variables are set
- Make sure Stripe keys are correct (test mode)

### Can't Subscribe:
- Verify price IDs are correct in `subscriptions.py`
- Check Stripe dashboard → Products
- Use test card: 4242 4242 4242 4242

### Database Errors:
- Railway auto-creates SQLite database
- For production, consider PostgreSQL (Railway offers free tier)

---

## 🎉 **YOU'RE LIVE!**

Share your app:
- Website: `https://your-app.up.railway.app`
- Test Card: 4242 4242 4242 4242
- Demo Account: Create one and share credentials

**Congratulations! Your Voice AI Database System is LIVE! 🚀**

---

## 📞 **SUPPORT**

- Stripe Dashboard: https://dashboard.stripe.com/test
- Railway Dashboard: https://railway.app/dashboard
- Stripe Docs: https://stripe.com/docs
- Railway Docs: https://docs.railway.app

---

**Time to launch: NOW! Follow these steps and you'll be live in 2 hours!** 🎯
