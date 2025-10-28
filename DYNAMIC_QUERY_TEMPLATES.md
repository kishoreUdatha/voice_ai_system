# 🎯 Dynamic Query Templates - Database-Specific Templates

## Overview

The Voice AI Database System now features **Dynamic Query Templates** that automatically adapt to your database schema! No more hardcoded templates that don't match your actual tables and columns.

---

## ✨ What's New?

### **Before (Static Templates)**
- ❌ Hardcoded table names (e.g., "Show username, email from users")
- ❌ Failed if your database had different tables
- ❌ Same templates for all databases
- ❌ Required manual editing to match your schema

### **After (Dynamic Templates)**
- ✅ Automatically generated from YOUR database schema
- ✅ Uses YOUR actual table and column names
- ✅ Different templates for each connected database
- ✅ Instantly adapts when you switch databases
- ✅ Intelligent detection of data types, foreign keys, and relationships

---

## 🚀 Key Features

### 1. **Database-Aware Generation**
Templates are generated based on your actual schema:
- Automatically detects all tables (excluding system tables)
- Identifies column types (numeric, date, text, etc.)
- Discovers foreign key relationships
- Recognizes common patterns (created_at, updated_at, etc.)

### 2. **Multiple Template Categories**

**Basic Queries:**
- View all records from each table
- Select specific columns
- Count records

**Aggregations:**
- SUM on numeric columns
- AVG (average) calculations
- COUNT with GROUP BY

**Filters:**
- Date-based filtering (last 7 days, etc.)
- WHERE clauses on appropriate columns

**Joins:**
- Automatic foreign key detection
- INNER JOIN templates for related tables

### 3. **Database Type Support**
Works with all supported databases:
- ✅ SQLite
- ✅ MySQL
- ✅ PostgreSQL
- ✅ MariaDB (via MySQL driver)

Generates database-specific SQL syntax:
- SQLite: `DATE('now', '-7 days')`
- MySQL: `DATE_SUB(NOW(), INTERVAL 7 DAY)`
- PostgreSQL: `CURRENT_DATE - INTERVAL '7 days'`

### 4. **Real-Time Updates**
- Change database → Templates instantly regenerate
- Add new connection → Get templates for that schema
- Switch between databases → Different templates for each
- **Category tabs update automatically** based on template types in current database

---

## 📋 How It Works

### **User Workflow**

1. **Select Database**
   - Click database dropdown in dashboard header
   - Choose a connection (or use Default Database)

2. **Templates Auto-Update**
   - System fetches schema for selected database
   - Generates templates based on actual tables/columns
   - Displays in Query Templates section

3. **Use Template**
   - Click any template card
   - Query automatically fills input field
   - Execute to see results

4. **Category Tabs Adapt**
   - Category tabs (Basic, Analytics, Joins, etc.) update automatically
   - Only show categories that exist in current database templates
   - Click category to filter templates by type

### **Behind the Scenes**

```
User selects database → API fetches schema → Analyzes structure → Generates templates → Renders UI
```

---

## 🔧 Implementation Details

### **Backend Components**

#### 1. **New API Endpoints** (`src/web_app.py`)

**Get Dynamic Templates (with connection ID):**
```python
GET /api/connections/<connection_id>/templates
```
Returns templates for a specific database connection.

**Get Dynamic Templates (default or specified):**
```python
GET /api/templates/dynamic?connection_id=<id>
```
Returns templates for specified connection or default database.

#### 2. **Template Generation Function** (`src/modules/query_templates.py`)

```python
QueryTemplates.generate_dynamic_templates(schema_info, db_type)
```

**Intelligence Features:**
- Detects numeric columns (int, float, decimal, etc.)
- Identifies date/time columns by name and type
- Finds foreign key relationships (_id suffix)
- Skips system tables automatically
- Generates 15-20 relevant templates per database

**Template Structure:**
```python
{
    'id': 'view_all_products',
    'name': 'View All Products',
    'description': 'Retrieve all records from products',
    'natural_query': 'Show all products',
    'sql_template': 'SELECT * FROM products LIMIT 100;',
    'category': 'basic',
    'tags': ['select', 'view', 'products'],
    'difficulty': 'beginner'
}
```

### **Frontend Components**

