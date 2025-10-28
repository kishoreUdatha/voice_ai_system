# Quick Test Guide - New Product Features

## 🚀 Get Started in 5 Minutes

### Step 1: Start the Server

```bash
cd "C:\Users\Lekhana\Desktop\College Projects\Chakri\voice_ai_system\src"
python web_app.py
```

You should see:
```
Voice AI System - Web Server
[OK] FREE AI initialized
[OK] Database connected - X tables loaded
[OK] Database tables initialized
[OK] Web server ready!

Access the application at: http://localhost:5000
```

---

### Step 2: Test Authentication (Using Browser or Postman)

#### Register a New User

**Request:**
```http
POST http://localhost:5000/api/auth/register
Content-Type: application/json

{
  "username": "demo",
  "email": "demo@example.com",
  "password": "demo123",
  "full_name": "Demo User"
}
```

**Expected Response:**
```json
{
  "success": true,
  "message": "User registered successfully",
  "user": {
    "id": 1,
    "username": "demo",
    "email": "demo@example.com",
    "full_name": "Demo User"
  },
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**⚠️ IMPORTANT:** Copy the `token` value - you'll need it for all authenticated requests!

---

#### Login

**Request:**
```http
POST http://localhost:5000/api/auth/login
Content-Type: application/json

{
  "username": "demo",
  "password": "demo123"
}
```

---

### Step 3: Execute Queries (With Authentication)

#### Execute a Query

**Request:**
```http
POST http://localhost:5000/api/query
Authorization: Bearer YOUR_TOKEN_HERE
Content-Type: application/json

{
  "query": "Show me all users"
}
```

**Expected Response:**
```json
{
  "success": true,
  "query": "Show me all users",
  "sql": "SELECT * FROM users",
  "results": [
    {"id": 1, "name": "John Doe", "email": "john@example.com"},
    ...
  ],
  "count": 5,
  "execution_time": 0.042
}
```

✅ **This query is automatically saved to your history!**

---

### Step 4: View Your Query History

**Request:**
```http
GET http://localhost:5000/api/history
Authorization: Bearer YOUR_TOKEN_HERE
```

**Expected Response:**
```json
{
  "success": true,
  "history": [
    {
      "id": 1,
      "natural_query": "Show me all users",
      "sql_query": "SELECT * FROM users",
      "execution_time": 0.042,
      "result_count": 5,
      "status": "success",
      "created_at": "2025-10-18 10:30:45"
    }
  ],
  "count": 1
}
```

---

### Step 5: Save a Query as Favorite

**Request:**
```http
POST http://localhost:5000/api/saved
Authorization: Bearer YOUR_TOKEN_HERE
Content-Type: application/json

{
  "name": "All Users Report",
  "natural_query": "Show me all users",
  "sql_query": "SELECT * FROM users",
  "description": "Gets all users in the system",
  "folder": "reports",
  "is_favorite": true
}
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Query saved successfully",
  "query_id": 1
}
```

---

### Step 6: Get Your Favorite Queries

**Request:**
```http
GET http://localhost:5000/api/saved/favorites
Authorization: Bearer YOUR_TOKEN_HERE
```

**Expected Response:**
```json
{
  "success": true,
  "favorites": [
    {
      "id": 1,
      "name": "All Users Report",
      "natural_query": "Show me all users",
      "sql_query": "SELECT * FROM users",
      "description": "Gets all users in the system",
      "folder": "reports",
      "is_favorite": 1,
      "created_at": "2025-10-18 10:35:00"
    }
  ],
  "count": 1
}
```

---

## 🧪 Testing with cURL (Command Line)

### 1. Register
```bash
curl -X POST http://localhost:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"test\",\"email\":\"test@example.com\",\"password\":\"test123\"}"
```

### 2. Login (Save the token)
```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"test\",\"password\":\"test123\"}"
```

### 3. Execute Query
```bash
curl -X POST http://localhost:5000/api/query \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d "{\"query\":\"Show me all products\"}"
```

### 4. Get History
```bash
curl http://localhost:5000/api/history \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

---

