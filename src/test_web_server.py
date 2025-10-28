"""
Simple Web Server Test - Diagnose Issues
"""

print("=" * 60)
print("Testing Web Server Components")
print("=" * 60)
print()

# Test 1: Check Python
print("[1/5] Testing Python...")
import sys
print(f"  ✓ Python version: {sys.version}")
print()

# Test 2: Check Flask
print("[2/5] Testing Flask...")
try:
    import flask
    print(f"  ✓ Flask installed: {flask.__version__}")
except ImportError as e:
    print(f"  ✗ Flask not found: {e}")
    print("  Fix: pip install flask")
    sys.exit(1)
print()

# Test 3: Check Flask-CORS
print("[3/5] Testing Flask-CORS...")
try:
    import flask_cors
    print(f"  ✓ Flask-CORS installed")
except ImportError as e:
    print(f"  ✗ Flask-CORS not found: {e}")
    print("  Fix: pip install flask-cors")
    sys.exit(1)
print()

# Test 4: Check Database
print("[4/5] Testing Database...")
try:
    from modules import DatabaseHandler
    db = DatabaseHandler()
    if db.connect():
        print("  ✓ Database connected")
        db.disconnect()
    else:
        print("  ✗ Database connection failed")
        sys.exit(1)
except Exception as e:
    print(f"  ✗ Database error: {e}")
    sys.exit(1)
print()

# Test 5: Check FREE AI
print("[5/5] Testing FREE AI...")
try:
    from modules.free_text_to_sql import FreeTextToSQLConverter
    converter = FreeTextToSQLConverter()
    print("  ✓ FREE AI initialized")
except Exception as e:
    print(f"  ✗ FREE AI error: {e}")
    sys.exit(1)
print()

print("=" * 60)
print("All Tests Passed! ✓")
print("=" * 60)
print()
print("Now starting a simple test server...")
print()

# Start simple test server
from flask import Flask

app = Flask(__name__)

@app.route('/')
def home():
    return """
    <html>
    <head>
        <title>Test Server Working!</title>
        <style>
            body {
                font-family: Arial;
                text-align: center;
                padding: 50px;
                background: #0f172a;
                color: white;
            }
            h1 { color: #6366f1; }
            .success {
                background: #10b981;
                padding: 20px;
                border-radius: 10px;
                display: inline-block;
                margin: 20px;
            }
        </style>
    </head>
    <body>
        <h1>✓ Web Server is Working!</h1>
        <div class="success">
            <h2>SUCCESS!</h2>
            <p>If you can see this page, your web server is running correctly!</p>
        </div>
        <p>Close this window and start the main application with:</p>
        <code style="background: #1e293b; padding: 10px; display: inline-block; border-radius: 5px;">
            py web_app.py
        </code>
    </body>
    </html>
    """

print("=" * 60)
print("TEST SERVER STARTING")
print("=" * 60)
print()
print("Open your browser and go to:")
print()
print("    http://localhost:5000")
print()
print("You should see a SUCCESS message!")
print()
print("Press Ctrl+C to stop this test server")
print("=" * 60)
print()

try:
    app.run(host='127.0.0.1', port=5000, debug=False)
except Exception as e:
    print(f"\n✗ Server failed to start: {e}")
    print("\nCommon issues:")
    print("  1. Port 5000 already in use")
    print("  2. Firewall blocking the port")
    print("  3. Another application using the port")
    print("\nTry closing other programs and run again.")
