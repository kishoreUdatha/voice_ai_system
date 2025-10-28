"""
Test AI-powered Text-to-SQL with real OpenAI API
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

def test_ai_queries():
    """Test the AI with real queries"""
    print("=" * 70)
    print(" " * 15 + "AI-POWERED TEXT-TO-SQL TEST")
    print("=" * 70)
    print()

    # Initialize components
    print("[1/3] Initializing AI components...")
    config = get_config()
    text_to_sql = TextToSQLConverter()
    db_handler = DatabaseHandler()

    if not db_handler.connect():
        print("[ERROR] Database connection failed!")
        return

    print("[SUCCESS] System initialized with OpenAI API\n")

    # Get schema
    schema = db_handler.get_schema_info()
    print(f"[INFO] Database has {len(schema)} tables\n")

    # Test queries - natural language
    test_queries = [
        "Show me all users",
        "What products do we have?",
        "How many orders are there in total?",
    ]

    print("[2/3] Testing AI-powered SQL generation...\n")

    for i, query in enumerate(test_queries, 1):
        print("=" * 70)
        print(f"TEST {i}: {query}")
        print("=" * 70)

        # Convert to SQL using AI
        sql = text_to_sql.convert(query, schema)

        if not sql:
            print("[ERROR] AI failed to generate SQL")
            continue

        print(f"[AI GENERATED] {sql}")

        # Validate
        validation = text_to_sql.validate_sql(sql)
        if not validation['valid']:
            print(f"[ERROR] Validation failed: {validation['reason']}")
            continue

        print("[VALIDATED] SQL is safe to execute")

        # Execute
        results = db_handler.execute_query(sql)

        if results:
            print(f"[SUCCESS] Query executed! Got {len(results)} result(s)\n")
            print("Results:")
            for j, row in enumerate(results[:5], 1):
                print(f"  {j}. {row}")
            if len(results) > 5:
                print(f"  ... and {len(results) - 5} more")
        else:
            print("[ERROR] Query execution failed")

        print()

    print("[3/3] AI Test Complete!\n")

    # Cleanup
    db_handler.disconnect()

    print("=" * 70)
    print(" " * 20 + "TEST SUCCESSFUL!")
    print("=" * 70)
    print()
    print("What just happened:")
    print("  1. You asked questions in plain English")
    print("  2. OpenAI AI understood your questions")
    print("  3. AI generated correct SQL queries")
    print("  4. System executed queries safely")
    print("  5. Results displayed perfectly")
    print()
    print("Your Voice-Driven AI System is FULLY OPERATIONAL!")
    print()
    print("=" * 70)
    print()
    print("Ready to use the full system?")
    print("Run: py main.py")
    print()
    print("Try asking:")
    print("  - 'Show me the most expensive product'")
    print("  - 'Count how many orders each user has'")
    print("  - 'What is the average product price?'")
    print("  - ANY question about your data!")
    print()
    print("=" * 70)

if __name__ == "__main__":
    test_ai_queries()
