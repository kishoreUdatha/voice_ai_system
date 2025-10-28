# Enhanced Natural Language Patterns for JOIN + Date Filtering

## Overview

The Voice AI Database System now supports **complex natural language queries** that combine JOIN operations with date filtering! This enhancement allows users to ask sophisticated questions in plain English.

---

## What's New?

### Before (Limited Pattern Matching)
- **Query:** "Show me all orders with their items from last week"
- **Generated:** `SELECT * FROM orders;` ❌
- **Problem:** Date portion was ignored, only matched the JOIN part

### After (Enhanced Pattern Matching)
- **Query:** "Show me all orders with their items from last week"
- **Generated:** `SELECT * FROM orders INNER JOIN order_items ON orders.id = order_items.orders_id WHERE orders.created_at >= datetime('now', '-7 days');` ✅
- **Success:** Properly handles both JOIN and date filtering

---

## Supported Natural Language Patterns

### 1. JOIN with "Last Week" Filter

**Natural Language Examples:**
```
Show me all orders with their items from last week
Get all customers with their orders from the last week
Display orders and their items from last week
Find all products with their reviews from last week
```

**Generated SQL Pattern:**
```sql
SELECT * FROM {table1}
INNER JOIN {table2} ON {table1}.id = {table2}.{table1}_id
WHERE {table1}.created_at >= datetime('now', '-7 days');
```

**Example Output:**
```sql
SELECT * FROM orders
INNER JOIN order_items ON orders.id = order_items.orders_id
WHERE orders.created_at >= datetime('now', '-7 days');
```

---

### 2. JOIN with "Last N Days" Filter

**Natural Language Examples:**
```
Show me all orders with their items from last 30 days
Get customers with their orders from the last 14 days
Display products with their reviews from last 90 days
Find all invoices with their line items from last 7 days
```

**Generated SQL Pattern:**
```sql
SELECT * FROM {table1}
INNER JOIN {table2} ON {table1}.id = {table2}.{table1}_id
WHERE {table1}.created_at >= datetime('now', '-{days} days');
```

**Example Output:**
```sql
SELECT * FROM orders
INNER JOIN order_items ON orders.id = order_items.orders_id
WHERE orders.created_at >= datetime('now', '-30 days');
```

---

### 3. JOIN with "This Week/Month/Year" Filter

**Natural Language Examples:**
```
Show me all orders with their items from this week
Get customers with their orders from this month
Display products with their reviews from this year
Find all transactions with their details this month
```

**Generated SQL Pattern:**
```sql
SELECT * FROM {table1}
INNER JOIN {table2} ON {table1}.id = {table2}.{table1}_id
WHERE {table1}.created_at >= datetime('now', 'start of {period}');
```

**Example Output:**
```sql
-- For "this month"
SELECT * FROM orders
INNER JOIN order_items ON orders.id = order_items.orders_id
WHERE orders.created_at >= datetime('now', 'start of month');

-- For "this year"
SELECT * FROM customers
INNER JOIN orders ON customers.id = orders.customers_id
WHERE customers.created_at >= datetime('now', 'start of year');
```

---

### 4. JOIN with "Today" Filter

**Natural Language Examples:**
```
Show me all orders with their items from today
Get today's orders with their items
Display customers with their orders created today
Find all products with their reviews from today
```

**Generated SQL Pattern:**
```sql
SELECT * FROM {table1}
INNER JOIN {table2} ON {table1}.id = {table2}.{table1}_id
WHERE DATE({table1}.created_at) = DATE('now');
```

**Example Output:**
```sql
SELECT * FROM orders
INNER JOIN order_items ON orders.id = order_items.orders_id
WHERE DATE(orders.created_at) = DATE('now');
```

---

## How It Works

### Pattern Matching Order

The system uses **top-to-bottom pattern matching**, meaning more specific patterns are checked first:

1. **JOIN + Date Filters (NEW)** ← Most specific
   - "show orders with items from last week"

2. **Simple JOINs**
   - "show orders with items"

3. **Date Filters Only**
   - "show orders from last week"

4. **Basic Queries**
   - "show all orders"

### Why Order Matters

Consider the query: **"Show me all orders with their items from last week"**

**Without proper ordering:**
- Matches simple JOIN pattern: "show orders with items" → Generates `SELECT * FROM orders INNER JOIN order_items...`
- **Problem:** "from last week" is ignored!

**With proper ordering (FIXED):**
- Matches JOIN + date pattern first: "show orders with items from last week" → Generates `SELECT * FROM orders INNER JOIN order_items... WHERE created_at >= ...`
- **Success:** Both JOIN and date filter included!

---

## Implementation Details

### Code Location
**File:** `src/modules/free_text_to_sql.py`

