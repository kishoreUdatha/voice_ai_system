# SQL Generation Examples - Multi-Table Queries

## How It Works

1. **Enter natural language query**
2. **System generates SQL** (formatted and structured)
3. **Review the generated SQL**
4. **Execute to see results**

---

## Example 1: Two Tables - Orders with Items

### Natural Language Input:
```
show me all orders with items
```

### Generated SQL:
```sql
SELECT
    orders.*,
    order_items.*
FROM orders
INNER JOIN order_items
    ON orders.id = order_items.order_id
ORDER BY orders.created_at DESC;
```

### What This Query Does:
- Joins `orders` table with `order_items` table
- Matches records where `orders.id` equals `order_items.order_id`
- Returns all columns from both tables
- Orders by creation date (newest first)

---

## Example 2: Two Tables with Date Filter

### Natural Language Input:
```
show me all orders with items from last week
```

### Generated SQL:
```sql
SELECT
    orders.*,
    order_items.*
FROM orders
INNER JOIN order_items
    ON orders.id = order_items.order_id
WHERE orders.created_at >= datetime('now', '-7 days')
ORDER BY orders.created_at DESC;
```

### What This Query Does:
- Same JOIN as Example 1
- **Filters** orders created in the last 7 days
- Uses SQLite `datetime()` function for date calculation

---

## Example 3: Two Tables - Last 30 Days

### Natural Language Input:
```
get customers with orders from last 30 days
```

### Generated SQL:
```sql
SELECT
    customers.id AS customer_id,
    customers.name AS customer_name,
    customers.email,
    orders.id AS order_id,
    orders.total_amount,
    orders.status,
    orders.created_at AS order_date
FROM customers
INNER JOIN orders
    ON customers.id = orders.customer_id
WHERE orders.created_at >= datetime('now', '-30 days')
ORDER BY orders.created_at DESC;
```

### What This Query Does:
- Joins `customers` with their `orders`
- Shows specific columns with clear aliases
- Filters to last 30 days only

---

## Example 4: Three Tables - Complete Order Details

### Natural Language Input:
```
show me all orders with items and product details
```

### Generated SQL:
```sql
SELECT
    orders.id AS order_id,
    orders.order_number,
    orders.status,
    orders.total_amount,
    orders.created_at AS order_date,

    order_items.id AS item_id,
    order_items.quantity,
    order_items.unit_price,
    order_items.subtotal,

    products.id AS product_id,
    products.name AS product_name,
    products.sku,
    products.category,
    products.price AS current_price

FROM orders
INNER JOIN order_items
    ON orders.id = order_items.order_id
INNER JOIN products
    ON order_items.product_id = products.id

ORDER BY orders.created_at DESC;
```

### What This Query Does:
- **Triple JOIN**: orders → order_items → products
- Shows complete order information with product details
- Clear column aliases to avoid confusion
- Returns comprehensive order view

---

## Example 5: Three Tables with Date Filter

### Natural Language Input:
```
get orders with items and product details from last week
```

### Generated SQL:
```sql
SELECT
    orders.id AS order_id,
    orders.order_number,
    orders.status,
    orders.total_amount,
    orders.created_at AS order_date,

    order_items.quantity,
    order_items.unit_price,
    order_items.subtotal,

    products.name AS product_name,
    products.sku,
    products.category

FROM orders
INNER JOIN order_items
    ON orders.id = order_items.order_id
INNER JOIN products
    ON order_items.product_id = products.id

WHERE orders.created_at >= datetime('now', '-7 days')

ORDER BY orders.created_at DESC;
```

### What This Query Does:
- Triple JOIN with date filter
- Only shows orders from last 7 days
- Complete product and order item information

---

## Example 6: Customers → Orders → Order Items

### Natural Language Input:
```
show me all customers with their orders and items from last month
```

### Generated SQL:
```sql
SELECT
    customers.id AS customer_id,
    customers.name AS customer_name,
    customers.email,
    customers.phone,

    orders.id AS order_id,
    orders.order_number,
    orders.status,
    orders.total_amount,
    orders.created_at AS order_date,

    order_items.quantity,
    order_items.unit_price,
    order_items.product_name

FROM customers
INNER JOIN orders
    ON customers.id = orders.customer_id
INNER JOIN order_items
    ON orders.id = order_items.order_id

WHERE orders.created_at >= datetime('now', '-30 days')

ORDER BY
    customers.name ASC,
    orders.created_at DESC;
```

### What This Query Does:
- Shows complete customer order history
- Includes all order items
- Filtered to last 30 days
- Ordered by customer name, then order date

---

## Example 7: Users → Queries → Results (Your Database)

### Natural Language Input:
```
show me all users with their query history from last week
```

### Generated SQL:
```sql
SELECT
    users.id AS user_id,
    users.username,
    users.email,
    users.subscription_plan,

    query_history.id AS query_id,
    query_history.natural_query,
    query_history.sql_query,
    query_history.status,
    query_history.execution_time,
    query_history.result_count,
    query_history.created_at AS query_date

FROM users
INNER JOIN query_history
    ON users.id = query_history.user_id

WHERE query_history.created_at >= datetime('now', '-7 days')

ORDER BY
    users.username ASC,
    query_history.created_at DESC;
```

