# 🚀 QUICK LAUNCH REFERENCE

## ⚡ 60-SECOND OVERVIEW

**Goal:** Launch your Voice AI Database System with test payments TODAY
**Time:** 2 hours
**Platform:** Railway.app (free, no credit card)
**Payment:** Stripe test mode (fake money)

---

## 📝 CHECKLIST (Print This!)

### ✅ **Phase 1: Stripe Setup** (10 min)
- [ ] Sign up at https://stripe.com
- [ ] Get test keys from https://dashboard.stripe.com/test/apikeys
  - [ ] Copy Secret Key (sk_test_...)
  - [ ] Copy Publishable Key (pk_test_...)
- [ ] Create Products at https://dashboard.stripe.com/test/products
  - [ ] Pro Plan: $19/month → Copy Price ID
  - [ ] Enterprise: $99/month → Copy Price ID

### ✅ **Phase 2: Update Code** (5 min)
- [ ] Open `src/modules/subscriptions.py`
- [ ] Line 43: Replace with Pro price ID
- [ ] Line 69: Replace with Enterprise price ID
- [ ] Save file

### ✅ **Phase 3: Deploy** (30 min)
- [ ] Sign up at https://railway.app
- [ ] Connect GitHub
- [ ] Push code to GitHub repo
- [ ] Deploy from GitHub on Railway
- [ ] Add environment variables in Railway:
  - [ ] STRIPE_SECRET_KEY
  - [ ] STRIPE_PUBLISHABLE_KEY
  - [ ] SECRET_KEY (any random string)
  - [ ] FLASK_ENV=production
- [ ] Wait for deployment (5-10 min)
- [ ] Get your live URL

### ✅ **Phase 4: Test** (20 min)
- [ ] Open your live URL
- [ ] Sign up for account
- [ ] Test free plan (10 queries)
- [ ] Upgrade to Pro with test card:
  - Card: 4242 4242 4242 4242
  - Expiry: 12/25
  - CVC: 123
  - ZIP: 12345
- [ ] Verify unlimited queries work
- [ ] Check Stripe dashboard for test payment

---

## 🔑 KEY INFORMATION

### Stripe Test Card
```
Card Number: 4242 4242 4242 4242
Expiry: Any future date (12/25)
CVC: Any 3 digits (123)
ZIP: Any 5 digits (12345)
```

### Stripe Dashboards
- **Test Mode:** https://dashboard.stripe.com/test
- **API Keys:** https://dashboard.stripe.com/test/apikeys
- **Products:** https://dashboard.stripe.com/test/products
- **Payments:** https://dashboard.stripe.com/test/payments

### Railway
- **Dashboard:** https://railway.app/dashboard
- **Docs:** https://docs.railway.app

---

## 📋 ENVIRONMENT VARIABLES

Copy this into Railway → Variables:

```
STRIPE_SECRET_KEY=sk_test_your_key_here
STRIPE_PUBLISHABLE_KEY=pk_test_your_key_here
SECRET_KEY=random_string_change_this_12345xyz
FLASK_ENV=production
```

---

## 🎯 SUBSCRIPTION TIERS

| Plan | Price | Queries | Features |
|------|-------|---------|----------|
| **Free** | $0 | 10/day | Basic queries, 1 database |
| **Pro** | $19/mo | Unlimited | Voice input, Export, 5 databases |
| **Enterprise** | $99/mo | Unlimited | All Pro + Collaboration, API, Priority support |

---

## 🆘 QUICK TROUBLESHOOTING

**Server won't start on Railway?**
→ Check logs, verify environment variables

**Can't subscribe?**
→ Verify price IDs in subscriptions.py, use test card

**Subscription widget not showing?**
→ Check browser console for errors, verify API keys

**Database errors?**
→ Railway uses SQLite by default (works fine for testing)

---

## ✨ WHAT YOU'LL HAVE AFTER LAUNCH

✅ **Live website** at https://your-app.up.railway.app
✅ **Test payments** working (users can subscribe)
✅ **All features** enabled (Free, Pro, Enterprise)
✅ **Usage tracking** (Free plan limited to 10 queries/day)
✅ **Professional UI** (Dashboard, pricing page, subscription widget)

---

## 🎉 SUCCESS CRITERIA

Your launch is successful when:
- ✅ You can access your Railway URL
- ✅ Users can sign up and create accounts
- ✅ Free users are limited to 10 queries/day
- ✅ Users can upgrade with test card
- ✅ Pro users have unlimited queries
- ✅ You see test payments in Stripe dashboard

---

## 🚀 READY TO LAUNCH?

**RIGHT NOW, DO THIS:**

1. Open https://stripe.com → Sign up (5 min)
2. Get test API keys
3. Create Pro and Enterprise products
4. Update price IDs in code
5. Deploy to Railway
6. TEST IT!

**You'll be live in 2 hours! Let's go! 🎯**

---

## 📞 NEED HELP?

- Full guide: See `LAUNCH_GUIDE.md`
- Stripe docs: https://stripe.com/docs
- Railway docs: https://docs.railway.app

**GO LIVE NOW! 🚀**
