"""
Complete Voice System Test
Tests all components including voice recognition
"""

import sys
from pathlib import Path

# Add modules to path
sys.path.insert(0, str(Path(__file__).parent))

def test_imports():
    """Test if all required modules can be imported"""
    print("\n" + "=" * 70)
    print(" " * 20 + "TESTING IMPORTS")
    print("=" * 70)

    tests = []

    # Test Python modules
    try:
        import whisper
        print("[OK] OpenAI Whisper imported")
        tests.append(True)
    except ImportError as e:
        print(f"[ERROR] OpenAI Whisper not available: {e}")
        tests.append(False)

    try:
        import sounddevice
        print("[OK] sounddevice imported")
        tests.append(True)
    except ImportError as e:
        print(f"[ERROR] sounddevice not available: {e}")
        tests.append(False)

    try:
        import soundfile
        print("[OK] soundfile imported")
        tests.append(True)
    except ImportError as e:
        print(f"[ERROR] soundfile not available: {e}")
        tests.append(False)

    try:
        from modules import get_config, DatabaseHandler, SPEECH_AVAILABLE
        print(f"[OK] Custom modules imported")
        print(f"[INFO] Speech available: {SPEECH_AVAILABLE}")
        tests.append(True)
    except ImportError as e:
        print(f"[ERROR] Custom modules not available: {e}")
        tests.append(False)

    try:
        from modules.free_text_to_sql import FreeTextToSQLConverter
        print("[OK] FREE AI module imported")
        tests.append(True)
    except ImportError as e:
        print(f"[ERROR] FREE AI module not available: {e}")
        tests.append(False)

    return all(tests)


def test_database():
    """Test database connection and data"""
    print("\n" + "=" * 70)
    print(" " * 20 + "TESTING DATABASE")
    print("=" * 70)

    try:
        from modules import DatabaseHandler

        db = DatabaseHandler()
        if not db.connect():
            print("[ERROR] Database connection failed")
            return False

        print("[OK] Database connected")

        # Test queries
        result = db.execute_query("SELECT COUNT(*) as count FROM users;")
        if result:
            print(f"[OK] Users table: {result[0]['count']} records")

        result = db.execute_query("SELECT COUNT(*) as count FROM products;")
        if result:
            print(f"[OK] Products table: {result[0]['count']} records")

        result = db.execute_query("SELECT COUNT(*) as count FROM orders;")
        if result:
            print(f"[OK] Orders table: {result[0]['count']} records")

        db.disconnect()
        print("[OK] Database test passed")
        return True

    except Exception as e:
        print(f"[ERROR] Database test failed: {e}")
        return False


def test_free_ai():
    """Test FREE AI text-to-SQL conversion"""
    print("\n" + "=" * 70)
    print(" " * 20 + "TESTING FREE AI")
    print("=" * 70)

    try:
        from modules.free_text_to_sql import FreeTextToSQLConverter
        from modules import DatabaseHandler

        converter = FreeTextToSQLConverter()
        db = DatabaseHandler()
        db.connect()
        schema = db.get_schema_info()

        # Test queries
        test_queries = [
            ("Show me all users", "SELECT * FROM users;"),
            ("How many products", "SELECT COUNT(*) as total FROM products;"),
            ("Most expensive product", "SELECT * FROM products ORDER BY price DESC LIMIT 1;"),
        ]

        all_passed = True
        for query, expected_pattern in test_queries:
            sql = converter.convert(query, schema)
            if sql:
                print(f"[OK] '{query}' -> {sql}")
            else:
                print(f"[ERROR] '{query}' -> Failed")
                all_passed = False

        db.disconnect()
        return all_passed

    except Exception as e:
        print(f"[ERROR] FREE AI test failed: {e}")
        return False


