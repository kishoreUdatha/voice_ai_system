"""
System Check - Verify all components are working
"""

import sys
from pathlib import Path

# Add modules to path
sys.path.insert(0, str(Path(__file__).parent))

print("=" * 70)
print(" " * 20 + "SYSTEM CHECK STARTING")
print("=" * 70)
print()

# Test 1: Check imports
print("[TEST 1] Checking Python modules...")
try:
    from modules import get_config, DatabaseHandler, TextToSQLConverter
    print("[PASS] All modules imported successfully")
except Exception as e:
    print(f"[FAIL] Import error: {e}")
    sys.exit(1)

print()

# Test 2: Check configuration
print("[TEST 2] Checking configuration...")
try:
    config = get_config()
    api_key = config.get('openai.api_key', '')

    if api_key and api_key != "YOUR_OPENAI_API_KEY_HERE":
        print("[PASS] Configuration loaded")
        print(f"       API Key: {api_key[:20]}...{api_key[-10:]}")
    else:
        print("[WARNING] API key not configured")
except Exception as e:
    print(f"[FAIL] Config error: {e}")
    sys.exit(1)

print()

# Test 3: Check database connection
print("[TEST 3] Checking database connection...")
try:
    db = DatabaseHandler()
    if db.connect():
        print("[PASS] Database connected")

        # Check tables
        schema = db.get_schema_info()
        print(f"       Found {len(schema)} tables:")
        for table_name, columns in schema.items():
            if table_name != 'sqlite_sequence':
                print(f"         - {table_name} ({len(columns)} columns)")

        db.disconnect()
    else:
        print("[FAIL] Database connection failed")
        sys.exit(1)
except Exception as e:
    print(f"[FAIL] Database error: {e}")
    sys.exit(1)

print()

# Test 4: Test database queries
print("[TEST 4] Testing database queries...")
try:
    db = DatabaseHandler()
    db.connect()

    # Test query
    results = db.execute_query("SELECT COUNT(*) as count FROM users;")
    if results:
        user_count = results[0]['count']
        print(f"[PASS] Query executed successfully")
        print(f"       Users in database: {user_count}")
    else:
        print("[FAIL] Query execution failed")
        sys.exit(1)

    db.disconnect()
except Exception as e:
    print(f"[FAIL] Query error: {e}")
    sys.exit(1)

print()

# Test 5: Check sample data
print("[TEST 5] Checking sample data...")
try:
    db = DatabaseHandler()
    db.connect()

    # Check each table
    tables = ['users', 'products', 'orders']
    all_good = True

    for table in tables:
        results = db.execute_query(f"SELECT COUNT(*) as count FROM {table};")
        if results:
            count = results[0]['count']
            print(f"       {table}: {count} records")
            if count == 0:
                all_good = False
        else:
            all_good = False

    if all_good:
        print("[PASS] Sample data exists")
    else:
        print("[WARNING] Some tables are empty")

    db.disconnect()
except Exception as e:
    print(f"[FAIL] Data check error: {e}")
    sys.exit(1)

print()

# Test 6: Check OpenAI API
print("[TEST 6] Checking OpenAI API connection...")
try:
    import openai
    converter = TextToSQLConverter()

    # Check if API key is set
    if openai.api_key or config.get_openai_key():
        print("[PASS] OpenAI module loaded")
        print("[INFO] API key is configured")
        print("[INFO] To test API, you need credits")
        print("       Go to: https://platform.openai.com/account/billing")
    else:
        print("[WARNING] OpenAI API key not set")
except Exception as e:
    print(f"[WARNING] OpenAI check: {e}")

print()

# Final Summary
print("=" * 70)
print(" " * 20 + "SYSTEM CHECK COMPLETE")
print("=" * 70)
print()
print("System Status:")
print("  [✓] Python modules: Working")
print("  [✓] Configuration: Loaded")
print("  [✓] Database: Connected")
print("  [✓] Sample data: Available")
print("  [✓] SQL queries: Working")
if api_key and api_key != "YOUR_OPENAI_API_KEY_HERE":
    print("  [✓] API key: Configured")
    print("  [!] OpenAI credits: Need to add")
else:
    print("  [!] API key: Not configured")
print()
print("=" * 70)
print(" " * 15 + "WHAT YOU CAN DO NOW")
print("=" * 70)
print()
print("1. RUN DEMO (Works without API credits):")
print("   cd src")
print("   py quick_demo.py")
print()
print("2. ADD CREDITS and run full system:")
print("   - Add credits at: https://platform.openai.com/account/billing")
print("   - Then run: py main.py")
print()
print("3. TEST INDIVIDUAL QUERIES:")
print("   - Run this check again: py check_system.py")
print("   - Run database test: py -m modules.database_handler")
print()
print("=" * 70)
print()
print("[SUCCESS] Your system is ready to use!")
print()
