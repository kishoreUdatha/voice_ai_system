# Universal Query Builder - Complete Guide

## Overview

The Universal Query Builder is a powerful, ML-powered system that supports **both SQL and NoSQL databases** with natural language query generation capabilities.

### Supported Databases

**SQL Databases:**
- MySQL
- PostgreSQL
- SQLite

**NoSQL Databases:**
- MongoDB
- Redis

---

## Features

### ✓ Core Capabilities

1. **Multi-Database Support** - Single unified API for all databases
2. **Natural Language Processing** - Convert plain English to queries
3. **ML Model Training** - Train custom models on your data
4. **Query Validation** - Security checks and syntax validation
5. **Query Translation** - Convert between different database types
6. **Batch Processing** - Generate multiple queries efficiently

### ✓ Query Types Supported

- **SELECT/FIND** - Retrieve data
- **INSERT** - Add new records
- **UPDATE** - Modify existing records
- **DELETE** - Remove records
- **COUNT** - Count records
- **AGGREGATE** - AVG, SUM, MIN, MAX, GROUP BY
- **JOIN** - Combine multiple tables (SQL, MongoDB $lookup)

---

## Installation

### 1. Prerequisites

```bash
# Install required packages
pip install torch transformers tqdm numpy

# For training (optional)
pip install datasets accelerate
```

### 2. Project Structure

```
voice_ai_system/
├── src/
│   ├── query_builder/          # Query builder modules
│   │   ├── __init__.py
│   │   ├── base_query_builder.py
│   │   ├── sql_builder.py
│   │   ├── nosql_builder.py
│   │   └── unified_builder.py
│   └── ml_models/              # ML training modules
│       ├── __init__.py
│       ├── dataset_generator.py
│       ├── query_model.py
│       └── trainer.py
├── data/
│   └── training_data/          # Generated datasets
├── models/
│   └── query_model/            # Trained models
├── train_query_model.py        # Training script
├── test_query_builder.py       # Test suite
└── QUERY_BUILDER_GUIDE.md      # This file
```

---

## Quick Start

### Basic Usage - SQL Queries

```python
from query_builder import UnifiedQueryBuilder, DatabaseType

# Initialize builder
builder = UnifiedQueryBuilder()

# Set database type
builder.set_database(DatabaseType.SQLITE)

# Build SELECT query
query = builder.build_select(
    'users',
    columns=['id', 'name', 'email'],
    where={'age': {'$gt': 18}},
    limit=10
)
print(query)
# Output: SELECT id, name, email FROM users WHERE age > 18 LIMIT 10;
```

### Basic Usage - MongoDB Queries

```python
# Switch to MongoDB
builder.set_database(DatabaseType.MONGODB)

# Build find query
query = builder.build_select(
    'users',
    columns=['name', 'email'],
    where={'age': {'$gt': 18}},
    limit=10
)
print(query)
# Output: db.users.find({"age": {"$gt": 18}}, {"name": 1, "email": 1}).limit(10)
```

### Natural Language to Query

```python
# Natural language query
response = builder.parse_natural_language(
    "Show all users where age greater than 18",
    database_type=DatabaseType.SQLITE,
    schema={'users': [{'name': 'id'}, {'name': 'name'}, {'name': 'age'}]}
)

print(f"Generated Query: {response.query}")
print(f"Confidence: {response.confidence}")
```

---

## API Reference

### UnifiedQueryBuilder

#### Methods

**`set_database(database_type: DatabaseType)`**
Set the current database type.

```python
builder.set_database(DatabaseType.MYSQL)
```

**`build_select(table, columns=None, where=None, limit=None, order_by=None, **kwargs)`**
Build SELECT query or equivalent.

```python
# SQL
query = builder.build_select(
    'products',
    columns=['id', 'name', 'price'],
    where={'price': {'$gt': 100}, 'category': 'Electronics'},
    order_by='price DESC',
    limit=20
)

# MongoDB
query = builder.build_select(
    'products',
    columns=['name', 'price'],
    where={'price': {'$gt': 100}},
    limit=20
)
```

**`build_insert(table, data)`**
Build INSERT query.

```python
query = builder.build_insert(
    'users',
    {'name': 'John Doe', 'email': 'john@example.com', 'age': 30}
)
```

**`build_update(table, data, where)`**
Build UPDATE query.

```python
query = builder.build_update(
    'users',
    {'email': 'newemail@example.com'},
    where={'id': 123}
)
```

**`build_delete(table, where)`**
Build DELETE query.

```python
query = builder.build_delete(
    'users',
    where={'id': 123}
)
```

**`build_count(table, where=None)`**
Build COUNT query.