## 🧪 Testing with Python

```python
import requests

BASE_URL = "http://localhost:5000"

# 1. Register
response = requests.post(f"{BASE_URL}/api/auth/register", json={
    "username": "python_user",
    "email": "python@example.com",
    "password": "python123"
})
print("Register:", response.json())

# 2. Login
response = requests.post(f"{BASE_URL}/api/auth/login", json={
    "username": "python_user",
    "password": "python123"
})
token = response.json()['token']
headers = {"Authorization": f"Bearer {token}"}
print("Login successful!")

# 3. Execute Query
response = requests.post(f"{BASE_URL}/api/query",
    headers=headers,
    json={"query": "Show me all users"}
)
print("Query Result:", response.json())

# 4. Get History
response = requests.get(f"{BASE_URL}/api/history", headers=headers)
print("History:", response.json())

# 5. Save as Favorite
response = requests.post(f"{BASE_URL}/api/saved",
    headers=headers,
    json={
        "name": "My Favorite Query",
        "natural_query": "Show me all users",
        "sql_query": "SELECT * FROM users",
        "is_favorite": True
    }
)
print("Saved:", response.json())

# 6. Get Favorites
response = requests.get(f"{BASE_URL}/api/saved/favorites", headers=headers)
print("Favorites:", response.json())
```

---

## 📱 Testing with Postman

1. **Import Collection**:
   - Create a new collection called "Voice AI System"
   - Add the endpoints listed above

2. **Set Environment Variables**:
   - Create variable: `base_url` = `http://localhost:5000`
   - Create variable: `token` = (paste your token here after login)

3. **Test Flow**:
   1. Register → Save token
   2. Login → Update token variable
   3. Execute query → See results
   4. Get history → See saved queries
   5. Save query → Create favorite
   6. Get favorites → See favorite queries

---

## ✅ What to Verify

After testing, you should see:

1. **User Created**: New user in `users` table
2. **Authentication Works**: Receive valid JWT token
3. **Queries Tracked**: Each query appears in `query_history` table
4. **Queries Saved**: Saved queries in `saved_queries` table
5. **Favorites Work**: Can mark/unmark favorites
6. **Search Works**: Can search query history
7. **Folders Work**: Can organize queries by folder

---

## 🐛 Troubleshooting

### "Database is locked"
- **Cause**: Another process is using the database
- **Fix**: Close other connections or restart the server

### "Authentication required"
- **Cause**: Missing or invalid token
- **Fix**: Make sure you're including: `Authorization: Bearer YOUR_TOKEN`

### "User already exists"
- **Cause**: Username or email already registered
- **Fix**: Use a different username/email or login with existing credentials

### "Token has expired"
- **Cause**: Token is older than 24 hours
- **Fix**: Login again to get a new token

---

## 📊 Check Your Database

You can inspect the database to see the data:

```bash
cd "C:\Users\Lekhana\Desktop\College Projects\Chakri\voice_ai_system\data"
sqlite3 database.db
```

Then run:
```sql
-- See all users
SELECT * FROM users;

-- See query history
SELECT id, natural_query, status, created_at FROM query_history;

-- See saved queries
SELECT id, name, folder, is_favorite FROM saved_queries;
```

---

## 🎉 Success Indicators

You've successfully tested the features if you can:

- ✅ Register a new user
- ✅ Login and receive a JWT token
- ✅ Execute natural language queries
- ✅ See queries in history
- ✅ Save queries as favorites
- ✅ Search your query history
- ✅ Organize queries in folders

---

## 📚 Next Steps

1. **Build Frontend UI** - Create beautiful web pages
2. **Add More Features** - Implement query sharing, teams
3. **Deploy to Production** - Host on cloud platform
4. **Collect User Feedback** - Get real users testing

---

## 📖 Full Documentation

- **API Reference**: `PRODUCT_FEATURES_GUIDE.md`
- **Implementation Details**: `IMPLEMENTATION_SUMMARY.md`
- **Original Docs**: `README.md`, `QUICKSTART.md`

---

**Happy Testing! 🚀**
