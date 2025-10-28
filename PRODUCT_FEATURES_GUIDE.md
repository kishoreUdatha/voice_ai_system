# Voice AI System - Product Features Guide

## Overview
This document covers all the **advanced product features** that have been added to transform the Voice AI System into a production-ready product.

---

## Table of Contents
1. [New Features Summary](#new-features-summary)
2. [Authentication System](#authentication-system)
3. [Query History](#query-history)
4. [Saved Queries & Favorites](#saved-queries--favorites)
5. [PostgreSQL Support](#postgresql-support)
6. [API Documentation](#api-documentation)
7. [Installation & Setup](#installation--setup)
8. [Usage Examples](#usage-examples)
9. [Database Schema](#database-schema)

---

## New Features Summary

### ✅ Completed Features

1. **User Authentication & Authorization**
   - User registration and login
   - JWT token-based authentication
   - Role-based access control (user, admin, analyst)
   - Secure password hashing with bcrypt
   - Session management

2. **Query History**
   - Automatic tracking of all queries
   - Success/failure status tracking
   - Execution time metrics
   - Error logging
   - Search functionality
   - User-specific history

3. **Saved Queries & Favorites**
   - Save frequently-used queries
   - Organize queries in folders
   - Tag queries for easy discovery
   - Mark queries as favorites
   - Share queries with teams (endpoints ready)

4. **PostgreSQL Database Support**
   - Full PostgreSQL integration
   - Schema introspection
   - Support for SQLite, MySQL, and PostgreSQL
   - Easy database switching via configuration

5. **Enhanced API Endpoints**
   - 15+ new REST API endpoints
   - Authentication endpoints
   - History management endpoints
   - Saved query management endpoints
   - Optional authentication (works with/without login)

---

## Authentication System

### Features
- **Secure Authentication**: bcrypt password hashing
- **JWT Tokens**: Stateless authentication with 24-hour expiration
- **Role-Based Access**: Support for user, admin, and analyst roles
- **User Profiles**: Full name, email, username management
- **Session Tracking**: Last login time, active status

### User Roles
| Role | Permissions |
|------|-------------|
| **user** | Standard access - can query, save, and view own history |
| **analyst** | Advanced access - future: can create reports, dashboards |
| **admin** | Full access - future: user management, system settings |

### Security Features
- Password minimum length: 6 characters
- Unique username and email constraints
- JWT token expiration (24 hours)
- Password hashing with bcrypt (secure salt generation)
- Protected endpoints with `@login_required` decorator

---

## Query History

### Features
- **Automatic Tracking**: Every query is automatically logged
- **Execution Metrics**: Track query execution time
- **Result Counts**: Number of rows returned
- **Status Tracking**: Success or error status
- **Error Logging**: Detailed error messages for failed queries
- **Search**: Full-text search across natural language and SQL queries
- **Pagination**: Limit and offset support for large histories

### What Gets Tracked
```python
{
    "id": 1,
    "user_id": 1,
    "natural_query": "Show me all users",
    "sql_query": "SELECT * FROM users",
    "execution_time": 0.052,  # seconds
    "result_count": 15,
    "status": "success",      # or "error"
    "error_message": null,
    "created_at": "2025-10-18 10:30:45"
}
```

### Use Cases
- **Debug Issues**: Review failed queries and error messages
- **Performance Analysis**: Identify slow queries
- **Audit Trail**: Track who ran what queries when
- **Query Reuse**: Replay successful queries
- **Learning**: See how natural language maps to SQL

---

## Saved Queries & Favorites

### Features
- **Save Queries**: Save frequently-used queries with names and descriptions
- **Folders**: Organize queries into folders/categories
- **Tags**: Add tags for better organization
- **Favorites**: Quick access to most important queries
- **Sharing**: Share queries with team members (endpoints ready)
- **Versioning**: Track when queries were created/updated

### Query Organization
```
📁 My Queries
├── 📁 default
│   ├── ⭐ Daily Sales Report (favorite)
│   └── User Count Query
├── 📁 analytics
│   ├── ⭐ Top Products (favorite)
│   └── Revenue Breakdown
└── 📁 admin
    └── User Activity Report
```

### Sharing Capabilities (Future Enhancement)
- Share with specific users
- Share via link
- Set permissions (view, edit)
- Expiring share links

---

## PostgreSQL Support

### Why PostgreSQL?
- **Popular**: Widely used in startups and enterprises
- **Powerful**: Advanced features (JSON, arrays, full-text search)
- **Scalable**: Handles large datasets efficiently
- **Open Source**: Free and community-supported

### Supported Databases
| Database | Status | Use Case |
|----------|--------|----------|
| **SQLite** | ✅ Supported | Development, small apps, embedded |
| **MySQL** | ✅ Supported | Web applications, medium scale |
| **PostgreSQL** | ✅ **NEW** | Enterprise, analytics, large scale |

### Configuration
```yaml
database:
  type: "postgresql"  # Change from sqlite/mysql

  postgresql:
    host: "localhost"
    port: 5432
    database: "voice_ai_db"
    user: "postgres"
    password: "your_password"
```

---

## API Documentation

### Authentication Endpoints

#### 1. Register User
```http
POST /api/auth/register
Content-Type: application/json

{
  "username": "john_doe",
  "email": "john@example.com",
  "password": "secure123",
  "full_name": "John Doe"
}
```

**Response:**
```json
{
  "success": true,
  "message": "User registered successfully",
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "full_name": "John Doe"
  },
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

#### 2. Login
```http
POST /api/auth/login
Content-Type: application/json

{
  "username": "john_doe",
  "password": "secure123"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Login successful",
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "full_name": "John Doe",
    "role": "user",
    "created_at": "2025-10-18 10:00:00",
    "last_login": "2025-10-18 10:30:00"
  },
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

#### 3. Get Current User
```http
GET /api/auth/me
Authorization: Bearer <token>
```

**Response:**
```json
{
  "success": true,
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "full_name": "John Doe",
    "role": "user"
  }
}
```

#### 4. Logout
```http
POST /api/auth/logout
Authorization: Bearer <token>
```

---

### Query History Endpoints

#### 1. Get Query History
```http
GET /api/history?limit=50&offset=0
Authorization: Bearer <token>
```

**Response:**
```json
{
  "success": true,
  "history": [
    {
      "id": 1,
      "natural_query": "Show me all users",
      "sql_query": "SELECT * FROM users",
      "execution_time": 0.052,
      "result_count": 15,
      "status": "success",
      "created_at": "2025-10-18 10:30:45"
    }
  ],
  "count": 1
}
```

#### 2. Search Query History
```http
GET /api/history/search?q=users
Authorization: Bearer <token>
```

---

### Saved Query Endpoints

#### 1. Save a Query
```http
POST /api/saved
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "Daily Sales Report",
  "natural_query": "Show me all orders from today",
  "sql_query": "SELECT * FROM orders WHERE DATE(order_date) = CURRENT_DATE",
  "description": "Shows all orders placed today",
  "folder": "reports",
  "tags": "sales,daily,reports",
  "is_favorite": true
}
```

**Response:**
```json
{
  "success": true,
  "message": "Query saved successfully",
  "query_id": 1
}
```

#### 2. Get Saved Queries
```http
GET /api/saved
Authorization: Bearer <token>
```

#### 3. Get Saved Queries by Folder
```http
GET /api/saved?folder=reports
Authorization: Bearer <token>
```

#### 4. Get Favorite Queries
```http
GET /api/saved/favorites
Authorization: Bearer <token>
```

#### 5. Toggle Favorite Status
```http
PUT /api/saved/1/favorite
Authorization: Bearer <token>
```

#### 6. Delete Saved Query
```http
DELETE /api/saved/1
Authorization: Bearer <token>
```

---

### Query Execution Endpoint (Updated)

#### Execute Query (with optional authentication)
```http
POST /api/query
Authorization: Bearer <token>  # Optional
Content-Type: application/json

{
  "query": "Show me all users"
}
```

**Response:**
```json
{
  "success": true,
  "query": "Show me all users",
  "sql": "SELECT * FROM users",
  "results": [
    {"id": 1, "name": "John Doe", "email": "john@example.com"},
    {"id": 2, "name": "Jane Smith", "email": "jane@example.com"}
  ],
  "count": 2,
  "execution_time": 0.052
}
```

**Note:** This endpoint works both with and without authentication. If authenticated, queries are automatically saved to history.

---

## Installation & Setup

### 1. Install New Dependencies

```bash
pip install -r requirements.txt
```

New packages added:
- `flask-login==0.6.3` - User session management
- `flask-jwt-extended==4.6.0` - JWT token handling
- `bcrypt==4.1.2` - Password hashing
- `psycopg2-binary==2.9.9` - PostgreSQL driver

### 2. Database Setup

The system will automatically create the necessary tables on first run:
- `users` - User accounts
- `query_history` - Query execution history
- `saved_queries` - Saved queries and favorites
- `query_shares` - Query sharing (for future use)
- `conversation_context` - Conversational AI context (for future use)

### 3. Environment Variables (Optional)

Create a `.env` file:
```bash
JWT_SECRET_KEY=your-super-secret-key-change-this
OPENAI_API_KEY=your-openai-api-key
```

### 4. Start the Server

```bash
cd src
python web_app.py
```

Server will start at `http://localhost:5000`

---

## Usage Examples

### Example 1: Register and Login

```python
import requests

BASE_URL = "http://localhost:5000"

# Register
response = requests.post(f"{BASE_URL}/api/auth/register", json={
    "username": "alice",
    "email": "alice@example.com",
    "password": "password123",
    "full_name": "Alice Johnson"
})
data = response.json()
token = data['token']

# Save token for future requests
headers = {"Authorization": f"Bearer {token}"}
```

### Example 2: Execute and Save Query

```python
# Execute a query
response = requests.post(f"{BASE_URL}/api/query",
    headers=headers,
    json={"query": "Show me all products"}
)
result = response.json()

# Save the query
requests.post(f"{BASE_URL}/api/saved",
    headers=headers,
    json={
        "name": "All Products",
        "natural_query": "Show me all products",
        "sql_query": result['sql'],
        "folder": "inventory",
        "is_favorite": True
    }
)
```

### Example 3: Search History

```python
# Search for queries containing "users"
response = requests.get(f"{BASE_URL}/api/history/search?q=users",
    headers=headers
)
history = response.json()

# Get last 10 queries
response = requests.get(f"{BASE_URL}/api/history?limit=10",
    headers=headers
)
recent = response.json()
```

---

## Database Schema

### Users Table
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    full_name TEXT,
    role TEXT DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP,
    is_active INTEGER DEFAULT 1
);
```

### Query History Table
```sql
CREATE TABLE query_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    natural_query TEXT NOT NULL,
    sql_query TEXT NOT NULL,
    execution_time REAL,
    result_count INTEGER,
    status TEXT DEFAULT 'success',
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

### Saved Queries Table
```sql
CREATE TABLE saved_queries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    natural_query TEXT NOT NULL,
    sql_query TEXT NOT NULL,
    folder TEXT DEFAULT 'default',
    tags TEXT,
    is_favorite INTEGER DEFAULT 0,
    shared INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

---

## Next Steps

### Recommended Features to Build Next:

1. **Frontend UI** (Priority: High)
   - Login/Registration pages
   - Query history viewer
   - Saved queries dashboard
   - User profile management

2. **Advanced AI Features** (Priority: High)
   - Conversational context (remember previous queries)
   - Query suggestions based on history
   - Auto-complete for natural language queries

3. **Collaboration** (Priority: Medium)
   - Share queries with team members
   - Team workspaces
   - Comments on queries

4. **Analytics Dashboard** (Priority: Medium)
   - Query performance metrics
   - Most popular queries
   - User activity statistics

5. **Mobile App** (Priority: Low)
   - iOS/Android apps
   - Voice input on mobile
   - Push notifications

---

## Testing the Features

### Test Script

Create `test_product_features.py`:

```python
import requests

BASE_URL = "http://localhost:5000"

# 1. Register user
print("1. Registering user...")
response = requests.post(f"{BASE_URL}/api/auth/register", json={
    "username": "testuser",
    "email": "test@example.com",
    "password": "test123",
    "full_name": "Test User"
})
print(f"   Status: {response.status_code}")
token = response.json()['token']
headers = {"Authorization": f"Bearer {token}"}

# 2. Execute query
print("2. Executing query...")
response = requests.post(f"{BASE_URL}/api/query",
    headers=headers,
    json={"query": "Show me all users"}
)
print(f"   Status: {response.status_code}")
print(f"   Results: {response.json()['count']} rows")

# 3. Check history
print("3. Checking query history...")
response = requests.get(f"{BASE_URL}/api/history", headers=headers)
print(f"   Status: {response.status_code}")
print(f"   History count: {response.json()['count']}")

# 4. Save query
print("4. Saving query as favorite...")
response = requests.post(f"{BASE_URL}/api/saved",
    headers=headers,
    json={
        "name": "All Users",
        "natural_query": "Show me all users",
        "sql_query": "SELECT * FROM users",
        "is_favorite": True
    }
)
print(f"   Status: {response.status_code}")

# 5. Get favorites
print("5. Getting favorite queries...")
response = requests.get(f"{BASE_URL}/api/saved/favorites", headers=headers)
print(f"   Status: {response.status_code}")
print(f"   Favorites: {response.json()['count']}")

print("\nAll tests completed!")
```

Run with:
```bash
python test_product_features.py
```

---

## Support & Documentation

- **Main README**: `README.md`
- **Quick Start**: `QUICKSTART.md`
- **Web UI Guide**: `WEB_UI_GUIDE.md`
- **API Documentation**: This file

For issues or questions, check the project repository.

---

**Built with ❤️ for making data accessible to everyone through natural language!**
