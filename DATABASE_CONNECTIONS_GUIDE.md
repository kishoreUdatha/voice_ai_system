# Database Connection Management - User Guide

## 🎯 **Game-Changing Feature: Bring Your Own Database!**

This feature allows users to connect to **their own databases** directly from the UI! No data migration needed - users query their existing databases using natural language.

---

## 📋 **What This Feature Does**

- ✅ Users can **add multiple database connections**
- ✅ Supports **SQLite, MySQL, and PostgreSQL**
- ✅ **Secure credential storage** with encryption
- ✅ **Test connections** before saving
- ✅ **Switch between databases** seamlessly
- ✅ Set **default database** for queries
- ✅ **Per-user isolation** - each user manages their own connections
- ✅ **Zero data migration** - query existing databases

---

## 🏗️ **Architecture**

```
┌────────────────────────────────────────────────────────┐
│               User 1 (Authenticated)                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │ Production DB │  │  Analytics   │  │   Test DB    │ │
│  │   (MySQL)     │  │    (Postgres)│  │  (SQLite)    │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
└────────────────────────────────────────────────────────┘
                            ↓
┌────────────────────────────────────────────────────────┐
│          Voice AI System (Connection Manager)           │
│  - Credential Encryption                                │
│  - Connection Testing                                   │
│  - Dynamic Schema Loading                               │
│  - Query Execution                                      │
└────────────────────────────────────────────────────────┘
                            ↓
┌────────────────────────────────────────────────────────┐
│               User 2 (Authenticated)                    │
│  ┌──────────────┐  ┌──────────────┐                    │
│  │    CRM DB    │  │   Sales DB   │                    │
│  │  (PostgreSQL)│  │   (MySQL)    │                    │
│  └──────────────┘  └──────────────┘                    │
└────────────────────────────────────────────────────────┘
```

---

## 🔐 **Security Features**

### 1. **Credential Encryption**
- Passwords encrypted using **Fernet** (symmetric encryption)
- Encryption key stored securely in `./data/.encryption_key`
- Key generated automatically on first run
- Never stores plain-text passwords

### 2. **User Isolation**
- Each user can only access their own connections
- Connection IDs tied to user IDs
- Authorization checks on all endpoints

### 3. **Secure Storage**
- Credentials stored in encrypted format
- Database: `user_connections` table
- Automatic key permissions (read-only for owner)

---

## 🚀 **API Endpoints**

### 1. **Get All Connections**

```http
GET /api/connections
Authorization: Bearer <token>
```

**Response:**
```json
{
  "success": true,
  "connections": [
    {
      "id": 1,
      "connection_name": "Production MySQL",
      "db_type": "mysql",
      "host": "prod-db.example.com",
      "port": 3306,
      "database_name": "myapp_prod",
      "username": "app_user",
      "is_default": 1,
      "last_tested": "2025-10-18 14:30:00",
      "created_at": "2025-10-18 10:00:00"
    },
    {
      "id": 2,
      "connection_name": "Analytics PostgreSQL",
      "db_type": "postgresql",
      "host": "analytics.example.com",
      "port": 5432,
      "database_name": "analytics_db",
      "username": "analyst",
      "is_default": 0,
      "last_tested": "2025-10-18 14:25:00",
      "created_at": "2025-10-18 11:00:00"
    }
  ],
  "count": 2
}
```

---

### 2. **Add New Connection**

```http
POST /api/connections
Authorization: Bearer <token>
Content-Type: application/json

{
  "connection_name": "My Production DB",
  "db_type": "mysql",
  "host": "db.example.com",
  "port": 3306,
  "database_name": "myapp",
  "username": "admin",
  "password": "secretpass123",
  "is_default": true
}
```

**Response:**
```json
{
  "success": true,
  "message": "Connection added successfully",
  "connection_id": 1
}
```

**Supported `db_type` values:**
- `sqlite` - SQLite database
- `mysql` - MySQL/MariaDB database
- `postgresql` - PostgreSQL database

---

