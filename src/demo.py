"""
Demo Mode - Test the system without OpenAI API
Works with pre-defined SQL queries
"""

import sys
from pathlib import Path

# Add modules to path
sys.path.insert(0, str(Path(__file__).parent))

from modules import DatabaseHandler

def demo_queries():
    """Run demo queries without API"""
    print("=" * 60)
    print("Voice-Driven AI System - DEMO MODE")
    print("Testing database with pre-generated SQL queries")
    print("=" * 60)

    # Initialize database
    print("\n[1/3] Connecting to database...")
    db = DatabaseHandler()

    if not db.connect():
        print("[ERROR] Database connection failed!")
        return

    print("[OK] Database connected\n")

    # Demo queries
    demo_tests = [
        {
            "query": "Show me all users",
            "sql": "SELECT * FROM users;",
            "description": "Retrieve all users from database"
        },
        {
            "query": "Get all products",
            "sql": "SELECT * FROM products;",
            "description": "List all products"
        },
        {
            "query": "Show total number of orders",
            "sql": "SELECT COUNT(*) as total_orders FROM orders;",
            "description": "Count total orders"
        },
        {
            "query": "Find products with price > 50",
            "sql": "SELECT * FROM products WHERE price > 50;",
            "description": "Filter products by price"
        },
        {
            "query": "Show top 3 expensive products",
            "sql": "SELECT name, price FROM products ORDER BY price DESC LIMIT 3;",
            "description": "Sort and limit results"
        }
    ]

    print("[2/3] Running demo queries...\n")

    for i, test in enumerate(demo_tests, 1):
        print("=" * 60)
        print(f"DEMO QUERY {i}/{len(demo_tests)}")
        print("=" * 60)
        print(f"Natural Language: \"{test['query']}\"")
        print(f"Description: {test['description']}")
        print(f"Generated SQL: {test['sql']}")
        print()

        # Execute query
        results = db.execute_query(test['sql'])

        if results:
            print(f"[OK] Query successful! Got {len(results)} result(s)\n")

            # Display results
            print("Results:")
            print("-" * 60)

            for row in results:
                print(f"  {row}")

            print("-" * 60)
        else:
            print("[ERROR] Query failed!")

        print()

        # Pause between queries
        if i < len(demo_tests):
            input("Press Enter to continue...")
            print()

    # Summary
    print("\n[3/3] Demo Complete!")
    print("=" * 60)
    print("Database Statistics:")

    # Get counts
    user_count = db.execute_query("SELECT COUNT(*) as count FROM users;")
    product_count = db.execute_query("SELECT COUNT(*) as count FROM products;")
    order_count = db.execute_query("SELECT COUNT(*) as count FROM orders;")

    if user_count and product_count and order_count:
        print(f"  - Total Users: {user_count[0]['count']}")
        print(f"  - Total Products: {product_count[0]['count']}")
        print(f"  - Total Orders: {order_count[0]['count']}")

    print("=" * 60)

    # Cleanup
    db.disconnect()

    print("\n" + "=" * 60)
    print("DEMO SUCCESSFUL!")
    print("=" * 60)
    print("\nWhat you just saw:")
    print("  1. Natural language queries converted to SQL")
    print("  2. SQL executed on SQLite database")
    print("  3. Results displayed in formatted output")
    print("\nWith OpenAI API credits:")
    print("  - AI will generate SQL automatically from ANY query")
    print("  - No pre-defined queries needed")
    print("  - Much more flexible and powerful!")
    print("\nTo enable full AI features:")
    print("  1. Go to: https://platform.openai.com/account/billing")
    print("  2. Add payment method")
    print("  3. Add $5-10 credits")
    print("  4. Run: py main.py")
    print("=" * 60)

if __name__ == "__main__":
    demo_queries()
