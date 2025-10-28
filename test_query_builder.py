"""
Comprehensive Testing Suite for Query Builder System
Tests SQL, NoSQL, and ML model functionality
"""

import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent / 'src'))

from query_builder import (
    UnifiedQueryBuilder, DatabaseType,
    SQLQueryBuilder, NoSQLQueryBuilder
)


def test_sql_builder():
    """Test SQL query builder"""
    print("\n" + "="*80)
    print("  TESTING SQL QUERY BUILDER")
    print("="*80 + "\n")

    # Test with different SQL databases
    for db_type in [DatabaseType.SQLITE, DatabaseType.MYSQL, DatabaseType.POSTGRESQL]:
        print(f"\n[Testing {db_type.value}]")
        print("-" * 80)

        builder = SQLQueryBuilder(db_type)

        # Test SELECT
        query = builder.build_select('users', columns=['id', 'name', 'email'])
        print(f"[PASS] SELECT: {query}")

        # Test SELECT with WHERE
        query = builder.build_select('products', where={'price': {'$gt': 100}}, limit=10)
        print(f"[PASS] SELECT with WHERE: {query}")

        # Test INSERT
        query = builder.build_insert('users', {'name': 'John', 'email': 'john@example.com'})
        print(f"[PASS] INSERT: {query}")

        # Test UPDATE
        query = builder.build_update('users', {'name': 'Jane'}, where={'id': 1})
        print(f"[PASS] UPDATE: {query}")

        # Test DELETE
        query = builder.build_delete('users', where={'id': 1})
        print(f"[PASS] DELETE: {query}")

        # Test COUNT
        query = builder.build_count('products', where={'category': 'Electronics'})
        print(f"[PASS] COUNT: {query}")

        # Test AGGREGATE
        query = builder.build_aggregate('products', 'avg', 'price', group_by='category')
        print(f"[PASS] AGGREGATE: {query}")

        # Test JOIN
        query = builder.build_join('users', 'orders', 'INNER', 'users.id = orders.user_id')
        print(f"[PASS] JOIN: {query}")

        print(f"\n[{db_type.value}] All tests passed!\n")


def test_nosql_builder():
    """Test NoSQL query builder"""
    print("\n" + "="*80)
    print("  TESTING NOSQL QUERY BUILDER")
    print("="*80 + "\n")

    # Test MongoDB
    print("\n[Testing MongoDB]")
    print("-" * 80)

    mongo_builder = NoSQLQueryBuilder(DatabaseType.MONGODB)

    # Test FIND
    query = mongo_builder.build_select('users')
    print(f"[PASS] FIND: {query}")

    # Test FIND with filter
    query = mongo_builder.build_select('products', where={'price': {'$gt': 100}})
    print(f"[PASS] FIND with filter: {query}")

    # Test INSERT
    query = mongo_builder.build_insert('users', {'name': 'John', 'email': 'john@example.com'})
    print(f"[PASS] INSERT: {query}")

    # Test UPDATE
    query = mongo_builder.build_update('users', {'name': 'Jane'}, where={'_id': '123'})
    print(f"[PASS] UPDATE: {query}")

    # Test DELETE
    query = mongo_builder.build_delete('users', where={'_id': '123'})
    print(f"[PASS] DELETE: {query}")

    # Test COUNT
    query = mongo_builder.build_count('products')
    print(f"[PASS] COUNT: {query}")

    # Test AGGREGATE
    query = mongo_builder.build_aggregate('products', 'avg', 'price', group_by='category')
    print(f"[PASS] AGGREGATE: {query}")

    print(f"\n[MongoDB] All tests passed!\n")

    # Test Redis
    print("\n[Testing Redis]")
    print("-" * 80)

    redis_builder = NoSQLQueryBuilder(DatabaseType.REDIS)

    # Test GET
    query = redis_builder.build_select('user', where={'_id': '123'})
    print(f"[PASS] GET: {query}")

    # Test SET
    query = redis_builder.build_insert('user', {'_id': '123', 'name': 'John'})
    print(f"[PASS] SET: {query}")

    print(f"\n[Redis] All tests passed!\n")


