"""
Quick test script for Voice-Driven AI System
"""

import sys
from pathlib import Path

# Add modules to path
sys.path.insert(0, str(Path(__file__).parent))

from modules import (
    get_config,
    TextToSQLConverter,
    DatabaseHandler,
)

def test_system():
    """Test the system with a simple query"""
    print("=" * 60)
    print("Testing Voice-Driven AI System")
    print("=" * 60)

    # Initialize components
    print("\n[1/4] Initializing components...")
    config = get_config()
    text_to_sql = TextToSQLConverter()
    db_handler = DatabaseHandler()

    # Connect to database
    print("\n[2/4] Connecting to database...")
    if not db_handler.connect():
        print("[ERROR] Database connection failed!")
        return

    print("[OK] Database connected")

    # Get schema
    schema = db_handler.get_schema_info()
    print(f"[OK] Found {len(schema)} tables")

    # Test query
    print("\n[3/4] Testing text-to-SQL conversion...")
    test_query = "Show me all users"
    print(f"Query: \"{test_query}\"")

    sql = text_to_sql.convert(test_query, schema)

    if not sql:
        print("[ERROR] SQL generation failed!")
        db_handler.disconnect()
        return

    print(f"[OK] Generated SQL: {sql}")

    # Validate SQL
    validation = text_to_sql.validate_sql(sql)
    if not validation['valid']:
        print(f"[ERROR] Validation failed: {validation['reason']}")
        db_handler.disconnect()
        return

    print("[OK] SQL validated")

    # Execute query
    print("\n[4/4] Executing query...")
    results = db_handler.execute_query(sql)

    if results:
        print(f"[OK] Query successful! Got {len(results)} results")
        print("\nResults:")
        for i, row in enumerate(results[:5], 1):
            print(f"  {i}. {row}")

        if len(results) > 5:
            print(f"  ... and {len(results) - 5} more rows")
    else:
        print("[ERROR] Query execution failed!")

    # Cleanup
    db_handler.disconnect()

    print("\n" + "=" * 60)
    print("Test Complete!")
    print("=" * 60)

if __name__ == "__main__":
    test_system()
