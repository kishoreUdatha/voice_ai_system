# Natural Language Query Examples - Quick Reference

This guide shows you how to query your database using natural language with the enhanced AI query generator.

---

## Basic Queries

### Get All Records
```
"Show me all users"
"Get all products"
"List orders"
"Display users"
"Fetch all customers"
```
→ `SELECT * FROM [table];`

### Count Records
```
"How many users?"
"Count products"
"Total number of orders"
"Number of customers"
```
→ `SELECT COUNT(*) as total FROM [table];`

### Get Top N Records
```
"Top 5 products"
"First 10 users"
"Show 20 orders"
"Get 3 customers"
```
→ `SELECT * FROM [table] LIMIT N;`

---

## Filtering Queries

### Greater Than / Less Than
```
"Find products with price greater than 100"
"Show users where age > 25"
"Get products with stock less than 10"
"Products where price below 50"
```
→ `SELECT * FROM [table] WHERE [column] > [value];`

### Equals
```
"Show users where name = 'John'"
"Get products where category equals 'Electronics'"
"Find orders where status is 'completed'"
```
→ `SELECT * FROM [table] WHERE [column] = '[value]';`

### Between Range
```
"Get products where price between 50 and 200"
"Show users where age between 18 and 65"
"Find orders where amount between 100 and 500"
```
→ `SELECT * FROM [table] WHERE [column] BETWEEN [val1] AND [val2];`

### Contains (LIKE)
```
"Find products where name like 'phone'"
"Show users where email contains 'gmail'"
"Get products matching 'laptop'"
```
→ `SELECT * FROM [table] WHERE [column] LIKE '%[value]%';`

### Complex Conditions (AND)
```
"Find products where price > 100 and stock < 50"
"Show users where age > 18 and city = 'NYC'"
```
→ `SELECT * FROM [table] WHERE [col1] > [val1] AND [col2] < [val2];`

### Complex Conditions (OR)
```
"Get users where name = 'John' or name = 'Jane'"
"Find orders where status = 'pending' or status = 'processing'"
```
→ `SELECT * FROM [table] WHERE [col1] = '[val1]' OR [col2] = '[val2]';`

---

## Aggregate Functions

### Average
```
"Average price of products"
"Avg salary in employees"
"Mean age of users"
```
→ `SELECT AVG([column]) as average FROM [table];`

### Sum
```
"Sum price in orders"
"Total salary of employees"
"Add up quantity in inventory"
```
→ `SELECT SUM([column]) as total FROM [table];`

### Minimum
```
"Minimum price in products"
"Lowest salary from employees"
"Smallest quantity in inventory"
```
→ `SELECT MIN([column]) as minimum FROM [table];`

### Maximum
```
"Maximum price from products"
"Highest salary in employees"
"Largest quantity from inventory"
```
→ `SELECT MAX([column]) as maximum FROM [table];`

### Count Distinct
```
"Count distinct category in products"
"How many unique cities in users"
```
→ `SELECT COUNT(DISTINCT [column]) as total FROM [table];`

---

## Sorting & Ordering

### Order By Ascending
```
"Show products ordered by price"
"Get users sorted by name"
"Sort employees by age"
```
→ `SELECT * FROM [table] ORDER BY [column] ASC;`

### Order By Descending
```
"Show products ordered by price desc"
"Get users sorted by name descending"
"Products sorted by price highest"
```
→ `SELECT * FROM [table] ORDER BY [column] DESC;`

### Top N with Sorting
```
"Top 3 products by price desc"
"First 5 users ordered by age"
"Get 10 products with highest price"
```
→ `SELECT * FROM [table] ORDER BY [column] DESC LIMIT N;`

---

## Grouping

### Group By Count
```
"Count products per category"
"How many orders per customer"
"Number of users by city"
```
→ `SELECT [group_column], COUNT(*) as count FROM [table] GROUP BY [group_column];`

### Group By Sum
```
"Sum price per category in products"
"Total sales per customer in orders"
"Sum quantity per product in inventory"
```
→ `SELECT [group_column], SUM([sum_column]) as total FROM [table] GROUP BY [group_column];`

---

## Distinct Values

### Get Unique Values
```
"Show distinct category from products"
"Get unique cities in users"
"List distinct status from orders"
```
→ `SELECT DISTINCT [column] FROM [table];`

---

## Join Queries