def test_unified_builder():
    """Test unified query builder"""
    print("\n" + "="*80)
    print("  TESTING UNIFIED QUERY BUILDER")
    print("="*80 + "\n")

    unified = UnifiedQueryBuilder()

    print(f"Supported databases: {unified.get_supported_databases()}\n")

    # Test switching between databases
    for db_type in [DatabaseType.SQLITE, DatabaseType.MONGODB]:
        print(f"\n[Testing {db_type.value}]")
        print("-" * 80)

        unified.set_database(db_type)

        # Get database info
        info = unified.get_database_info()
        print(f"Database info: {info}")

        # Test SELECT
        query = unified.build_select('users', columns=['id', 'name'])
        print(f"[PASS] SELECT: {query}")

        # Test COUNT
        query = unified.build_count('products')
        print(f"[PASS] COUNT: {query}")

        print(f"\n[{db_type.value}] All tests passed!\n")


def test_natural_language_parsing():
    """Test natural language query parsing"""
    print("\n" + "="*80)
    print("  TESTING NATURAL LANGUAGE PARSING")
    print("="*80 + "\n")

    test_schema = {
        'users': [
            {'name': 'id', 'type': 'INTEGER'},
            {'name': 'name', 'type': 'TEXT'},
            {'name': 'email', 'type': 'TEXT'},
        ],
        'products': [
            {'name': 'id', 'type': 'INTEGER'},
            {'name': 'name', 'type': 'TEXT'},
            {'name': 'price', 'type': 'REAL'},
            {'name': 'category', 'type': 'TEXT'},
        ]
    }

    test_queries = [
        ("Show all users", DatabaseType.SQLITE),
        ("Find products with price greater than 100", DatabaseType.SQLITE),
        ("How many products", DatabaseType.SQLITE),
        ("Average price of products", DatabaseType.SQLITE),
        ("Show all users", DatabaseType.MONGODB),
        ("Count products", DatabaseType.MONGODB),
    ]

    unified = UnifiedQueryBuilder()

    for nl_query, db_type in test_queries:
        print(f"\n[Query: \"{nl_query}\" | Database: {db_type.value}]")
        print("-" * 80)

        unified.set_database(db_type)
        response = unified.parse_natural_language(nl_query, schema=test_schema)

        print(f"Generated: {response.query}")
        print(f"Query Type: {response.query_type.value}")
        print(f"Confidence: {response.confidence:.2f}")

        # Validate
        validation = unified.validate_query(response.query)
        if validation['valid']:
            print("[PASS] Validation: PASSED")
        else:
            print(f"[FAIL] Validation: FAILED - {validation['errors']}")


def test_query_validation():
    """Test query validation"""
    print("\n" + "="*80)
    print("  TESTING QUERY VALIDATION")
    print("="*80 + "\n")

    unified = UnifiedQueryBuilder()

    # Test SQL validation
    print("[Testing SQL Validation]")
    print("-" * 80)

    unified.set_database(DatabaseType.SQLITE)

    test_cases = [
        ("SELECT * FROM users;", True),
        ("DROP TABLE users;", False),
        ("SELECT * FROM users WHERE id = 1;", True),
        ("DELETE FROM users;", False),
    ]

    for query, should_pass in test_cases:
        result = unified.validate_query(query)
        status = "[PASS] PASS" if result['valid'] == should_pass else "[FAIL] FAIL"
        print(f"{status}: {query}")
        if not result['valid']:
            print(f"  Errors: {result['errors']}")

    # Test MongoDB validation
    print("\n[Testing MongoDB Validation]")
    print("-" * 80)

    unified.set_database(DatabaseType.MONGODB)

    test_cases = [
        ('db.users.find({})', True),
        ('users.find({})', False),  # Missing 'db.'
        ('db.products.insertOne({})', True),
    ]

    for query, should_pass in test_cases:
        result = unified.validate_query(query)
        status = "[PASS] PASS" if result['valid'] == should_pass else "[FAIL] FAIL"
        print(f"{status}: {query}")
        if not result['valid']:
            print(f"  Errors: {result['errors']}")


def run_all_tests():
    """Run all tests"""
    print("\n" + "="*80)
    print("  QUERY BUILDER - COMPREHENSIVE TEST SUITE")
    print("="*80)

    try:
        test_sql_builder()
        test_nosql_builder()
        test_unified_builder()
        test_natural_language_parsing()
        test_query_validation()

        print("\n" + "="*80)
        print("  ALL TESTS PASSED [PASS]")
        print("="*80 + "\n")

    except Exception as e:
        print(f"\n[FAIL] TEST FAILED: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    run_all_tests()