### 3. **Test Connection (Before Saving)**

```http
POST /api/connections/test
Authorization: Bearer <token>
Content-Type: application/json

{
  "db_type": "mysql",
  "host": "db.example.com",
  "port": 3306,
  "database_name": "myapp",
  "username": "admin",
  "password": "secretpass123"
}
```

**Response (Success):**
```json
{
  "success": true,
  "message": "Connection successful",
  "db_type": "mysql"
}
```

**Response (Failure):**
```json
{
  "success": false,
  "message": "Connection failed",
  "error": "Access denied for user 'admin'@'...' (using password: YES)"
}
```

---

### 4. **Test Existing Connection**

```http
POST /api/connections/1/test
Authorization: Bearer <token>
```

**Response:**
```json
{
  "success": true,
  "message": "Connection successful",
  "db_type": "mysql"
}
```

---

### 5. **Get Connection Schema**

```http
GET /api/connections/1/schema
Authorization: Bearer <token>
```

**Response:**
```json
{
  "success": true,
  "connection_name": "My Production DB",
  "schema": {
    "users": [
      {"name": "id", "type": "int"},
      {"name": "username", "type": "varchar(255)"},
      {"name": "email", "type": "varchar(255)"}
    ],
    "products": [
      {"name": "id", "type": "int"},
      {"name": "name", "type": "varchar(255)"},
      {"name": "price", "type": "decimal(10,2)"}
    ]
  }
}
```

---

### 6. **Set Default Connection**

```http
PUT /api/connections/1/default
Authorization: Bearer <token>
```

**Response:**
```json
{
  "success": true,
  "message": "Default connection updated"
}
```

---

### 7. **Delete Connection**

```http
DELETE /api/connections/1
Authorization: Bearer <token>
```

**Response:**
```json
{
  "success": true,
  "message": "Connection deleted successfully"
}
```

---

### 8. **Execute Query on Specific Connection**

```http
POST /api/query
Authorization: Bearer <token>
Content-Type: application/json

{
  "query": "Show me all products",
  "connection_id": 1
}
```

**Response:**
```json
{
  "success": true,
  "query": "Show me all products",
  "sql": "SELECT * FROM products",
  "results": [
    {"id": 1, "name": "Laptop", "price": 999.99},
    {"id": 2, "name": "Mouse", "price": 29.99}
  ],
  "count": 2,
  "execution_time": 0.045,
  "connection_id": 1
}
```

**Note:** If no `connection_id` is provided, the system uses:
1. User's default connection (if set)
2. System default connection (fallback)

---

## 📊 **Database Schema**

### `user_connections` Table

```sql
CREATE TABLE user_connections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    connection_name TEXT NOT NULL,
    db_type TEXT NOT NULL,
    host TEXT,
    port INTEGER,
    database_name TEXT,
    username TEXT,
    password_encrypted TEXT,
    is_default INTEGER DEFAULT 0,
    is_active INTEGER DEFAULT 1,
    last_tested TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE(user_id, connection_name)
);
```

---

## 🧪 **Testing the Feature**

### Step 1: Login/Register

```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"demo","password":"demo123"}'
```

Save the `token` from the response.

---

### Step 2: Add a Connection

```bash
curl -X POST http://localhost:5000/api/connections \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "connection_name": "My Local DB",
    "db_type": "sqlite",
    "database_name": "./data/database.db",
    "is_default": true
  }'
```

---

### Step 3: Test the Connection

```bash
curl -X POST http://localhost:5000/api/connections/1/test \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

### Step 4: Get Connection Schema

```bash
curl http://localhost:5000/api/connections/1/schema \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

### Step 5: Execute Query on Connection

```bash
curl -X POST http://localhost:5000/api/query \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Show me all users",
    "connection_id": 1
  }'
```

---

## 🎨 **UI Integration**

### Connection Form (HTML Example)