#### 1. **Updated Functions** (`src/static/js/dashboard.js`)

**`loadQueryTemplates()`**
- Detects currently selected database
- Calls appropriate API endpoint
- Shows loading state during generation
- Updates UI with generated templates
- Displays connection name in header

**`handleConnectionChange()`**
- Triggered when database selection changes
- Reloads schema for new database
- Calls `loadQueryTemplates()` to regenerate
- Shows notification to user

**`updateCategoryTabs()`**
- Extracts unique categories from loaded templates
- Dynamically rebuilds category tab buttons
- Adds icons and display names for each category
- Sets up event listeners for filtering
- Only shows categories present in current database
- Example categories: Basic (📝), Analytics (📊), Filters (🔍), Joins (🔗)

---

## 📊 Example Templates Generated

### For a typical e-commerce database:

**Tables:** `products`, `orders`, `customers`

**Generated Templates:**

1. **Basic Queries**
   - "View All Products" → `SELECT * FROM products LIMIT 100;`
   - "View All Orders" → `SELECT * FROM orders LIMIT 100;`
   - "Select Columns from Products" → `SELECT name, price, stock FROM products LIMIT 100;`

2. **Count Queries**
   - "Count Products" → `SELECT COUNT(*) as total FROM products;`
   - "Count Orders" → `SELECT COUNT(*) as total FROM orders;`

3. **Aggregations** (if numeric columns found)
   - "Total Price in Products" → `SELECT SUM(price) as total_price FROM products;`
   - "Average Price in Products" → `SELECT AVG(price) as avg_price FROM products;`

4. **Group By** (if categorical columns found)
   - "Count Products by Category" → `SELECT category, COUNT(*) as count FROM products GROUP BY category ORDER BY count DESC;`

5. **Date Filters** (if date columns found)
   - "Recent Orders (Last 7 Days)" → `SELECT * FROM orders WHERE created_at >= DATE('now', '-7 days') ORDER BY created_at DESC LIMIT 100;`

6. **Joins** (if foreign keys detected)
   - "Orders with Customers" → `SELECT * FROM orders INNER JOIN customers ON orders.customer_id = customers.id LIMIT 100;`

---

## 🎯 Smart Detection Logic

### **Numeric Columns**
Detects: `int`, `integer`, `float`, `double`, `decimal`, `numeric`, `real`, `number`
Generates: SUM, AVG templates

### **Date Columns**
Detects by name: `*date*`, `*time*`, `created*`, `updated*`
Detects by type: `date`, `datetime`, `timestamp`
Generates: Recent records, date filtering

### **Foreign Keys**
Detects: Columns ending in `_id` (except `id` itself)
Infers: Related table by removing `_id` and adding `s`
Example: `customer_id` → assumes `customers` table exists
Generates: JOIN templates

### **System Tables (Excluded)**
Automatically skips:
- `sqlite_sequence`
- `query_history`
- `saved_queries`
- `user_connections`
- `query_templates`
- `users`
- `dashboards`
- `scheduled_queries`
- `subscriptions`

---

## 🔒 Security & Performance

### **Security**
- ✅ Requires authentication for user connections
- ✅ Users only see their own connections
- ✅ Password encryption for stored credentials
- ✅ SQL injection prevention through parameter validation

### **Performance**
- ✅ Caching: Schema fetched once per database selection
- ✅ Efficient: Generates 15-20 templates in <100ms
- ✅ Lightweight: No database writes, only reads
- ✅ Scalable: Works with databases of any size

---

## 🎓 Usage Tips

### **Best Practices**

1. **Start with Default Database**
   - Use "Default Database" to get familiar
   - See templates based on default schema

2. **Add Your Database**
   - Navigate to "Databases" section
   - Add your connection (MySQL, PostgreSQL, etc.)
   - Switch to it using dropdown

3. **Explore Templates**
   - Browse categories: Basic, Analytics, Filters, Joins
   - Click a template to use it
   - Modify the query as needed

4. **Multiple Databases**
   - Add multiple connections
   - Switch between them easily
   - Different templates for each

### **Troubleshooting**

**Templates not showing?**
- Check database connection is valid
- Ensure tables exist in database
- Verify not all tables are system tables

