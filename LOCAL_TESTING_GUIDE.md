# 🏠 LOCAL TESTING GUIDE

## ✅ YOUR SERVER IS RUNNING!

Your Voice AI Database System is now running locally at:
- **URL:** http://localhost:5000
- **Local Network:** http://192.168.29.116:5000 (accessible from other devices on your network)

---

## 🧪 **TEST THE APPLICATION NOW** (10 minutes)

### **Step 1: Access the Application**
Open your browser and go to:
```
http://localhost:5000
```

You should see the **landing page** with:
- Beautiful gradient design
- "Get Started" button
- Feature highlights

---

### **Step 2: Create an Account**
1. Click "Get Started" or "Sign Up"
2. Fill in the registration form:
   - Username: `testuser`
   - Email: `test@example.com`
   - Password: `password123`
3. Click "Sign Up"
4. You'll be redirected to the **Dashboard**

---

### **Step 3: Check Subscription Widget** ✨
Look at the **top-right** of the dashboard (next to your profile):
- You should see a subscription widget showing **"Free"** plan
- This confirms the subscription system is working!

---

### **Step 4: Test Free Plan (10 Queries/Day)**

1. **Try a Query:**
   - Type: `"Show me all users"`
   - Click "Execute"
   - You should see results!

2. **Check Usage:**
   - The subscription widget should update showing: `1/10 queries`
   - This confirms usage tracking is working!

3. **Try More Queries:**
   - Run 5-10 more queries
   - Watch the counter increase: `2/10`, `3/10`, etc.
   - The progress bar should fill up (green → orange → red)

4. **Test Limit (Optional):**
   - If you run 11+ queries, you should get an error:
   - "Daily query limit reached (10 queries)"
   - This confirms limit enforcement is working! ✅

---

### **Step 5: View Pricing Page** 💰

1. Click on the **subscription widget** in the top-right
2. OR go to: http://localhost:5000/pricing
3. You should see:
   - **Free Plan** (Current Plan - button disabled)
   - **Pro Plan** ($19/month)
   - **Enterprise Plan** ($99/month)
   - Feature comparison table at the bottom

---

### **Step 6: Test Features**

#### ✅ **Query History:**
- Click "Library" in the sidebar
- You should see all your past queries
- Try searching for a specific query

#### ✅ **Database Connections:**
- Click "Databases" in the sidebar
- You can add new database connections
- Default SQLite database is already connected

#### ✅ **Export (Pro Feature - Will Be Locked):**
- Try to export results
- You should see a message that this feature requires Pro plan
- This confirms feature gating is working!

---

## 🎨 **WHAT'S WORKING:**

✅ **Landing Page** - Professional design
✅ **Authentication** - Sign up, login, logout
✅ **Dashboard** - Beautiful UI with all features
✅ **Subscription Widget** - Shows current plan and usage
✅ **Free Plan** - 10 queries/day limit
✅ **Usage Tracking** - Real-time counter
✅ **Limit Enforcement** - Blocks queries after limit
✅ **Pricing Page** - Shows all plans and features
✅ **Feature Gating** - Pro/Enterprise features locked
✅ **Database** - 21 tables including subscription tables

---

## 💳 **PAYMENTS (NOT WORKING YET - THAT'S OKAY!)**

When you try to upgrade to Pro/Enterprise:
- You'll get an error: "Payment system not configured"
- This is **expected** because we haven't added Stripe keys yet!

**To enable payments, add Stripe keys to `.env` file:**
```env
STRIPE_SECRET_KEY=sk_test_your_key_here
STRIPE_PUBLISHABLE_KEY=pk_test_your_key_here
```

Then restart the server:
1. Press `Ctrl+C` in the terminal
2. Run: `cd src && python web_app.py`

---

## 🔍 **CHECK THE LOGS**

Your server is running in the terminal. You should see:
```
[OK] FREE AI initialized
[OK] Database connected - 21 tables loaded
[OK] Voice recognition enabled (Whisper ready)
[OK] Web server ready!

Access the application at: http://localhost:5000
```

When you use the app, you'll see logs like:
```
[DEBUG] Query request: user=1
[INFO] Subscription: Free plan, 5/10 queries used
[DEBUG] SQL generated: SELECT * FROM users
```

---

## 🎯 **NEXT STEPS:**

### **Option 1: Keep Testing Locally (WITHOUT Real Payments)**
- Test all features with Free plan
- Try different queries
- Explore the UI
- Share on local network (http://192.168.29.116:5000)
- **Good for:** Development and testing

### **Option 2: Add Stripe Keys (WITH Test Payments)**
1. Get Stripe test keys (see `LAUNCH_GUIDE.md`)
2. Update `.env` file with keys
3. Update price IDs in `src/modules/subscriptions.py`
4. Restart server
5. Test upgrading with test card: 4242 4242 4242 4242
- **Good for:** Testing payment flow before going live

### **Option 3: Deploy to Production**
- Follow `LAUNCH_GUIDE.md` to deploy to Railway
- Get live URL accessible from anywhere
- Add real Stripe keys for real payments
- **Good for:** Going live with actual users

---

## 🆘 **TROUBLESHOOTING**

### **Server Won't Start:**
```bash
# Check if Stripe is installed
python -m pip show stripe

# If not, install it
python -m pip install stripe==7.8.0

# Then restart server
cd src && python web_app.py
```

### **Can't Access localhost:5000:**
- Check if server is running (look for "Web server ready!" message)
- Try http://127.0.0.1:5000 instead
- Check if port 5000 is blocked by firewall

### **Subscription Widget Not Showing:**
- Refresh the page (Ctrl+F5)
- Check browser console for errors (F12 → Console)
- Make sure you're logged in

### **Queries Not Working:**
- Check server logs for errors
- Try a simpler query: "Show all users"
- Make sure database has data

---

## 📊 **SERVER STATUS:**

Current Status: **✅ RUNNING**

- **URL:** http://localhost:5000
- **Port:** 5000
- **Database:** SQLite (21 tables)
- **Tables:** ✅ Subscription tables created
- **Voice:** ✅ Enabled (Whisper ready)
- **AI:** ✅ FREE model initialized
- **Payments:** ⚠️ Not configured (add Stripe keys to enable)

---

## 🎉 **YOU'RE LIVE LOCALLY!**

Your application is:
- ✅ **Running** on your machine
- ✅ **Accessible** at http://localhost:5000
- ✅ **Ready** for testing
- ✅ **Subscription system** fully integrated
- ✅ **Usage tracking** working
- ⚠️ **Payments** require Stripe keys (optional for now)

**Start testing now! Open http://localhost:5000 in your browser!** 🚀

---

## 📞 **NEED HELP?**

- **Server logs:** Check the terminal where server is running
- **Full launch guide:** See `LAUNCH_GUIDE.md`
- **Quick reference:** See `QUICK_LAUNCH_REFERENCE.md`
- **Ready to deploy:** See `READY_TO_LAUNCH.md`

**Enjoy testing your Voice AI Database System!** 🎯