```html
<form id="addConnectionForm">
  <h3>Add Database Connection</h3>

  <label>Connection Name:</label>
  <input type="text" name="connection_name" required>

  <label>Database Type:</label>
  <select name="db_type" required>
    <option value="sqlite">SQLite</option>
    <option value="mysql">MySQL</option>
    <option value="postgresql">PostgreSQL</option>
  </select>

  <div id="remoteFields">
    <label>Host:</label>
    <input type="text" name="host" placeholder="localhost">

    <label>Port:</label>
    <input type="number" name="port" placeholder="3306">

    <label>Username:</label>
    <input type="text" name="username">

    <label>Password:</label>
    <input type="password" name="password">
  </div>

  <label>Database Name:</label>
  <input type="text" name="database_name" required>

  <label>
    <input type="checkbox" name="is_default"> Set as Default
  </label>

  <button type="button" onclick="testConnection()">Test Connection</button>
  <button type="submit">Save Connection</button>
</form>

<script>
async function testConnection() {
  const formData = new FormData(document.getElementById('addConnectionForm'));
  const data = Object.fromEntries(formData);

  const response = await fetch('/api/connections/test', {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${localStorage.getItem('token')}`,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(data)
  });

  const result = await response.json();
  alert(result.success ? 'Connection successful!' : 'Connection failed: ' + result.error);
}
</script>
```

---

## 🔥 **Use Cases**

### 1. **Multi-Tenant SaaS**
- Each customer connects to their own database
- No data migration required
- Complete data isolation

### 2. **Enterprise Data Analysis**
- Analysts connect to multiple data sources
- Production, staging, and development databases
- Switch between databases for different analyses

### 3. **Cross-Database Queries**
- Connect to MySQL for transactions
- Connect to PostgreSQL for analytics
- Connect to SQLite for local testing

### 4. **Consulting/Freelancing**
- Work with multiple client databases
- Keep client data separate
- Quick onboarding for new clients

---

## ⚠️ **Important Notes**

### Security Best Practices

1. **Use Read-Only Credentials**
   - Create database users with SELECT-only permissions
   - Prevent accidental data modifications

2. **Network Security**
   - Use SSL/TLS for database connections (when available)
   - Whitelist IP addresses in database firewall
   - Use VPN for remote connections

3. **Credential Management**
   - Never share connection credentials
   - Rotate passwords regularly
   - Use strong passwords

4. **Connection Limits**
   - Monitor active connections
   - Set reasonable connection timeouts
   - Close connections after use

---

## 🚀 **Benefits**

### For Users:
✅ No data migration needed
✅ Query multiple databases
✅ Secure credential storage
✅ Easy database switching
✅ Test before saving

### For Product:
✅ **True SaaS capability**
✅ **Multi-tenant ready**
✅ **Enterprise-grade feature**
✅ **Competitive advantage**
✅ **Scalable architecture**

---

## 📈 **Next Enhancements**

1. **Connection Pooling** - Reuse connections for better performance
2. **SSL/TLS Support** - Secure database connections
3. **Connection Monitoring** - Track active connections and usage
4. **Backup Connections** - Failover to backup if primary fails
5. **Query Routing** - Route specific queries to specific databases
6. **Read Replicas** - Support for read replica connections

---

## 💡 **Example Workflow**

```
1. User registers → Gets account
2. User adds MySQL connection → Production database
3. User adds PostgreSQL connection → Analytics database
4. User sets MySQL as default
5. User queries: "Show sales" → Runs on MySQL (default)
6. User switches to PostgreSQL → connection_id: 2
7. User queries: "Show analytics" → Runs on PostgreSQL
8. All queries tracked in history with connection info
```

---

## 🎉 **Summary**

This feature transforms your product from a simple query tool into a **true SaaS platform** where users can:

- Connect to their **existing databases**
- Work with **multiple data sources**
- Keep data **secure and isolated**
- Switch databases **seamlessly**
- No **data migration** required

**This is a game-changer for enterprise customers!** 🚀

---

**For full API documentation, see:** `PRODUCT_FEATURES_GUIDE.md`

**For implementation details, see:** `src/modules/connection_manager.py`