def test_voice_recognition():
    """Test voice recognition availability"""
    print("\n" + "=" * 70)
    print(" " * 20 + "TESTING VOICE RECOGNITION")
    print("=" * 70)

    try:
        from modules import SPEECH_AVAILABLE

        if not SPEECH_AVAILABLE:
            print("[ERROR] Speech recognition not available")
            print("[INFO] Install: pip install openai-whisper sounddevice soundfile")
            return False

        print("[OK] Speech recognition is available")

        # Try to initialize speech recognizer
        from modules.speech_recognition import SpeechRecognizer

        print("[INFO] Initializing Whisper model (this may take 30 seconds first time)...")
        recognizer = SpeechRecognizer(model_size='base')

        if recognizer.model is None:
            print("[ERROR] Whisper model failed to load")
            return False

        print("[OK] Whisper model loaded successfully")
        print("[OK] Voice recognition ready to use")

        return True

    except Exception as e:
        print(f"[ERROR] Voice recognition test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_microphone():
    """Test microphone availability"""
    print("\n" + "=" * 70)
    print(" " * 20 + "TESTING MICROPHONE")
    print("=" * 70)

    try:
        import sounddevice as sd

        devices = sd.query_devices()
        print(f"[INFO] Found {len(devices)} audio devices")

        # Find input devices
        input_devices = [d for d in devices if d['max_input_channels'] > 0]

        if not input_devices:
            print("[WARNING] No input devices (microphones) found")
            print("[INFO] Please connect a microphone to use voice features")
            return False

        print(f"[OK] Found {len(input_devices)} input device(s):")
        for i, device in enumerate(input_devices, 1):
            print(f"    {i}. {device['name']}")

        # Get default input device
        default = sd.query_devices(kind='input')
        print(f"[OK] Default microphone: {default['name']}")

        return True

    except Exception as e:
        print(f"[ERROR] Microphone test failed: {e}")
        return False


def test_end_to_end():
    """Test complete workflow without actual recording"""
    print("\n" + "=" * 70)
    print(" " * 20 + "TESTING END-TO-END WORKFLOW")
    print("=" * 70)

    try:
        from modules import DatabaseHandler
        from modules.free_text_to_sql import FreeTextToSQLConverter

        # Initialize components
        print("[1/4] Initializing components...")
        converter = FreeTextToSQLConverter()
        db = DatabaseHandler()
        db.connect()
        schema = db.get_schema_info()
        print("[OK] Components initialized")

        # Convert natural language to SQL
        print("[2/4] Converting natural language to SQL...")
        query = "Show me all users"
        sql = converter.convert(query, schema)
        if not sql:
            print("[ERROR] SQL generation failed")
            return False
        print(f"[OK] Generated: {sql}")

        # Validate SQL
        print("[3/4] Validating SQL...")
        validation = converter.validate_sql(sql)
        if not validation['valid']:
            print(f"[ERROR] Validation failed: {validation['reason']}")
            return False
        print("[OK] SQL validated")

        # Execute query
        print("[4/4] Executing query...")
        results = db.execute_query(sql)
        if not results:
            print("[ERROR] Query execution failed")
            return False
        print(f"[OK] Query executed successfully! Got {len(results)} results")

        # Display first result
        if results:
            print(f"[INFO] First result: {results[0]}")

        db.disconnect()
        return True

    except Exception as e:
        print(f"[ERROR] End-to-end test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests"""
    print("\n" + "=" * 70)
    print(" " * 15 + "VOICE AI SYSTEM - COMPLETE TEST")
    print(" " * 20 + "Checking All Components")
    print("=" * 70)

    results = {}

    # Run tests
    results['imports'] = test_imports()
    results['database'] = test_database()
    results['free_ai'] = test_free_ai()
    results['voice'] = test_voice_recognition()
    results['microphone'] = test_microphone()
    results['end_to_end'] = test_end_to_end()

    # Summary
    print("\n" + "=" * 70)
    print(" " * 20 + "TEST SUMMARY")
    print("=" * 70)

    print(f"\n[{'OK' if results['imports'] else 'FAIL'}] Module Imports")
    print(f"[{'OK' if results['database'] else 'FAIL'}] Database Connection")
    print(f"[{'OK' if results['free_ai'] else 'FAIL'}] FREE AI Text-to-SQL")
    print(f"[{'OK' if results['voice'] else 'FAIL'}] Voice Recognition (Whisper)")
    print(f"[{'OK' if results['microphone'] else 'FAIL'}] Microphone Detection")
    print(f"[{'OK' if results['end_to_end'] else 'FAIL'}] End-to-End Workflow")

    total = sum(results.values())
    percentage = (total / len(results)) * 100

    print("\n" + "=" * 70)
    print(f" " * 15 + f"OVERALL: {total}/{len(results)} tests passed ({percentage:.0f}%)")
    print("=" * 70)

    if all(results.values()):
        print("\n[SUCCESS] All tests passed! Your system is FULLY OPERATIONAL!")
        print("\nYou can now run the application:")
        print("  py main_free.py")
        print("\nThen use:")
        print("  - 'voice' for voice input")
        print("  - 'text' for text input")
        print("  - 'help' for examples")
    else:
        print("\n[WARNING] Some tests failed. Check details above.")

        if not results['voice']:
            print("\n[INFO] Voice recognition not working. You can still use text mode!")
            print("       To enable voice: pip install openai-whisper sounddevice soundfile")

        if not results['microphone']:
            print("\n[INFO] No microphone detected. Voice input will not work.")
            print("       Text mode will work fine!")

    print("\n" + "=" * 70 + "\n")


if __name__ == "__main__":
    main()