**Wrong templates?**
- Refresh by switching database away and back
- Check schema matches expectations
- Add/remove connections as needed

**Template uses wrong column?**
- Edit the query manually
- System picks first suitable column
- Save as custom template if needed

---

## 📈 Future Enhancements

Potential additions (not yet implemented):
- User preference: Show static vs dynamic templates
- Template favorites/pinning
- Custom template creation from dynamic templates
- More advanced JOIN detection (composite keys)
- Window functions (ROW_NUMBER, RANK)
- Common Table Expressions (CTEs)
- UNION/INTERSECT templates

---

## 🔗 Related Features

- **Connection Management** (`/databases`) - Add/edit database connections
- **Query History** - Save and reuse your queries
- **Pattern Matching** (`ADVANCED_QUERY_SUPPORT.md`) - Natural language to SQL conversion
- **Schema Explorer** - View your database structure

---

## 📝 API Reference

### **Get Dynamic Templates**

**Endpoint:** `GET /api/templates/dynamic`

**Parameters:**
- `connection_id` (optional): Database connection ID
- If omitted: Uses default database

**Response:**
```json
{
  "success": true,
  "templates": [
    {
      "id": "view_all_products",
      "name": "View All Products",
      "description": "Retrieve all records from products",
      "natural_query": "Show all products",
      "sql_template": "SELECT * FROM products LIMIT 100;",
      "category": "basic",
      "tags": ["select", "view", "products"],
      "difficulty": "beginner"
    }
  ],
  "count": 18,
  "connection_name": "My Database",
  "db_type": "mysql"
}
```

**Example Usage:**
```javascript
// Get templates for connection ID 5
fetch('/api/templates/dynamic?connection_id=5', {
  headers: { 'Authorization': 'Bearer <token>' }
})

// Get templates for default database
fetch('/api/templates/dynamic')
```

---

## ✅ Testing

### **Manual Testing Steps**

1. **Test Default Database**
   ```
   1. Open dashboard
   2. Check "Default Database" is selected
   3. Verify templates load automatically
   4. Confirm templates match default database schema
   ```

2. **Test Database Switching**
   ```
   1. Add a new database connection (Databases section)
   2. Return to dashboard
   3. Select new connection from dropdown
   4. Verify templates regenerate
   5. Confirm templates match new database schema
   6. Switch back to Default
   7. Verify templates revert
   ```

3. **Test Template Usage**
   ```
   1. Click a template card
   2. Verify query appears in input
   3. Execute query
   4. Confirm results match expected data
   ```

4. **Test Multiple Connections**
   ```
   1. Add 2-3 different databases
   2. Switch between them
   3. Verify each shows different templates
   4. Check template counts differ appropriately
   ```

---

## 🎉 Benefits

### **For Users**
- ✅ No need to memorize table/column names
- ✅ Instant query examples for any database
- ✅ Learn SQL patterns from generated examples
- ✅ Faster query building
- ✅ Reduce typos and syntax errors

### **For Developers**
- ✅ Automatic documentation of database structure
- ✅ Quick exploration of new databases
- ✅ Example queries for testing
- ✅ Template-driven development

### **For Teams**
- ✅ Onboard new members faster
- ✅ Standardize query patterns
- ✅ Share database knowledge implicitly
- ✅ Consistent query style

---

## 📚 Summary

**What Changed:**
1. ✅ Added `generate_dynamic_templates()` to `query_templates.py`
2. ✅ Added `/api/templates/dynamic` endpoint to `web_app.py`
3. ✅ Updated `loadQueryTemplates()` in `dashboard.js`
4. ✅ Enhanced `handleConnectionChange()` to reload templates
5. ✅ Added `updateCategoryTabs()` to dynamically update category tabs

**Impact:**
- Templates now match YOUR database schema
- Instant updates when switching databases
- Intelligent detection of data types and relationships
- 15-20 relevant templates per database
- Works with SQLite, MySQL, PostgreSQL

**Try It:**
1. Open dashboard
2. Look at Query Templates section
3. Select different databases from dropdown
4. Watch templates update automatically!

---

**Generated:** 2025-10-22
**Version:** 2.0 - Dynamic Template System
**Feature:** Database-Specific Query Templates

---

*Enjoy your personalized query templates!* 🎯