**Lines:** 309-347

### Pattern Structure

```python
{
    'patterns': [
        r'(?:show|get|display|find)\s+(?:me\s+)?(?:all\s+)?(\w+)\s+with\s+(?:their\s+)?(\w+)\s+from\s+(?:the\s+)?last\s+week',
        r'(?:show|get|display)\s+(?:me\s+)?(?:all\s+)?(\w+)\s+(?:and|with)\s+(?:their\s+)?(\w+)\s+from\s+(?:the\s+)?last\s+week',
    ],
    'template': 'SELECT * FROM {table1} INNER JOIN {table2} ON {table1}.id = {table2}.{table1}_id WHERE {table1}.created_at >= datetime(\'now\', \'-7 days\');',
    'extract': ['table1', 'table2']
}
```

### Key Components

1. **Regex Patterns**: Flexible matching with optional words ("me", "all", "their", "the")
2. **Template**: SQL structure with placeholders
3. **Extract**: List of variables to capture from the natural language query

---

## Usage Examples

### E-commerce Database

**Schema:**
- `orders` table: `id`, `customer_id`, `created_at`, `total`
- `order_items` table: `id`, `order_id`, `product_id`, `quantity`, `price`
- `customers` table: `id`, `name`, `email`, `created_at`

**Natural Language Queries:**

1. **Recent Orders with Items**
   ```
   Query: "Show me all orders with their items from last 7 days"
   SQL: SELECT * FROM orders
        INNER JOIN order_items ON orders.id = order_items.orders_id
        WHERE orders.created_at >= datetime('now', '-7 days');
   ```

2. **This Month's Customers with Orders**
   ```
   Query: "Get customers with their orders from this month"
   SQL: SELECT * FROM customers
        INNER JOIN orders ON customers.id = orders.customers_id
        WHERE customers.created_at >= datetime('now', 'start of month');
   ```

3. **Today's Orders**
   ```
   Query: "Show me today's orders with their items"
   SQL: SELECT * FROM orders
        INNER JOIN order_items ON orders.id = order_items.orders_id
        WHERE DATE(orders.created_at) = DATE('now');
   ```

### Blog/CMS Database

**Schema:**
- `posts` table: `id`, `author_id`, `title`, `created_at`
- `comments` table: `id`, `post_id`, `user_id`, `content`, `created_at`

**Natural Language Queries:**

1. **Recent Posts with Comments**
   ```
   Query: "Show all posts with their comments from last week"
   SQL: SELECT * FROM posts
        INNER JOIN comments ON posts.id = comments.posts_id
        WHERE posts.created_at >= datetime('now', '-7 days');
   ```

2. **This Year's Posts with Comments**
   ```
   Query: "Get posts with comments from this year"
   SQL: SELECT * FROM posts
        INNER JOIN comments ON posts.id = comments.posts_id
        WHERE posts.created_at >= datetime('now', 'start of year');
   ```

---

## Testing the Enhancement

### Step-by-Step Test

1. **Open Voice AI Dashboard**
   - Navigate to the FREE AI Query section

2. **Test Simple JOIN (Should still work)**
   ```
   Input: "Show me all orders with their items"
   Expected: SELECT * FROM orders INNER JOIN order_items ON orders.id = order_items.orders_id;
   ```

3. **Test JOIN + "Last Week"**
   ```
   Input: "Show me all orders with their items from last week"
   Expected: SELECT * FROM orders INNER JOIN order_items ON orders.id = order_items.orders_id WHERE orders.created_at >= datetime('now', '-7 days');
   ```

4. **Test JOIN + "Last N Days"**
   ```
   Input: "Show me all customers with their orders from last 30 days"
   Expected: SELECT * FROM customers INNER JOIN orders ON customers.id = orders.customers_id WHERE customers.created_at >= datetime('now', '-30 days');
   ```

5. **Test JOIN + "This Month"**
   ```
   Input: "Get products with their reviews from this month"
   Expected: SELECT * FROM products INNER JOIN reviews ON products.id = reviews.products_id WHERE products.created_at >= datetime('now', 'start of month');
   ```

6. **Test JOIN + "Today"**
   ```
   Input: "Show me today's orders with their items"
   Expected: SELECT * FROM orders INNER JOIN order_items ON orders.id = order_items.orders_id WHERE DATE(orders.created_at) = DATE('now');
   ```

---

## Voice AI Integration

### Speaking Naturally

The enhanced patterns work perfectly with **voice input**! Users can speak naturally:

**Voice Input Examples:**
- "Hey database, show me all orders with their items from last week"
- "Get customers with their orders from last thirty days"
- "Display products with reviews from this month"
- "Find today's transactions with their details"

