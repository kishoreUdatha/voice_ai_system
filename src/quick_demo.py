"""
Quick Demo - Test the system without OpenAI API
Shows how the database and SQL execution works
"""

import sys
from pathlib import Path

# Add modules to path
sys.path.insert(0, str(Path(__file__).parent))

from modules import DatabaseHandler

def quick_demo():
    """Run quick demo queries without API"""
    print("=" * 70)
    print(" " * 10 + "VOICE-DRIVEN AI SYSTEM - DEMO MODE")
    print("=" * 70)
    print()

    # Initialize database
    print("[STEP 1] Connecting to database...")
    db = DatabaseHandler()

    if not db.connect():
        print("[ERROR] Database connection failed!")
        return

    print("[SUCCESS] Database connected with sample data!\n")

    # Demo queries
    demo_tests = [
        {
            "query": "Show me all users",
            "sql": "SELECT * FROM users;",
        },
        {
            "query": "Get all products",
            "sql": "SELECT * FROM products;",
        },
        {
            "query": "Show total number of orders",
            "sql": "SELECT COUNT(*) as total_orders FROM orders;",
        },
        {
            "query": "Find expensive products (price > 100)",
            "sql": "SELECT name, price FROM products WHERE price > 100 ORDER BY price DESC;",
        }
    ]

    print("[STEP 2] Running demo queries...\n")

    for i, test in enumerate(demo_tests, 1):
        print("=" * 70)
        print(f"Query {i}: {test['query']}")
        print("=" * 70)
        print(f"Generated SQL: {test['sql']}")
        print()

        # Execute query
        results = db.execute_query(test['sql'])

        if results:
            print(f"[SUCCESS] Found {len(results)} result(s):\n")

            # Display results in a nice format
            for j, row in enumerate(results, 1):
                print(f"  Row {j}: {row}")

        else:
            print("[ERROR] Query failed!")

        print()

    # Summary
    print("=" * 70)
    print(" " * 20 + "DATABASE SUMMARY")
    print("=" * 70)

    # Get counts
    user_count = db.execute_query("SELECT COUNT(*) as count FROM users;")
    product_count = db.execute_query("SELECT COUNT(*) as count FROM products;")
    order_count = db.execute_query("SELECT COUNT(*) as count FROM orders;")

    if user_count and product_count and order_count:
        print(f"\n  Total Users:    {user_count[0]['count']}")
        print(f"  Total Products: {product_count[0]['count']}")
        print(f"  Total Orders:   {order_count[0]['count']}")

    print()

    # Cleanup
    db.disconnect()

    print("=" * 70)
    print(" " * 25 + "DEMO COMPLETE!")
    print("=" * 70)
    print()
    print("What you just saw:")
    print("  [✓] Natural language queries")
    print("  [✓] Converted to SQL")
    print("  [✓] Executed on database")
    print("  [✓] Results displayed")
    print()
    print("=" * 70)
    print(" " * 15 + "TO USE FULL AI-POWERED FEATURES")
    print("=" * 70)
    print()
    print("Your API key is already configured!")
    print("You just need to add credits to use it:")
    print()
    print("  1. Go to: https://platform.openai.com/account/billing")
    print("  2. Click 'Add payment method'")
    print("  3. Add $5-10 credits (goes a long way!)")
    print("  4. Run: py main.py")
    print()
    print("With credits, the AI will:")
    print("  • Generate SQL from ANY natural language query")
    print("  • Handle complex questions automatically")
    print("  • No pre-defined queries needed!")
    print()
    print("=" * 70)

if __name__ == "__main__":
    quick_demo()