```python
# SQL
query = builder.build_count('users', where={'age': {'$gte': 18}})
# MongoDB
query = builder.build_count('users', where={'age': {'$gte': 18}})
```

**`build_aggregate(table, aggregation, column, where=None, group_by=None)`**
Build aggregation query.

```python
# Average price per category
query = builder.build_aggregate(
    'products',
    aggregation='avg',
    column='price',
    group_by='category'
)

# SQL Output:
# SELECT category, AVG(price) as avg_price FROM products GROUP BY category;

# MongoDB Output:
# db.products.aggregate([{"$group": {"_id": "$category", "avg_price": {"$avg": "$price"}}}])
```

**`build_join(table1, table2, join_type, on_condition, columns=None, where=None)`**
Build JOIN query (SQL and MongoDB).

```python
# SQL
query = builder.build_join(
    'users',
    'orders',
    join_type='INNER',
    on_condition='users.id = orders.user_id',
    columns=['users.name', 'orders.total']
)

# MongoDB
query = builder.build_join(
    'users',
    'orders',
    join_type='left',
    on_condition='_id=user_id'
)
```

**`parse_natural_language(query, database_type=None, schema=None)`**
Parse natural language to query.

```python
response = builder.parse_natural_language(
    "Find products with price between 50 and 200",
    database_type=DatabaseType.SQLITE,
    schema={'products': [{'name': 'id'}, {'name': 'price'}]}
)
```

**`validate_query(query, database_type=None)`**
Validate query for security and correctness.

```python
validation = builder.validate_query("SELECT * FROM users;")
if validation['valid']:
    print("Query is safe to execute")
else:
    print(f"Errors: {validation['errors']}")
```

---

## WHERE Clause Operators

### SQL Style (Works for all databases)

```python
where = {
    # Equals
    'name': 'John',

    # Greater than
    'age': {'$gt': 18},

    # Greater than or equal
    'price': {'$gte': 100},

    # Less than
    'stock': {'$lt': 10},

    # Less than or equal
    'rating': {'$lte': 5},

    # Not equal
    'status': {'$ne': 'deleted'},

    # IN clause
    'category': {'$in': ['Electronics', 'Books', 'Toys']},

    # LIKE pattern
    'name': {'$like': '%phone%'},

    # BETWEEN
    'price': {'$between': [50, 200]}
}
```

---

## Training the ML Model

### Step 1: Generate Training Dataset

```bash
python train_query_model.py --generate-dataset --sql-examples 5000 --mongodb-examples 2000
```

Or in Python:

```python
from ml_models import QueryDatasetGenerator

generator = QueryDatasetGenerator()
dataset = generator.generate_full_dataset(
    sql_examples=5000,
    mongodb_examples=2000
)
```

### Step 2: Train the Model

```bash
# Basic training
python train_query_model.py --num-epochs 10 --batch-size 8

# Advanced training
python train_query_model.py \
    --model-name t5-base \
    --num-epochs 20 \
    --batch-size 16 \
    --learning-rate 5e-5 \
    --gradient-accumulation 2
```

### Step 3: Use Trained Model

```python
from ml_models import QueryGenerationModel

# Load trained model
model = QueryGenerationModel.load_model('models/query_model/best_model')

# Generate query
query = model.generate_query(
    "Show all users with age greater than 18",
    database_type="sql"
)
print(query)
```

---

## Training Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `--model-name` | `t5-small` | Base model (t5-small, t5-base, codet5-base) |
| `--num-epochs` | `10` | Number of training epochs |
| `--batch-size` | `8` | Training batch size |
| `--learning-rate` | `5e-5` | Learning rate |
| `--max-length` | `512` | Maximum sequence length |
| `--warmup-steps` | `500` | Warmup steps for scheduler |
| `--gradient-accumulation` | `1` | Gradient accumulation steps |

---

## Examples

### Example 1: E-commerce Product Search

```python
builder = UnifiedQueryBuilder()
builder.set_database(DatabaseType.MYSQL)

# Find expensive electronics
query = builder.build_select(
    'products',
    where={
        'category': 'Electronics',
        'price': {'$gt': 500},
        'stock': {'$gt': 0}
    },
    order_by='price DESC',
    limit=10
)
# SELECT * FROM products WHERE category = 'Electronics' AND price > 500 AND stock > 0 ORDER BY price DESC LIMIT 10;
```

### Example 2: User Analytics

```python
builder.set_database(DatabaseType.POSTGRESQL)

# Count users per city
query = builder.build_aggregate(
    'users',
    aggregation='count',
    column='*',
    group_by='city'
)
# SELECT city, COUNT(*) as count_* FROM users GROUP BY city;
```