### What This Query Does:
- Shows user activity with query details
- Includes execution metrics
- Filtered to last 7 days
- Useful for analytics

---

## Example 8: Today's Activity

### Natural Language Input:
```
get all users with their queries from today
```

### Generated SQL:
```sql
SELECT
    users.username,
    users.email,
    users.subscription_plan,

    query_history.natural_query,
    query_history.sql_query,
    query_history.status,
    query_history.execution_time,
    query_history.created_at AS query_time

FROM users
INNER JOIN query_history
    ON users.id = query_history.user_id

WHERE DATE(query_history.created_at) = DATE('now')

ORDER BY query_history.created_at DESC;
```

### What This Query Does:
- Shows today's queries only
- Uses `DATE()` function for exact day match
- Ordered by time (newest first)

---

## Example 9: This Month's Data

### Natural Language Input:
```
show me all orders with items from this month
```

### Generated SQL:
```sql
SELECT
    orders.*,
    order_items.*

FROM orders
INNER JOIN order_items
    ON orders.id = order_items.order_id

WHERE
    strftime('%Y-%m', orders.created_at) = strftime('%Y-%m', 'now')

ORDER BY orders.created_at DESC;
```

### What This Query Does:
- Filters to current month only
- Uses SQLite `strftime()` for month comparison
- Returns all order and item data

---

## How to Test in Your Application

### Step 1: Login
```
URL: http://localhost:5000/auth
Email: demo@example.com
Password: demo123
```

### Step 2: Go to Query Interface
```
URL: http://localhost:5000/dashboard
or
URL: http://localhost:5000/
```

### Step 3: Enter Natural Language Query
In the query input box, type:
```
show me all users with their query history from last week
```

### Step 4: Generate SQL
Click the **"Generate SQL"** or **"Convert"** button to see:
```sql
SELECT
    users.id AS user_id,
    users.username,
    users.email,
    query_history.natural_query,
    query_history.sql_query,
    query_history.status,
    query_history.created_at
FROM users
INNER JOIN query_history
    ON users.id = query_history.user_id
WHERE query_history.created_at >= datetime('now', '-7 days')
ORDER BY query_history.created_at DESC;
```

### Step 5: Review Generated SQL
- Check the JOIN conditions
- Verify the WHERE clause
- Confirm column selections
- Review ORDER BY clause

### Step 6: Execute
Click **"Execute"** to run the query and see results.

---

## Verification Checklist

When reviewing generated SQL, check:

✅ **JOIN Syntax**
- Are tables joined correctly?
- Are foreign keys properly matched?
- Using INNER JOIN (or LEFT/RIGHT as needed)?

✅ **Column Selection**
- Are necessary columns included?
- Are aliases clear and meaningful?
- Avoiding `SELECT *` where specific columns are better?

✅ **WHERE Clause**
- Date filters correctly applied?
- Using proper SQLite date functions?
- Logic makes sense for the query?

✅ **ORDER BY**
- Results sorted logically?
- Using DESC for newest-first when appropriate?

✅ **Performance**
- Indexes available on JOIN columns?
- Date filters help reduce result set?

---

## Common Table Relationships

### Your Voice AI System Has:

**users** ← **query_history**
```sql
users.id = query_history.user_id
```

**users** ← **saved_queries**
```sql
users.id = saved_queries.user_id
```

**users** ← **user_connections**
```sql
users.id = user_connections.user_id
```

**saved_queries** ← **query_shares**
```sql
saved_queries.id = query_shares.query_id
```

**users** ← **conversation_context**
```sql
users.id = conversation_context.user_id
```

---

## Quick Test Queries for Your Database

Copy and paste these to test:

1. **User Activity:**
```
show me all users with their query history
```

2. **Recent Queries:**
```
get users with queries from last week
```

3. **Saved Queries:**
```
display users with their saved queries from last 30 days
```

4. **Today's Activity:**
```
show me users with queries from today
```

5. **This Month:**
```
get all users with their queries from this month
```

---

## Expected Output Format

When you click "Generate SQL", you should see:

```
╔══════════════════════════════════════════════════════════╗
║              GENERATED SQL QUERY                         ║
╚══════════════════════════════════════════════════════════╝

Natural Language:
  "show me all orders with items from last week"

Generated SQL:
  SELECT
      orders.*,
      order_items.*
  FROM orders
  INNER JOIN order_items
      ON orders.id = order_items.order_id
  WHERE orders.created_at >= datetime('now', '-7 days')
  ORDER BY orders.created_at DESC;

Tables Involved: orders, order_items
JOIN Type: INNER JOIN
Filter: Last 7 days
```

Then click **Execute** to run it!

---

**Status:** Ready to test!
**Server:** http://localhost:5000
**Account:** demo@example.com / demo123 (PRO - Unlimited queries)

Try any of the examples above and verify the SQL generation!