### Why It's Voice-Friendly

1. **Optional Words Supported**: "me", "all", "their", "the" can be included or omitted
2. **Natural Phrasing**: Matches how people actually speak
3. **Flexible Word Choice**: "show", "get", "display", "find" all work
4. **Common Time Phrases**: "last week", "last 30 days", "this month", "today"

---

## Database Type Support

### SQLite (Current Implementation)

The current templates use SQLite date functions:
```sql
datetime('now', '-7 days')
DATE('now')
datetime('now', 'start of month')
```

### Future: MySQL/PostgreSQL Support

To support other databases, date functions will need to be adapted:

**MySQL:**
```sql
DATE_SUB(NOW(), INTERVAL 7 DAY)
CURDATE()
DATE_FORMAT(NOW(), '%Y-%m-01')
```

**PostgreSQL:**
```sql
CURRENT_DATE - INTERVAL '7 days'
CURRENT_DATE
date_trunc('month', CURRENT_DATE)
```

---

## Advanced Features (Future Enhancements)

### 1. Multiple JOIN Support
```
Query: "Show orders with items and customers from last week"
SQL: SELECT * FROM orders
     JOIN order_items ON orders.id = order_items.orders_id
     JOIN customers ON orders.customer_id = customers.id
     WHERE orders.created_at >= datetime('now', '-7 days');
```

### 2. Date Range Filtering
```
Query: "Show orders with items between January 1st and January 31st"
SQL: SELECT * FROM orders
     JOIN order_items ON orders.id = order_items.orders_id
     WHERE orders.created_at BETWEEN '2025-01-01' AND '2025-01-31';
```

### 3. Aggregations with JOIN + Date
```
Query: "How many orders with items were created last week?"
SQL: SELECT COUNT(*) FROM orders
     JOIN order_items ON orders.id = order_items.orders_id
     WHERE orders.created_at >= datetime('now', '-7 days');
```

---

## Benefits

### For End Users
- **More Natural Queries**: Speak or type exactly what you want
- **Complex Operations Simplified**: No need to know JOIN or date syntax
- **Voice-Friendly**: Works perfectly with speech input
- **Time-Efficient**: Get sophisticated results quickly

### For Developers
- **Reduced Training**: Users don't need SQL knowledge
- **Flexible Queries**: System adapts to various phrasings
- **Pattern-Based**: Easy to add new patterns for custom needs
- **Maintainable**: Clear structure for debugging and enhancement

### For Data Analysts
- **Quick Insights**: Filter recent data across related tables
- **Ad-hoc Analysis**: Explore data relationships on the fly
- **Historical Trends**: Compare data across different time periods
- **Report Generation**: Quickly pull recent cross-table data

---

## Troubleshooting

### Query Not Matching Expected Pattern

**Problem:** Query generates basic SQL instead of JOIN + date filter

**Solutions:**
1. Check spelling and phrasing
2. Use supported time phrases: "last week", "last N days", "this month", "today"
3. Include both table names: "orders with items" not just "orders"
4. Try alternative verbs: "show", "get", "display", "find"

### Foreign Key Detection Issues

**Problem:** JOIN uses wrong column names

**Solution:** The system assumes foreign keys follow the pattern `{table}_id`. For example:
- `orders.id` links to `order_items.orders_id`
- `customers.id` links to `orders.customers_id`

If your database uses different naming:
- Rename columns to follow this pattern, OR
- Use explicit JOIN syntax in your query

### Date Column Assumptions

**Problem:** Query fails because `created_at` column doesn't exist

**Solution:** The patterns assume tables have a `created_at` column. If your table uses different column names:
- `created_date`, `timestamp`, `date_created`, etc.
- You may need to modify the query after generation
- Or add custom patterns for your specific column names

---

## Summary

### What Changed
✅ Added 4 new pattern groups for combined JOIN + date filtering
✅ Positioned before simple JOIN patterns for proper matching
✅ Supports "last week", "last N days", "this month/year", "today"
✅ Voice-friendly natural language phrasing
✅ Works with FREE AI Text-to-SQL converter

### Impact
- Users can now ask complex multi-table questions with time constraints
- Natural language queries more accurately converted to SQL
- Voice input works seamlessly with complex queries
- Reduces need for manual SQL writing

### Try It Now!
1. Open Dashboard → FREE AI Query section
2. Type or speak: **"Show me all orders with their items from last week"**
3. Click **Generate Query**
4. See the proper JOIN with date filter generated automatically!

---

**Generated:** 2025-10-22
**Version:** 1.0 - Enhanced JOIN + Date Patterns
**Feature:** Natural Language Processing for Complex Queries

---

*Speak naturally, query powerfully!* 🚀