### Inner Join
```
"Show users with their orders"
"Get customers with their purchases"
"Find employees with their departments"
```
→ `SELECT * FROM [table1] INNER JOIN [table2] ON [table1].id = [table2].[table1]_id;`

### Join with Explicit Column
```
"Join users and orders on user_id"
"Combine products and reviews on product_id"
```
→ `SELECT * FROM [table1] INNER JOIN [table2] ON [table1].[column] = [table2].[column];`

### Left Join (All from first table)
```
"Get all users and their orders"
"Show all products and their reviews"
```
→ `SELECT * FROM [table1] LEFT JOIN [table2] ON [table1].id = [table2].[table1]_id;`

---

## Date & Time Queries

### Last N Days
```
"Orders from last 7 days"
"Users from last 30 days"
"Recent products from last 14 days"
```
→ `SELECT * FROM [table] WHERE created_at >= datetime('now', '-N days');`

### Today's Records
```
"Today's orders"
"Users created today"
"Orders made today"
```
→ `SELECT * FROM [table] WHERE DATE(created_at) = DATE('now');`

---

## Special Queries

### Most Expensive
```
"Most expensive product"
"Highest priced item"
"Most costly product"
```
→ `SELECT * FROM products ORDER BY price DESC LIMIT 1;`

### Least Expensive
```
"Cheapest expensive product"
"Lowest priced item"
"Least costly product"
```
→ `SELECT * FROM products ORDER BY price ASC LIMIT 1;`

---

## Fuzzy Matching Examples

The system handles typos and variations automatically:

```
"Show all usr"           → SELECT * FROM users;
"Get productz"           → SELECT * FROM products;
"How many ordre"         → SELECT COUNT(*) FROM orders;
"List custmers"          → SELECT * FROM customers;
```

**Supported Variations:**
- Typos: "usr" → "users"
- Plural/Singular: "user" → "users", "products" → "product"
- Partial matches: "prod" → "products"

---

## Multi-Column Selection

```
"Show name and email from users"
"Get product_name and price from products"
"Select id and status from orders"
```
→ `SELECT [col1], [col2] FROM [table];`

---

## Tips for Better Results

### ✓ DO:
- Use clear, simple language
- Mention the table name explicitly
- Use common SQL keywords (show, get, find, count, etc.)
- Specify column names when filtering
- Use "from/in/of [table]" to indicate the table

### ✗ AVOID:
- Overly complex sentences
- Ambiguous references
- Multiple operations in one query
- Nested conditions (not yet supported)

---

## Common Patterns

| What You Want | How to Ask | Generated SQL |
|---------------|------------|---------------|
| All records | "Show all users" | `SELECT * FROM users;` |
| Record count | "How many products" | `SELECT COUNT(*) FROM products;` |
| Filtered records | "Products with price > 100" | `SELECT * FROM products WHERE price > 100;` |
| Sorted records | "Users ordered by name" | `SELECT * FROM users ORDER BY name;` |
| Top records | "Top 5 products" | `SELECT * FROM products LIMIT 5;` |
| Average value | "Average price of products" | `SELECT AVG(price) FROM products;` |
| Grouped count | "Count products per category" | `SELECT category, COUNT(*) FROM products GROUP BY category;` |
| Joined data | "Users with their orders" | `SELECT * FROM users INNER JOIN orders ON users.id = orders.user_id;` |

---

## Error Messages & Help

If your query isn't recognized, you'll see helpful examples:

```
[FREE AI] Could not convert query. Try rephrasing.
[FREE AI] Supported query patterns:

  Basic Queries:
    - Show me all [table]
    - How many [table]

  Filtering:
    - Find [table] with [column] greater than [value]
    - Show [table] where [column] = [value]

  Aggregates:
    - Average [column] of [table]
    - Sum [column] in [table]

  Joins:
    - Show [table1] with their [table2]
```

---

## Testing Your Queries

Run the test suite to see all supported patterns:
```bash
cd voice_ai_system
python src/modules/free_text_to_sql.py
```

---

## Need More Help?

1. Check the test suite for working examples
2. Review the IMPROVEMENTS_SUMMARY.md for technical details
3. Use the help examples shown when a query fails
4. Try rephrasing your query using simpler language

---

**Remember:** The system supports **SELECT queries only** for security. Operations like INSERT, UPDATE, DELETE, and DROP are blocked.

**Last Updated:** 2025-10-19