### Example 3: MongoDB Social Media

```python
builder.set_database(DatabaseType.MONGODB)

# Find popular posts
query = builder.build_select(
    'posts',
    where={'likes': {'$gte': 100}},
    order_by='likes:-1',
    limit=20
)
# db.posts.find({"likes": {"$gte": 100}}).sort({"likes": -1}).limit(20)
```

### Example 4: JOIN Query

```python
builder.set_database(DatabaseType.SQLITE)

# Users with their orders
query = builder.build_join(
    'users',
    'orders',
    join_type='LEFT',
    on_condition='users.id = orders.user_id',
    columns=['users.name', 'users.email', 'orders.total', 'orders.status']
)
# SELECT users.name, users.email, orders.total, orders.status FROM users LEFT JOIN orders ON users.id = orders.user_id;
```

### Example 5: Batch Query Generation

```python
queries = [
    "Show all users",
    "Count products",
    "Average price of products",
    "Find users with age greater than 18"
]

responses = builder.batch_generate_queries(
    queries,
    database_type=DatabaseType.SQLITE,
    schema=my_schema
)

for query, response in zip(queries, responses):
    print(f"{query} -> {response.query}")
```

---

## Testing

### Run All Tests

```bash
python test_query_builder.py
```

### Test Individual Components

```python
from test_query_builder import (
    test_sql_builder,
    test_nosql_builder,
    test_unified_builder,
    test_natural_language_parsing
)

# Test SQL builder
test_sql_builder()

# Test NoSQL builder
test_nosql_builder()

# Test unified builder
test_unified_builder()

# Test NL parsing
test_natural_language_parsing()
```

---

## Advanced Features

### Query Translation

Translate queries between different database types:

```python
sql_query = "SELECT * FROM users WHERE age > 18;"

# Translate SQL to MongoDB
mongo_query = builder.translate_query(
    sql_query,
    from_db=DatabaseType.SQLITE,
    to_db=DatabaseType.MONGODB,
    schema=schema
)
```

### Query Explanation

Get human-readable explanations of queries:

```python
explanation = builder.explain_query(
    "SELECT * FROM users WHERE age > 18 ORDER BY name LIMIT 10;",
    database_type=DatabaseType.SQLITE
)
print(explanation)
# Output: "This query retrieves data from the database. It includes filtering conditions to select specific records. Results are sorted in a specific order. The number of results is limited."
```

---

## Security

### Built-in Security Features

1. **Operation Blocking** - Dangerous operations (DROP, TRUNCATE) are blocked
2. **SQL Injection Prevention** - Parameterized queries and pattern detection
3. **Query Validation** - All queries validated before execution
4. **Length Limits** - Maximum query length enforced

### Validation Example

```python
# This will be blocked
result = builder.validate_query("DROP TABLE users;")
print(result['errors'])  # ['Dangerous operation detected: DROP']

# This will pass
result = builder.validate_query("SELECT * FROM users;")
print(result['valid'])  # True
```

---

## Performance Tips

1. **Use Batch Processing** - Process multiple queries together
2. **Cache Schemas** - Reuse schema information
3. **Limit Result Sets** - Always use LIMIT for large tables
4. **Use Indexes** - Ensure database has proper indexes
5. **Gradient Accumulation** - Use for training with limited memory

---

## Troubleshooting

### Issue: Import errors

```python
# Make sure src is in your Python path
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent / 'src'))
```

### Issue: Model training out of memory

```bash
# Reduce batch size and use gradient accumulation
python train_query_model.py --batch-size 4 --gradient-accumulation 4
```

### Issue: Low query accuracy

1. Generate more training data
2. Train for more epochs
3. Use larger base model (t5-base instead of t5-small)
4. Provide better schema information

---

## Best Practices

1. **Always provide schema** - Improves accuracy significantly
2. **Validate queries** - Use `validate_query()` before execution
3. **Test queries** - Test generated queries before production use
4. **Use specific column names** - Better than SELECT *
5. **Set appropriate limits** - Prevent accidentally large result sets
6. **Train on your domain** - Generate custom training data for your use case

---

## Roadmap

**Planned Features:**
- [ ] Support for more NoSQL databases (Cassandra, DynamoDB)
- [ ] Complex subquery support
- [ ] Window functions for SQL
- [ ] Query optimization suggestions
- [ ] Multi-language support
- [ ] Real-time query correction
- [ ] Query performance estimation

---

## License

This project is part of the Voice AI System.

---

## Support

For issues, questions, or contributions, please check the project repository.

**Last Updated:** 2025-10-19
**Version:** 1.0
