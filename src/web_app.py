"""
Voice-Driven AI System - Web Application
Modern Web UI with Flask Backend
"""

from flask import Flask, render_template, request, jsonify, redirect
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from dotenv import load_dotenv
from datetime import datetime
import sys
import os
import tempfile
from pathlib import Path

# Load environment variables
load_dotenv()

# Add modules to path
sys.path.insert(0, str(Path(__file__).parent))

# Add parent directory to path for config
parent_path = Path(__file__).parent.parent
sys.path.insert(0, str(parent_path))

from modules import DatabaseHandler, SPEECH_AVAILABLE
from modules.free_text_to_sql import FreeTextToSQLConverter
from modules.models import UserModel, QueryHistoryModel, SavedQueryModel
from modules.auth import (
    create_access_token, get_current_user, login_required,
    admin_required, optional_auth
)
from modules.connection_manager import (
    UserDatabaseConnection, DynamicDatabaseHandler
)
from modules.query_templates import QueryTemplates
from modules.dashboard_manager import DashboardManager
from modules.scheduled_queries import ScheduledQueryManager
from modules.export_manager import ExportManager
from modules.collaboration import CollaborationManager
from modules.subscriptions import SubscriptionManager, SUBSCRIPTION_PLANS

# Import configuration
try:
    from config import get_config
    config = get_config()
    USE_CONFIG = True
except ImportError:
    # Fallback if config.py not available
    USE_CONFIG = False
    config = None

# Try to import speech recognizer
if SPEECH_AVAILABLE:
    from modules.speech_recognition import SpeechRecognizer
    try:
        # Use 'tiny' model for faster transcription (3-5x faster than 'base')
        speech_recognizer = SpeechRecognizer(model_size='tiny')
        VOICE_ENABLED = speech_recognizer.model is not None
    except Exception as e:
        print(f"[WARNING] Could not initialize speech recognizer: {e}")
        VOICE_ENABLED = False
else:
    speech_recognizer = None
    VOICE_ENABLED = False

# Initialize Flask app
app = Flask(__name__)

# Apply configuration
if USE_CONFIG:
    app.config.from_object(config)
    # Apply CORS with configured origins
    CORS(app, origins=config.CORS_ORIGINS)
else:
    # Fallback configuration
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')
    CORS(app)

# Initialize rate limiter
if USE_CONFIG and config.RATE_LIMIT_ENABLED:
    limiter = Limiter(
        app=app,
        key_func=get_remote_address,
        default_limits=[config.RATE_LIMIT_DEFAULT],
        storage_uri="memory://"
    )
else:
    limiter = None

# Initialize components
converter = FreeTextToSQLConverter()
db_handler = DatabaseHandler()

# Initialize authentication models
# Use parent directory database (project root)
DB_PATH = '../data/database.db'
user_model = UserModel(DB_PATH)
query_history_model = QueryHistoryModel(DB_PATH)
saved_query_model = SavedQueryModel(DB_PATH)

# Initialize connection manager
connection_manager = UserDatabaseConnection()

# Initialize query templates
query_templates = QueryTemplates()

# Initialize dashboard manager
dashboard_manager = DashboardManager()

# Initialize scheduled query manager
schedule_manager = ScheduledQueryManager()

# Initialize export manager
export_manager = ExportManager()

# Initialize collaboration manager
collaboration_manager = CollaborationManager()

# Initialize subscription manager
subscription_manager = SubscriptionManager(DB_PATH)

# Connect to database on startup
db_handler.connect()
schema = db_handler.get_schema_info()

print("\n" + "=" * 60)
print(" " * 15 + "Voice AI System - Web Server")
print("=" * 60)
print("\n[OK] FREE AI initialized")
print(f"[OK] Database connected - {len(schema)} tables loaded")
if VOICE_ENABLED:
    print("[OK] Voice recognition enabled (Whisper ready)")
else:
    print("[WARNING] Voice recognition disabled (Whisper not available)")
print("[OK] Web server ready!")
print("\nAccess the application at: http://localhost:5000")
print("=" * 60 + "\n")


@app.route('/')
def index():
    """Serve the landing page"""
    return render_template('landing.html')


@app.route('/auth')
def auth():
    """Serve the authentication page"""
    return render_template('auth.html')


@app.route('/dashboard')
def dashboard():
    """Serve the main dashboard (authentication handled client-side)"""
    return render_template('dashboard.html')


@app.route('/pricing')
def pricing():
    """Serve the pricing page"""
    return render_template('pricing.html',
                           plans=SUBSCRIPTION_PLANS,
                           stripe_publishable_key=os.environ.get('STRIPE_PUBLISHABLE_KEY', ''))


@app.route('/privacy')
def privacy():
    """Serve the privacy policy page"""
    return render_template('privacy.html')


@app.route('/terms')
def terms():
    """Serve the terms of service page"""
    return render_template('terms.html')


# ============================================================================
# AUTHENTICATION ENDPOINTS
# ============================================================================

@app.route('/api/auth/register', methods=['POST'])
def register():
    """Register a new user"""
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '').strip()
        full_name_raw = data.get('full_name', '')
        full_name = full_name_raw.strip() if full_name_raw else ''

        # Validation
        if not username or not email or not password:
            return jsonify({
                'success': False,
                'error': 'Username, email, and password are required'
            }), 400

        if len(password) < 6:
            return jsonify({
                'success': False,
                'error': 'Password must be at least 6 characters'
            }), 400

        # Create user
        user_id = user_model.create_user(
            username=username,
            email=email,
            password=password,
            full_name=full_name if full_name else None
        )

        if not user_id:
            return jsonify({
                'success': False,
                'error': 'Username or email already exists'
            }), 409

        # Create token
        token = create_access_token(user_id, username, 'user')

        return jsonify({
            'success': True,
            'message': 'User registered successfully',
            'user': {
                'id': user_id,
                'username': username,
                'email': email,
                'full_name': full_name
            },
            'token': token
        }), 201

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/auth/login', methods=['POST'])
@limiter.limit(config.RATE_LIMIT_LOGIN if USE_CONFIG and limiter else "5 per minute")
def login():
    """Login user"""
    try:
        data = request.get_json()
        # Accept both 'username' and 'email' fields for login
        username = data.get('username', data.get('email', '')).strip()
        password = data.get('password', '').strip()

        print(f"[LOGIN ATTEMPT] Username/Email: {username}")

        if not username or not password:
            return jsonify({
                'success': False,
                'error': 'Username/Email and password are required'
            }), 400

        # Authenticate (will try both username and email)
        user = user_model.authenticate_user(username, password)

        if not user:
            print(f"[LOGIN FAILED] Invalid credentials for: {username}")
            return jsonify({
                'success': False,
                'error': 'Invalid username or password'
            }), 401

        print(f"[LOGIN SUCCESS] User {user['username']} logged in")

        # Create token
        token = create_access_token(user['id'], user['username'], user['role'])

        return jsonify({
            'success': True,
            'message': 'Login successful',
            'user': user,
            'token': token
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/auth/me', methods=['GET'])
@login_required
def get_me():
    """Get current user info"""
    try:
        user = get_current_user()
        user_info = user_model.get_user_by_id(user['user_id'])

        if not user_info:
            return jsonify({
                'success': False,
                'error': 'User not found'
            }), 404

        return jsonify({
            'success': True,
            'user': user_info
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/auth/logout', methods=['POST'])
@login_required
def logout():
    """Logout user"""
    try:
        # In a stateless JWT system, logout is handled client-side by deleting the token
        # For stateful sessions, you would invalidate the session here
        return jsonify({
            'success': True,
            'message': 'Logout successful'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# ============================================================================
# QUERY HISTORY ENDPOINTS
# ============================================================================

@app.route('/api/history', methods=['GET'])
@login_required
def get_history():
    """Get user's query history"""
    try:
        user = get_current_user()
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)

        history = query_history_model.get_user_history(user['user_id'], limit, offset)

        return jsonify({
            'success': True,
            'history': history,
            'count': len(history)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/history/search', methods=['GET'])
@login_required
def search_history():
    """Search user's query history"""
    try:
        user = get_current_user()
        search_term = request.args.get('q', '').strip()

        if not search_term:
            return jsonify({
                'success': False,
                'error': 'Search term is required'
            }), 400

        results = query_history_model.search_history(user['user_id'], search_term)

        return jsonify({
            'success': True,
            'results': results,
            'count': len(results)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# ============================================================================
# SAVED QUERIES ENDPOINTS
# ============================================================================

@app.route('/api/saved', methods=['GET'])
@login_required
def get_saved_queries():
    """Get user's saved queries"""
    try:
        user = get_current_user()
        folder = request.args.get('folder', None)

        queries = saved_query_model.get_user_saved_queries(user['user_id'], folder)

        return jsonify({
            'success': True,
            'queries': queries,
            'count': len(queries)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/saved', methods=['POST'])
@login_required
def save_query():
    """Save a query"""
    try:
        user = get_current_user()
        data = request.get_json()

        name_raw = data.get('name', '')
        name = name_raw.strip() if name_raw else ''

        natural_query_raw = data.get('natural_query', '')
        natural_query = natural_query_raw.strip() if natural_query_raw else ''

        sql_query_raw = data.get('sql_query', '')
        sql_query = sql_query_raw.strip() if sql_query_raw else ''

        description_raw = data.get('description', '')
        description = description_raw.strip() if description_raw else ''

        folder_raw = data.get('folder', 'default')
        folder = folder_raw.strip() if folder_raw else 'default'

        tags_raw = data.get('tags', '')
        tags = tags_raw.strip() if tags_raw else ''

        is_favorite = data.get('is_favorite', False)

        if not name or not natural_query or not sql_query:
            return jsonify({
                'success': False,
                'error': 'Name, natural_query, and sql_query are required'
            }), 400

        query_id = saved_query_model.save_query(
            user_id=user['user_id'],
            name=name,
            natural_query=natural_query,
            sql_query=sql_query,
            description=description if description else None,
            folder=folder,
            tags=tags if tags else None,
            is_favorite=is_favorite
        )

        if not query_id:
            return jsonify({
                'success': False,
                'error': 'Failed to save query'
            }), 500

        return jsonify({
            'success': True,
            'message': 'Query saved successfully',
            'query_id': query_id
        }), 201

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/saved/favorites', methods=['GET'])
@login_required
def get_favorites():
    """Get user's favorite queries"""
    try:
        user = get_current_user()
        favorites = saved_query_model.get_favorites(user['user_id'])

        return jsonify({
            'success': True,
            'favorites': favorites,
            'count': len(favorites)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/saved/<int:query_id>/favorite', methods=['PUT'])
@login_required
def toggle_favorite(query_id):
    """Toggle favorite status of a query"""
    try:
        user = get_current_user()
        success = saved_query_model.toggle_favorite(query_id, user['user_id'])

        if not success:
            return jsonify({
                'success': False,
                'error': 'Failed to toggle favorite'
            }), 500

        return jsonify({
            'success': True,
            'message': 'Favorite status updated'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/saved/<int:query_id>', methods=['DELETE'])
@login_required
def delete_saved_query(query_id):
    """Delete a saved query"""
    try:
        user = get_current_user()
        success = saved_query_model.delete_query(query_id, user['user_id'])

        if not success:
            return jsonify({
                'success': False,
                'error': 'Failed to delete query'
            }), 500

        return jsonify({
            'success': True,
            'message': 'Query deleted successfully'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# ============================================================================
# DATABASE CONNECTION MANAGEMENT ENDPOINTS
# ============================================================================

@app.route('/api/connections', methods=['GET'])
@login_required
def get_connections():
    """Get user's database connections"""
    try:
        user = get_current_user()
        connections = connection_manager.get_user_connections(user['user_id'])

        return jsonify({
            'success': True,
            'connections': connections,
            'count': len(connections)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/connections', methods=['POST'])
@login_required
def add_connection():
    """Add a new database connection"""
    try:
        user = get_current_user()
        data = request.get_json()

        connection_name_raw = data.get('connection_name', '')
        connection_name = connection_name_raw.strip() if connection_name_raw else ''

        db_type_raw = data.get('db_type', '')
        db_type = db_type_raw.strip() if db_type_raw else ''

        host_raw = data.get('host')
        host = host_raw.strip() if host_raw else None

        # Handle port - convert empty string to None
        port_raw = data.get('port')
        if port_raw == '' or port_raw is None:
            port = None
        else:
            try:
                port = int(port_raw)
            except (ValueError, TypeError):
                port = None

        database_name_raw = data.get('database_name', '')
        database_name = database_name_raw.strip() if database_name_raw else ''

        username_raw = data.get('username')
        username = username_raw.strip() if username_raw else None

        password_raw = data.get('password')
        password = password_raw.strip() if password_raw else None

        is_default = data.get('is_default', False)

        # Validation
        if not connection_name or not db_type:
            return jsonify({
                'success': False,
                'error': 'Connection name and database type are required'
            }), 400

        if db_type not in ['sqlite', 'mysql', 'postgresql']:
            return jsonify({
                'success': False,
                'error': 'Invalid database type'
            }), 400

        # Add connection
        connection_id = connection_manager.add_connection(
            user_id=user['user_id'],
            connection_name=connection_name,
            db_type=db_type,
            host=host,
            port=port,
            database_name=database_name,
            username=username,
            password=password,
            is_default=is_default
        )

        if not connection_id:
            return jsonify({
                'success': False,
                'error': 'Failed to add connection. Connection name may already exist.'
            }), 409

        return jsonify({
            'success': True,
            'message': 'Connection added successfully',
            'connection_id': connection_id
        }), 201

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/connections/<int:connection_id>', methods=['GET'])
@login_required
def get_connection(connection_id):
    """Get connection details"""
    try:
        user = get_current_user()
        connection = connection_manager.get_connection_by_id(connection_id, user['user_id'])

        if not connection:
            return jsonify({
                'success': False,
                'error': 'Connection not found'
            }), 404

        # Don't send password back to client
        connection.pop('password', None)

        return jsonify({
            'success': True,
            'connection': connection
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/connections/<int:connection_id>', methods=['PUT'])
@login_required
def update_connection(connection_id):
    """Update a database connection"""
    try:
        user = get_current_user()
        data = request.get_json()

        # Extract connection details
        connection_name = data.get('connection_name')
        db_type = data.get('db_type')
        host = data.get('host')
        port = data.get('port')
        database_name = data.get('database_name')
        username = data.get('username')
        password = data.get('password')
        is_default = data.get('is_default', False)

        # Validate required fields
        if not connection_name:
            return jsonify({
                'success': False,
                'error': 'Connection name is required'
            }), 400

        if not db_type:
            return jsonify({
                'success': False,
                'error': 'Database type is required'
            }), 400

        # Update connection
        success = connection_manager.update_connection(
            connection_id=connection_id,
            user_id=user['user_id'],
            connection_name=connection_name,
            db_type=db_type,
            host=host,
            port=int(port) if port else None,
            database_name=database_name,
            username=username,
            password=password,
            is_default=is_default
        )

        if success:
            return jsonify({
                'success': True,
                'message': 'Connection updated successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to update connection'
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/connections/<int:connection_id>/test', methods=['POST'])
@login_required
def test_connection(connection_id):
    """Test a database connection"""
    try:
        user = get_current_user()
        connection_config = connection_manager.get_connection_by_id(connection_id, user['user_id'])

        if not connection_config:
            return jsonify({
                'success': False,
                'error': 'Connection not found'
            }), 404

        # Test the connection
        result = connection_manager.test_connection(connection_config)

        if result['success']:
            # Update last_tested timestamp
            connection_manager.update_last_tested(connection_id, user['user_id'])

        return jsonify(result)

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/connections/test', methods=['POST'])
@login_required
def test_new_connection():
    """Test a connection before saving (doesn't require connection_id)"""
    try:
        data = request.get_json()

        connection_config = {
            'db_type': data.get('db_type'),
            'host': data.get('host'),
            'port': data.get('port'),
            'database_name': data.get('database_name'),
            'username': data.get('username'),
            'password': data.get('password')
        }

        result = connection_manager.test_connection(connection_config)
        return jsonify(result)

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/connections/<int:connection_id>/default', methods=['PUT'])
@login_required
def set_default_connection(connection_id):
    """Set connection as default"""
    try:
        user = get_current_user()
        success = connection_manager.set_default_connection(connection_id, user['user_id'])

        if not success:
            return jsonify({
                'success': False,
                'error': 'Failed to set default connection'
            }), 500

        return jsonify({
            'success': True,
            'message': 'Default connection updated'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/connections/<int:connection_id>', methods=['DELETE'])
@login_required
def delete_connection(connection_id):
    """Delete a database connection"""
    try:
        user = get_current_user()
        success = connection_manager.delete_connection(connection_id, user['user_id'])

        if not success:
            return jsonify({
                'success': False,
                'error': 'Failed to delete connection'
            }), 500

        return jsonify({
            'success': True,
            'message': 'Connection deleted successfully'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/connections/<int:connection_id>/schema', methods=['GET'])
@login_required
def get_connection_schema(connection_id):
    """Get schema for a specific connection"""
    try:
        user = get_current_user()
        connection_config = connection_manager.get_connection_by_id(connection_id, user['user_id'])

        if not connection_config:
            return jsonify({
                'success': False,
                'error': 'Connection not found'
            }), 404

        # Create dynamic handler and get schema
        handler = DynamicDatabaseHandler(connection_config)
        schema = handler.get_schema_info()
        handler.disconnect()

        return jsonify({
            'success': True,
            'schema': schema,
            'connection_name': connection_config['connection_name']
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def parse_sql_error(error_message: str, sql: str) -> str:
    """
    Parse SQL error messages and return user-friendly messages in plain language

    Args:
        error_message: The raw error message from the database
        sql: The SQL query that failed

    Returns:
        User-friendly error message without technical jargon
    """
    import re
    error_lower = error_message.lower()

    # Table not found errors - data source doesn't exist
    if 'no such table' in error_lower or ('table' in error_lower and ('not found' in error_lower or 'does not exist' in error_lower or "doesn't exist" in error_lower)):
        match = re.search(r'no such table:\s*(\w+)', error_lower)
        if match:
            table_name = match.group(1)
            return f"Sorry, I couldn't find any '{table_name}' data in your database. Please try asking about different information."
        return "The information you're looking for doesn't exist in the database. Please try asking about something else."

    # Column not found errors - specific field doesn't exist
    if 'no such column' in error_lower or ('column' in error_lower and ('not found' in error_lower or 'does not exist' in error_lower or "doesn't exist" in error_lower or 'unknown' in error_lower)):
        match = re.search(r'no such column:\s*(\w+\.\w+|\w+)', error_lower)
        if match:
            column_name = match.group(1)
            # Remove table prefix for cleaner message
            clean_name = column_name.split('.')[-1] if '.' in column_name else column_name
            return f"The '{clean_name}' field you're asking about doesn't exist. Please try asking for a different detail."
        return "Some details you're asking for aren't available. Please rephrase your question with different information."

    # Syntax errors - couldn't understand the request
    if 'syntax error' in error_lower or 'near' in error_lower:
        return "I couldn't understand your request. Could you please rephrase it in a simpler way?"

    # Ambiguous column errors - multiple possible meanings
    if 'ambiguous' in error_lower:
        return "Your question is a bit unclear. Please be more specific about what information you want."

    # Foreign key/constraint errors - data relationships
    if 'foreign key' in error_lower or 'constraint' in error_lower:
        return "This action can't be completed because it would affect related data. Please check your request."

    # Permission errors
    if 'permission' in error_lower or 'access denied' in error_lower:
        return "You don't have permission to access this information. Please contact your administrator."

    # Data type errors
    if 'datatype' in error_lower or 'type mismatch' in error_lower:
        return "The data format doesn't match what's expected. Please check your input values."

    # Generic error - keep it simple and actionable
    return "Something went wrong while processing your request. Please try rephrasing your question or contact support if the problem continues."


# ============================================================================
# QUERY GENERATION AND EXECUTION ENDPOINTS
# ============================================================================

@app.route('/api/query/generate', methods=['POST'])
@login_required
def generate_sql_query():
    """Generate SQL from natural language using AI (does not execute)"""
    try:
        user = get_current_user()
        data = request.get_json()

        natural_query = data.get('query', '').strip()
        connection_id = data.get('connection_id', None)

        if not natural_query:
            return jsonify({
                'success': False,
                'error': 'Please enter a query'
            }), 400

        print(f"[DEBUG] Generate SQL request: connection_id={connection_id}, user={user['user_id']}")
        print(f"[DEBUG] Natural language query received: '{natural_query}'")

        # Determine which database schema to use
        query_schema = schema  # Default schema
        connection_name = "Default Database"

        if connection_id:
            print(f"[DEBUG] Generating SQL for user connection: {connection_id}")
            # Use user-specific connection
            connection_config = connection_manager.get_connection_by_id(connection_id, user['user_id'])

            if not connection_config:
                return jsonify({
                    'success': False,
                    'error': 'Connection not found'
                }), 404

            # Create dynamic handler to get schema
            handler = DynamicDatabaseHandler(connection_config)
            if not handler.connect():
                return jsonify({
                    'success': False,
                    'error': 'Failed to connect to database'
                }), 500

            # Get schema for this connection
            query_schema = handler.get_schema_info()
            connection_name = connection_config['connection_name']
            handler.disconnect()
            print(f"[DEBUG] Using schema from: {connection_name} ({connection_config['db_type']})")
        else:
            # Try to use user's default connection if they have one
            default_conn = connection_manager.get_default_connection(user['user_id'])
            if default_conn:
                print(f"[DEBUG] Using user's default connection: {default_conn['connection_name']}")
                handler = DynamicDatabaseHandler(default_conn)
                if handler.connect():
                    query_schema = handler.get_schema_info()
                    connection_name = default_conn['connection_name']
                    handler.disconnect()
            else:
                print(f"[DEBUG] Using system default database schema")

        # Convert to SQL using FREE AI with appropriate schema
        sql = converter.convert(natural_query, query_schema)

        if not sql:
            return jsonify({
                'success': False,
                'error': 'Could not convert query to SQL. Try rephrasing.',
                'suggestions': [
                    'Show me all records from the main table',
                    'How many rows are in the table?',
                    'Get the top 10 records',
                    'Find records where a specific condition is met'
                ]
            }), 400

        # Validate SQL
        validation = converter.validate_sql(sql)
        if not validation['valid']:
            return jsonify({
                'success': False,
                'error': f"Generated SQL is invalid: {validation['reason']}"
            }), 400

        # Create response with no-cache headers to prevent browser caching
        response = jsonify({
            'success': True,
            'sql': sql,
            'query': natural_query,
            'connection_name': connection_name,
            'connection_id': connection_id
        })

        # Add headers to prevent caching
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, private, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'

        return response

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/query', methods=['POST'])
@optional_auth
def process_query():
    """Process natural language query and return results (supports user-specific connections)"""
    import time

    try:
        data = request.get_json()
        query = data.get('query', '').strip()
        connection_id = data.get('connection_id', None)  # NEW: Support user connections

        if not query:
            return jsonify({
                'success': False,
                'error': 'Please enter a query'
            })

        # Get current user
        user = get_current_user()

        # Check usage limits for authenticated users
        if user:
            limit_check = subscription_manager.check_usage_limit(
                user_id=user['user_id'],
                usage_type='queries'
            )

            if not limit_check['allowed']:
                return jsonify({
                    'success': False,
                    'error': limit_check['reason'],
                    'upgrade_required': True,
                    'current_plan': subscription_manager.get_user_subscription(user['user_id'])['plan'],
                    'limit_info': {
                        'limit': limit_check.get('limit'),
                        'used': limit_check.get('used')
                    }
                }), 403

        print(f"[DEBUG] Query request: connection_id={connection_id}, user={user['user_id'] if user else None}")

        # Determine which database connection to use
        query_schema = schema  # Default schema
        query_handler = db_handler  # Default handler
        handler_to_close = None

        if user and connection_id:
            print(f"[DEBUG] Using user connection: {connection_id}")
            # Use user-specific connection
            connection_config = connection_manager.get_connection_by_id(connection_id, user['user_id'])

            if not connection_config:
                return jsonify({
                    'success': False,
                    'error': 'Connection not found'
                }), 404

            # Create dynamic handler for this connection
            query_handler = DynamicDatabaseHandler(connection_config)
            if not query_handler.connect():
                return jsonify({
                    'success': False,
                    'error': 'Failed to connect to database'
                }), 500

            # Get schema for this connection
            query_schema = query_handler.get_schema_info()
            handler_to_close = query_handler
            print(f"[DEBUG] Connected to user database: {connection_config['connection_name']} ({connection_config['db_type']})")

        elif user:
            # Try to use user's default connection if they have one
            default_conn = connection_manager.get_default_connection(user['user_id'])
            if default_conn:
                print(f"[DEBUG] Using user's default connection: {default_conn['connection_name']}")
                query_handler = DynamicDatabaseHandler(default_conn)
                if query_handler.connect():
                    query_schema = query_handler.get_schema_info()
                    handler_to_close = query_handler
            else:
                print(f"[DEBUG] Using system default database (SQLite)")
        else:
            print(f"[DEBUG] Using system default database (SQLite) - no user")

        # Start timing
        start_time = time.time()

        # Check if query is already SQL (starts with SELECT, INSERT, UPDATE, DELETE, etc.)
        query_upper = query.upper().strip()
        is_sql = any(query_upper.startswith(keyword) for keyword in
                     ['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'CREATE', 'DROP', 'ALTER', 'WITH'])

        if is_sql:
            # Query is already SQL, use it directly
            print(f"[DEBUG] Query is already SQL, using directly")
            sql = query
        else:
            # Convert to SQL using FREE AI with appropriate schema
            print(f"[FREE AI] Converting: '{query}'")
            sql = converter.convert(query, query_schema)

        if not sql:
            # Track failed query for authenticated users
            if user:
                query_history_model.add_query(
                    user_id=user['user_id'],
                    natural_query=query,
                    sql_query='',
                    status='error',
                    error_message='Could not convert query to SQL'
                )

            # Close handler if needed
            if handler_to_close:
                handler_to_close.disconnect()

            return jsonify({
                'success': False,
                'error': 'Could not convert query to SQL. Try rephrasing.',
                'suggestions': [
                    'Show me all users',
                    'How many products do we have?',
                    'What is the most expensive product?',
                    'Find products with price greater than 100'
                ]
            })

        # Validate SQL
        validation = converter.validate_sql(sql)
        if not validation['valid']:
            # Track failed query for authenticated users
            if user:
                query_history_model.add_query(
                    user_id=user['user_id'],
                    natural_query=query,
                    sql_query=sql,
                    status='error',
                    error_message=f"Validation failed: {validation['reason']}"
                )

            # Close handler if needed
            if handler_to_close:
                handler_to_close.disconnect()

            return jsonify({
                'success': False,
                'error': f"SQL validation failed: {validation['reason']}"
            })

        # Execute query on appropriate handler
        print(f"[DEBUG] Executing SQL: {sql}")
        execution_error = None
        try:
            results = query_handler.execute_query(sql)
            print(f"[DEBUG] Query results: {len(results) if results else 'None'} rows")
        except Exception as exec_error:
            print(f"[ERROR] Query execution error: {str(exec_error)}")
            execution_error = str(exec_error)
            results = None

        # Calculate execution time
        execution_time = time.time() - start_time

        if results is None:
            # Convert technical error to user-friendly message
            user_friendly_error = parse_sql_error(execution_error, sql) if execution_error else 'Something went wrong while processing your request. Please try again.'

            error_msg = f'Query execution failed. SQL: {sql[:100]}...'
            print(f"[ERROR] {error_msg}")
            print(f"[ERROR] Raw error: {execution_error}")
            print(f"[ERROR] User-friendly message: {user_friendly_error}")

            # Track failed query for authenticated users
            if user:
                query_history_model.add_query(
                    user_id=user['user_id'],
                    natural_query=query,
                    sql_query=sql,
                    execution_time=execution_time,
                    status='error',
                    error_message=user_friendly_error
                )

            # Close handler if needed
            if handler_to_close:
                handler_to_close.disconnect()

            return jsonify({
                'success': False,
                'error': user_friendly_error
            })

        # Track successful query for authenticated users
        if user:
            query_history_model.add_query(
                user_id=user['user_id'],
                natural_query=query,
                sql_query=sql,
                execution_time=execution_time,
                result_count=len(results) if results else 0,
                status='success'
            )

            # Increment usage counter
            subscription_manager.increment_usage(user['user_id'], 'queries')

        # Close handler if needed
        if handler_to_close:
            handler_to_close.disconnect()

        # Format results
        return jsonify({
            'success': True,
            'query': query,
            'sql': sql,
            'results': results,
            'count': len(results) if results else 0,
            'execution_time': round(execution_time, 3),
            'connection_id': connection_id  # Return which connection was used
        })

    except Exception as e:
        # Track error for authenticated users
        user = get_current_user()
        if user:
            query_history_model.add_query(
                user_id=user['user_id'],
                natural_query=query if 'query' in locals() else '',
                sql_query=sql if 'sql' in locals() else '',
                status='error',
                error_message=str(e)
            )

        # Close handler if needed
        if 'handler_to_close' in locals() and handler_to_close:
            handler_to_close.disconnect()

        return jsonify({
            'success': False,
            'error': str(e)
        })


@app.route('/api/schema', methods=['GET'])
def get_schema():
    """Get database schema information"""
    try:
        return jsonify({
            'success': True,
            'schema': schema
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })


@app.route('/api/examples', methods=['GET'])
def get_examples():
    """Get example queries"""
    examples = {
        'basic': [
            'Show me all users',
            'List all products',
            'Display all orders',
            'Get all products'
        ],
        'count': [
            'How many users do we have?',
            'How many products are there?',
            'Count all orders',
            'Total number of products'
        ],
        'filter': [
            'Find products with price greater than 100',
            'Show products with price less than 50',
            'Products where price > 100'
        ],
        'sort': [
            'Show products ordered by price',
            'Get top 5 products',
            'Top 3 users'
        ],
        'aggregate': [
            'What is the most expensive product?',
            'What is the cheapest product?',
            'Average price of products',
            'Total price of all products'
        ]
    }

    return jsonify({
        'success': True,
        'examples': examples
    })


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get database statistics"""
    try:
        stats = {}

        # Get counts for each table
        for table_name in schema.keys():
            if table_name == 'sqlite_sequence':
                continue
            result = db_handler.execute_query(f"SELECT COUNT(*) as count FROM {table_name};")
            if result:
                stats[table_name] = result[0]['count']

        return jsonify({
            'success': True,
            'stats': stats
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })


@app.route('/api/transcribe', methods=['POST'])
def transcribe_audio():
    """Transcribe audio using Whisper"""
    print(f"[DEBUG] /api/transcribe endpoint called")
    print(f"[DEBUG] VOICE_ENABLED: {VOICE_ENABLED}")

    if not VOICE_ENABLED:
        print("[ERROR] Voice recognition not available")
        return jsonify({
            'success': False,
            'error': 'Voice recognition not available. Please install Whisper: pip install openai-whisper'
        })

    try:
        # Check if audio file is in request
        print(f"[DEBUG] request.files: {request.files}")
        if 'audio' not in request.files:
            print("[ERROR] No audio file in request")
            return jsonify({
                'success': False,
                'error': 'No audio file provided'
            })

        audio_file = request.files['audio']
        print(f"[DEBUG] Audio file: {audio_file.filename}, size: {audio_file.content_length}")

        if audio_file.filename == '':
            print("[ERROR] Empty filename")
            return jsonify({
                'success': False,
                'error': 'No audio file selected'
            })

        # Save audio to temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_file:
            audio_file.save(temp_file.name)
            temp_path = temp_file.name
            print(f"[DEBUG] Audio saved to: {temp_path}")

        try:
            # Check file size
            file_size = os.path.getsize(temp_path)
            print(f"[DEBUG] File size: {file_size} bytes")

            if file_size == 0:
                print("[ERROR] Audio file is empty")
                os.unlink(temp_path)
                return jsonify({
                    'success': False,
                    'error': 'Audio file is empty. Please record some audio.'
                })

            # Transcribe audio using Whisper
            print(f"[INFO] Transcribing audio from browser...")
            transcribed_text = speech_recognizer.transcribe_file(temp_path)
            print(f"[DEBUG] Raw transcription result: {repr(transcribed_text)}")

            # Clean up temp file
            os.unlink(temp_path)

            if transcribed_text:
                print(f"[INFO] Transcription: '{transcribed_text}'")
                return jsonify({
                    'success': True,
                    'text': transcribed_text
                })
            else:
                print("[ERROR] Transcription returned empty result")
                return jsonify({
                    'success': False,
                    'error': 'Could not transcribe audio. Please try again.'
                })

        except Exception as e:
            # Clean up temp file on error
            print(f"[ERROR] Error during transcription: {e}")
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            raise e

    except Exception as e:
        print(f"[ERROR] Transcription error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f'Transcription error: {str(e)}'
        })


# ============================================================================
# QUERY TEMPLATES ENDPOINTS
# ============================================================================

@app.route('/api/templates', methods=['GET'])
@optional_auth
def get_templates():
    """Get all query templates"""
    try:
        category = request.args.get('category')
        user_id = request.user_id if hasattr(request, 'user_id') else None

        # Get predefined templates
        if category:
            templates = query_templates.get_all_templates(category=category)
        else:
            templates = query_templates.get_all_templates()

        # If user is logged in, also get their custom templates
        custom_templates = []
        if user_id:
            custom_templates = query_templates.get_user_templates(user_id)

        return jsonify({
            'success': True,
            'templates': templates,
            'custom_templates': custom_templates,
            'total': len(templates) + len(custom_templates)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/templates/categories', methods=['GET'])
def get_template_categories():
    """Get all template categories"""
    try:
        categories = query_templates.get_categories()

        return jsonify({
            'success': True,
            'categories': categories
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/templates/search', methods=['GET'])
@optional_auth
def search_templates():
    """Search templates by keyword"""
    try:
        query = request.args.get('q', '')

        if not query:
            return jsonify({
                'success': False,
                'error': 'Search query is required'
            }), 400

        results = query_templates.search_templates(query)

        return jsonify({
            'success': True,
            'results': results,
            'count': len(results)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/templates/<template_id>', methods=['GET'])
def get_template_by_id(template_id):
    """Get a specific template by ID"""
    try:
        template = query_templates.get_template_by_id(template_id)

        if not template:
            return jsonify({
                'success': False,
                'error': 'Template not found'
            }), 404

        # Increment usage counter
        query_templates.increment_usage(template_id)

        return jsonify({
            'success': True,
            'template': template
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/templates/custom', methods=['POST'])
@login_required
def save_custom_template():
    """Save a custom user template"""
    try:
        data = request.get_json()
        user_id = request.user_id

        # Validate required fields
        required_fields = ['name', 'natural_query', 'sql_template']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    'success': False,
                    'error': f'Missing required field: {field}'
                }), 400

        # Save template
        success = query_templates.save_custom_template(user_id, data)

        if success:
            return jsonify({
                'success': True,
                'message': 'Template saved successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to save template'
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/templates/popular', methods=['GET'])
def get_popular_templates():
    """Get most used templates"""
    try:
        limit = int(request.args.get('limit', 10))
        templates = query_templates.get_popular_templates(limit=limit)

        return jsonify({
            'success': True,
            'templates': templates,
            'count': len(templates)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/connections/<int:connection_id>/templates', methods=['GET'])
@login_required
def get_connection_templates(connection_id):
    """Get dynamically generated templates for a specific database connection"""
    try:
        user = get_current_user()

        # Get connection configuration
        connection_config = connection_manager.get_connection_by_id(connection_id, user['user_id'])

        if not connection_config:
            return jsonify({
                'success': False,
                'error': 'Connection not found'
            }), 404

        # Create dynamic handler and get schema
        handler = DynamicDatabaseHandler(connection_config)
        schema = handler.get_schema_info()
        handler.disconnect()

        if not schema:
            return jsonify({
                'success': False,
                'error': 'Failed to retrieve database schema'
            }), 500

        # Generate dynamic templates based on schema
        from modules.query_templates import QueryTemplates
        dynamic_templates = QueryTemplates.generate_dynamic_templates(
            schema_info=schema,
            db_type=connection_config['db_type']
        )

        return jsonify({
            'success': True,
            'templates': dynamic_templates,
            'count': len(dynamic_templates),
            'connection_name': connection_config['connection_name'],
            'db_type': connection_config['db_type']
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/templates/dynamic', methods=['GET'])
@optional_auth
def get_dynamic_templates():
    """Get dynamically generated templates for default or specified connection"""
    print("=" * 80)
    print("[TEMPLATE API] FUNCTION CALLED!")
    print("=" * 80)
    try:
        connection_id = request.args.get('connection_id')

        # Get current user using the auth helper
        user = get_current_user()
        user_id = user['user_id'] if user else None

        print(f"[TEMPLATE API DEBUG] connection_id={connection_id}, user_id={user_id}, user={user}")

        # If connection_id provided and user logged in
        if connection_id and user_id:
            connection_config = connection_manager.get_connection_by_id(int(connection_id), user_id)

            if not connection_config:
                return jsonify({
                    'success': False,
                    'error': 'Connection not found'
                }), 404

            # Create dynamic handler and get schema
            handler = DynamicDatabaseHandler(connection_config)
            print(f"[TEMPLATE API] Connecting to user database: {connection_config['connection_name']} ({connection_config['db_type']})")

            if not handler.connect():
                return jsonify({
                    'success': False,
                    'error': f'Failed to connect to {connection_config["connection_name"]}'
                }), 500

            print(f"[TEMPLATE API] Connected! Fetching schema for {connection_config['connection_name']}")
            schema = handler.get_schema_info()
            handler.disconnect()

            db_type = connection_config['db_type']
            connection_name = connection_config['connection_name']
            print(f"[TEMPLATE API] Generated templates for connection '{connection_name}' ({db_type}), schema has {len(schema)} tables")

        else:
            # Use default database
            print(f"[TEMPLATE API] No connection_id or user_id, using default database")
            db_handler = DatabaseHandler()
            if not db_handler.connect():
                return jsonify({
                    'success': False,
                    'error': 'Failed to connect to default database'
                }), 500

            schema = db_handler.get_schema_info()
            db_handler.disconnect()

            db_type = db_handler.db_type
            connection_name = 'Default Database'
            print(f"[TEMPLATE API] Using default database ({db_type}), schema has {len(schema)} tables")

        if not schema:
            return jsonify({
                'success': False,
                'error': 'Failed to retrieve database schema'
            }), 500

        # Generate dynamic templates based on schema
        from modules.query_templates import QueryTemplates
        dynamic_templates = QueryTemplates.generate_dynamic_templates(
            schema_info=schema,
            db_type=db_type
        )

        return jsonify({
            'success': True,
            'templates': dynamic_templates,
            'count': len(dynamic_templates),
            'connection_name': connection_name,
            'db_type': db_type
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# ============================================================================
# DASHBOARD BUILDER ENDPOINTS
# ============================================================================

@app.route('/api/dashboards', methods=['GET'])
@login_required
def get_dashboards():
    """Get all dashboards for the current user"""
    try:
        user = get_current_user()
        dashboards = dashboard_manager.get_user_dashboards(user['user_id'])

        return jsonify({
            'success': True,
            'dashboards': dashboards,
            'count': len(dashboards)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/dashboards', methods=['POST'])
@login_required
def create_dashboard():
    """Create a new dashboard"""
    try:
        user = get_current_user()
        data = request.get_json()

        name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        layout_type = data.get('layout_type', 'blank')

        if not name:
            return jsonify({
                'success': False,
                'error': 'Dashboard name is required'
            }), 400

        result = dashboard_manager.create_dashboard(
            user_id=user['user_id'],
            name=name,
            description=description,
            layout_type=layout_type
        )

        if result['success']:
            return jsonify(result), 201
        else:
            return jsonify(result), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/dashboards/<int:dashboard_id>', methods=['GET'])
@login_required
def get_dashboard(dashboard_id):
    """Get a specific dashboard with all widgets"""
    try:
        user = get_current_user()
        dashboard = dashboard_manager.get_dashboard(dashboard_id, user['user_id'])

        if not dashboard:
            return jsonify({
                'success': False,
                'error': 'Dashboard not found'
            }), 404

        return jsonify({
            'success': True,
            'dashboard': dashboard
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/dashboards/uuid/<dashboard_uuid>', methods=['GET'])
@login_required
def get_dashboard_by_uuid(dashboard_uuid):
    """Get dashboard by UUID"""
    try:
        user = get_current_user()
        dashboard = dashboard_manager.get_dashboard_by_uuid(dashboard_uuid, user['user_id'])

        if not dashboard:
            return jsonify({
                'success': False,
                'error': 'Dashboard not found'
            }), 404

        return jsonify({
            'success': True,
            'dashboard': dashboard
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/dashboards/<int:dashboard_id>', methods=['PUT'])
@login_required
def update_dashboard(dashboard_id):
    """Update dashboard metadata"""
    try:
        user = get_current_user()
        data = request.get_json()

        success = dashboard_manager.update_dashboard(
            dashboard_id=dashboard_id,
            user_id=user['user_id'],
            name=data.get('name'),
            description=data.get('description'),
            is_favorite=data.get('is_favorite'),
            refresh_interval=data.get('refresh_interval')
        )

        if success:
            return jsonify({
                'success': True,
                'message': 'Dashboard updated successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to update dashboard'
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/dashboards/<int:dashboard_id>', methods=['DELETE'])
@login_required
def delete_dashboard(dashboard_id):
    """Delete a dashboard"""
    try:
        user = get_current_user()
        success = dashboard_manager.delete_dashboard(dashboard_id, user['user_id'])

        if success:
            return jsonify({
                'success': True,
                'message': 'Dashboard deleted successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to delete dashboard'
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/dashboards/<int:dashboard_id>/duplicate', methods=['POST'])
@login_required
def duplicate_dashboard(dashboard_id):
    """Duplicate an existing dashboard"""
    try:
        user = get_current_user()
        data = request.get_json()
        new_name = data.get('name') if data else None

        result = dashboard_manager.duplicate_dashboard(dashboard_id, user['user_id'], new_name)

        if result:
            return jsonify({
                'success': True,
                'dashboard': result
            }), 201
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to duplicate dashboard'
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/dashboards/<int:dashboard_id>/widgets', methods=['POST'])
@login_required
def add_widget(dashboard_id):
    """Add a widget to a dashboard"""
    try:
        user = get_current_user()
        data = request.get_json()

        # Validate required fields
        required_fields = ['widget_type', 'title', 'position_x', 'position_y', 'width', 'height']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    'success': False,
                    'error': f'Missing required field: {field}'
                }), 400

        widget = dashboard_manager.add_widget(
            dashboard_id=dashboard_id,
            user_id=user['user_id'],
            widget_type=data['widget_type'],
            title=data['title'],
            position_x=data['position_x'],
            position_y=data['position_y'],
            width=data['width'],
            height=data['height'],
            query_text=data.get('query_text'),
            connection_id=data.get('connection_id'),
            config=data.get('config', {})
        )

        if widget:
            return jsonify({
                'success': True,
                'widget': widget
            }), 201
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to add widget'
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/dashboards/<int:dashboard_id>/widgets/<int:widget_id>', methods=['PUT'])
@login_required
def update_widget(dashboard_id, widget_id):
    """Update a widget"""
    try:
        user = get_current_user()
        data = request.get_json()

        success = dashboard_manager.update_widget(
            widget_id=widget_id,
            dashboard_id=dashboard_id,
            user_id=user['user_id'],
            **data
        )

        if success:
            return jsonify({
                'success': True,
                'message': 'Widget updated successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to update widget'
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/dashboards/<int:dashboard_id>/widgets/<int:widget_id>', methods=['DELETE'])
@login_required
def delete_widget(dashboard_id, widget_id):
    """Delete a widget from a dashboard"""
    try:
        user = get_current_user()
        success = dashboard_manager.delete_widget(widget_id, dashboard_id, user['user_id'])

        if success:
            return jsonify({
                'success': True,
                'message': 'Widget deleted successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to delete widget'
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/dashboards/widget-types', methods=['GET'])
def get_widget_types():
    """Get all available widget types"""
    try:
        widget_types = dashboard_manager.get_widget_types()

        return jsonify({
            'success': True,
            'widget_types': widget_types
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/dashboards/layouts', methods=['GET'])
def get_layout_templates():
    """Get all available dashboard layout templates"""
    try:
        layouts = dashboard_manager.get_layout_templates()

        return jsonify({
            'success': True,
            'layouts': layouts
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/dashboards/<int:dashboard_id>/share', methods=['POST'])
@login_required
def create_share_link(dashboard_id):
    """Create a public share link for a dashboard"""
    try:
        user = get_current_user()
        data = request.get_json()
        expires_in_days = data.get('expires_in_days') if data else None

        share_token = dashboard_manager.create_share_link(dashboard_id, user['user_id'], expires_in_days)

        if share_token:
            # Generate full share URL
            share_url = f"{request.url_root}dashboards/shared/{share_token}"
            return jsonify({
                'success': True,
                'share_token': share_token,
                'share_url': share_url
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to create share link'
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/dashboards/stats', methods=['GET'])
@login_required
def get_dashboard_stats():
    """Get dashboard statistics for the current user"""
    try:
        user = get_current_user()
        stats = dashboard_manager.get_dashboard_stats(user['user_id'])

        return jsonify({
            'success': True,
            'stats': stats
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# ============================================================================
# SCHEDULED QUERIES ENDPOINTS
# ============================================================================

@app.route('/api/schedules', methods=['GET'])
@login_required
def get_schedules():
    """Get all scheduled queries for the current user"""
    try:
        user = get_current_user()
        active_only = request.args.get('active_only', 'false').lower() == 'true'

        schedules = schedule_manager.get_user_schedules(user['user_id'], active_only)

        return jsonify({
            'success': True,
            'schedules': schedules,
            'count': len(schedules)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/schedules', methods=['POST'])
@login_required
def create_schedule():
    """Create a new scheduled query"""
    try:
        user = get_current_user()
        data = request.get_json()

        name = data.get('name', '').strip()
        query_text = data.get('query_text', '').strip()
        email_recipients = data.get('email_recipients', '').strip()
        frequency = data.get('frequency', '').strip()

        if not name or not query_text or not email_recipients or not frequency:
            return jsonify({
                'success': False,
                'error': 'Name, query, email recipients, and frequency are required'
            }), 400

        result = schedule_manager.create_schedule(
            user_id=user['user_id'],
            name=name,
            query_text=query_text,
            email_recipients=email_recipients,
            frequency=frequency,
            description=data.get('description', ''),
            connection_id=data.get('connection_id'),
            email_subject=data.get('email_subject'),
            email_format=data.get('email_format', 'html'),
            cron_expression=data.get('cron_expression')
        )

        if result['success']:
            return jsonify(result), 201
        else:
            return jsonify(result), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/schedules/<int:schedule_id>', methods=['GET'])
@login_required
def get_schedule(schedule_id):
    """Get a specific scheduled query"""
    try:
        user = get_current_user()
        schedule = schedule_manager.get_schedule(schedule_id, user['user_id'])

        if not schedule:
            return jsonify({
                'success': False,
                'error': 'Schedule not found'
            }), 404

        return jsonify({
            'success': True,
            'schedule': schedule
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/schedules/<int:schedule_id>', methods=['PUT'])
@login_required
def update_schedule(schedule_id):
    """Update a scheduled query"""
    try:
        user = get_current_user()
        data = request.get_json()

        success = schedule_manager.update_schedule(
            schedule_id=schedule_id,
            user_id=user['user_id'],
            **data
        )

        if success:
            return jsonify({
                'success': True,
                'message': 'Schedule updated successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to update schedule'
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/schedules/<int:schedule_id>', methods=['DELETE'])
@login_required
def delete_schedule(schedule_id):
    """Delete a scheduled query"""
    try:
        user = get_current_user()
        success = schedule_manager.delete_schedule(schedule_id, user['user_id'])

        if success:
            return jsonify({
                'success': True,
                'message': 'Schedule deleted successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to delete schedule'
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/schedules/<int:schedule_id>/execute', methods=['POST'])
@login_required
def execute_schedule_now(schedule_id):
    """Execute a scheduled query immediately"""
    try:
        user = get_current_user()

        # Verify ownership
        schedule = schedule_manager.get_schedule(schedule_id, user['user_id'])
        if not schedule:
            return jsonify({
                'success': False,
                'error': 'Schedule not found'
            }), 404

        # Execute the schedule
        result = schedule_manager.execute_schedule(schedule_id, db_handler)

        if result.get('success'):
            return jsonify({
                'success': True,
                'message': 'Schedule executed successfully',
                'result_count': result.get('result_count', 0),
                'email_sent': result.get('email_sent', False)
            })
        else:
            return jsonify({
                'success': False,
                'error': result.get('error_message', 'Execution failed')
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/schedules/<int:schedule_id>/history', methods=['GET'])
@login_required
def get_schedule_history(schedule_id):
    """Get execution history for a scheduled query"""
    try:
        user = get_current_user()
        limit = int(request.args.get('limit', 50))

        history = schedule_manager.get_execution_history(schedule_id, user['user_id'], limit)

        return jsonify({
            'success': True,
            'history': history,
            'count': len(history)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/schedules/<int:schedule_id>/toggle', methods=['POST'])
@login_required
def toggle_schedule(schedule_id):
    """Toggle active status of a scheduled query"""
    try:
        user = get_current_user()

        # Get current status
        schedule = schedule_manager.get_schedule(schedule_id, user['user_id'])
        if not schedule:
            return jsonify({
                'success': False,
                'error': 'Schedule not found'
            }), 404

        # Toggle
        new_status = not schedule['is_active']
        success = schedule_manager.update_schedule(
            schedule_id=schedule_id,
            user_id=user['user_id'],
            is_active=new_status
        )

        if success:
            return jsonify({
                'success': True,
                'is_active': new_status,
                'message': f'Schedule {"activated" if new_status else "deactivated"}'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to toggle schedule'
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/schedules/stats', methods=['GET'])
@login_required
def get_schedule_stats():
    """Get schedule statistics for the current user"""
    try:
        user = get_current_user()
        stats = schedule_manager.get_schedule_stats(user['user_id'])

        return jsonify({
            'success': True,
            'stats': stats
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/schedules/frequencies', methods=['GET'])
def get_schedule_frequencies():
    """Get available schedule frequencies"""
    try:
        return jsonify({
            'success': True,
            'frequencies': schedule_manager.FREQUENCIES,
            'email_formats': schedule_manager.EMAIL_FORMATS
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# ============================================================================
# DATA EXPORT & SHARING ENDPOINTS
# ============================================================================

@app.route('/api/export', methods=['POST'])
@login_required
def export_data():
    """Export query results to various formats"""
    try:
        user = get_current_user()
        data = request.get_json()

        results = data.get('results', [])
        format = data.get('format', 'csv')
        query_text = data.get('query_text', '')

        if not results:
            return jsonify({
                'success': False,
                'error': 'No results to export'
            }), 400

        # Create export record and get data
        export_data = export_manager.create_export_record(
            user_id=user['user_id'],
            query_text=query_text,
            results=results,
            format=format
        )

        return jsonify({
            'success': True,
            'export': {
                'uuid': export_data['export_uuid'],
                'format': export_data['format'],
                'file_size': export_data['file_size'],
                'row_count': export_data['row_count'],
                'column_count': export_data['column_count'],
                'data': export_data['data']
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/exports', methods=['GET'])
@login_required
def get_exports():
    """Get export history for current user"""
    try:
        user = get_current_user()
        limit = request.args.get('limit', 50, type=int)

        exports = export_manager.get_export_history(user['user_id'], limit=limit)

        return jsonify({
            'success': True,
            'exports': exports
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/share', methods=['POST'])
@login_required
def create_shareable_link():
    """Create a shareable link for query results"""
    try:
        user = get_current_user()
        data = request.get_json()

        results = data.get('results', [])
        query_text = data.get('query_text', '')
        title = data.get('title')
        description = data.get('description')
        expires_hours = data.get('expires_hours', 24)
        max_views = data.get('max_views')

        if not results:
            return jsonify({
                'success': False,
                'error': 'No results to share'
            }), 400

        share_link = export_manager.create_shareable_link(
            user_id=user['user_id'],
            query_text=query_text,
            results=results,
            title=title,
            description=description,
            expires_hours=expires_hours,
            max_views=max_views
        )

        return jsonify({
            'success': True,
            'link': share_link
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/share/<share_token>', methods=['GET'])
def get_shared_data(share_token):
    """Get shared query results by token (public endpoint)"""
    try:
        link_data = export_manager.get_shared_link(share_token)

        if not link_data:
            return jsonify({
                'success': False,
                'error': 'Link not found, expired, or max views reached'
            }), 404

        return jsonify({
            'success': True,
            'data': {
                'title': link_data.get('title'),
                'description': link_data.get('description'),
                'results': link_data.get('results'),
                'created_at': link_data.get('created_at'),
                'view_count': link_data.get('view_count'),
                'expires_at': link_data.get('expires_at')
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/shares', methods=['GET'])
@login_required
def get_user_shares():
    """Get all shareable links created by current user"""
    try:
        user = get_current_user()
        limit = request.args.get('limit', 50, type=int)

        shares = export_manager.get_user_shared_links(user['user_id'], limit=limit)

        return jsonify({
            'success': True,
            'shares': shares
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/share/<link_uuid>', methods=['DELETE'])
@login_required
def deactivate_share(link_uuid):
    """Deactivate a shareable link"""
    try:
        user = get_current_user()

        result = export_manager.deactivate_shared_link(user['user_id'], link_uuid)

        if result['success']:
            return jsonify({
                'success': True,
                'message': 'Link deactivated successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Link not found or already deactivated'
            }), 404

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/export/settings', methods=['GET'])
@login_required
def get_export_settings():
    """Get export settings for current user"""
    try:
        user = get_current_user()
        settings = export_manager.get_export_settings(user['user_id'])

        return jsonify({
            'success': True,
            'settings': settings
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/export/settings', methods=['PUT'])
@login_required
def update_export_settings():
    """Update export settings for current user"""
    try:
        user = get_current_user()
        data = request.get_json()

        result = export_manager.update_export_settings(user['user_id'], data)

        return jsonify({
            'success': True,
            'message': 'Settings updated successfully'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/export/stats', methods=['GET'])
@login_required
def get_export_stats():
    """Get export statistics for current user"""
    try:
        user = get_current_user()
        stats = export_manager.get_export_stats(user['user_id'])

        return jsonify({
            'success': True,
            'stats': stats
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# ============================================================================
# QUERY COLLABORATION ENDPOINTS
# ============================================================================

@app.route('/api/queries/<int:query_id>/share', methods=['POST'])
@login_required
def share_query(query_id):
    """Share a query with a user or team"""
    try:
        user = get_current_user()
        data = request.get_json()

        shared_with_user_id = data.get('user_id')
        team_id = data.get('team_id')
        permission_level = data.get('permission', 'view')

        result = collaboration_manager.share_query(
            query_id=query_id,
            owner_id=user['user_id'],
            shared_with_user_id=shared_with_user_id,
            team_id=team_id,
            permission_level=permission_level
        )

        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/queries/shared', methods=['GET'])
@login_required
def get_shared_queries():
    """Get queries shared with current user"""
    try:
        user = get_current_user()
        queries = collaboration_manager.get_shared_queries(user['user_id'])

        return jsonify({
            'success': True,
            'queries': queries
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/queries/<int:query_id>/comments', methods=['GET'])
@login_required
def get_query_comments(query_id):
    """Get comments for a query"""
    try:
        comments = collaboration_manager.get_comments(query_id)

        return jsonify({
            'success': True,
            'comments': comments
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/queries/<int:query_id>/comments', methods=['POST'])
@login_required
def add_query_comment(query_id):
    """Add a comment to a query"""
    try:
        user = get_current_user()
        data = request.get_json()

        comment_text = data.get('comment_text', '')
        parent_comment_id = data.get('parent_comment_id')

        result = collaboration_manager.add_comment(
            query_id=query_id,
            user_id=user['user_id'],
            comment_text=comment_text,
            parent_comment_id=parent_comment_id
        )

        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/teams', methods=['POST'])
@login_required
def create_team():
    """Create a new team"""
    try:
        user = get_current_user()
        data = request.get_json()

        name = data.get('name', '').strip()
        description = data.get('description', '')

        if not name:
            return jsonify({
                'success': False,
                'error': 'Team name is required'
            }), 400

        result = collaboration_manager.create_team(
            owner_id=user['user_id'],
            name=name,
            description=description
        )

        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/teams', methods=['GET'])
@login_required
def get_user_teams():
    """Get teams the current user belongs to"""
    try:
        user = get_current_user()
        teams = collaboration_manager.get_user_teams(user['user_id'])

        return jsonify({
            'success': True,
            'teams': teams
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/teams/<int:team_id>/members', methods=['GET'])
@login_required
def get_team_members(team_id):
    """Get members of a team"""
    try:
        members = collaboration_manager.get_team_members(team_id)

        return jsonify({
            'success': True,
            'members': members
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/teams/<int:team_id>/members', methods=['POST'])
@login_required
def add_team_member(team_id):
    """Add a member to a team"""
    try:
        data = request.get_json()

        user_id = data.get('user_id')
        role = data.get('role', 'member')

        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User ID is required'
            }), 400

        result = collaboration_manager.add_team_member(
            team_id=team_id,
            user_id=user_id,
            role=role
        )

        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/queries/<int:query_id>/versions', methods=['GET'])
@login_required
def get_query_versions(query_id):
    """Get version history for a query"""
    try:
        versions = collaboration_manager.get_query_versions(query_id)

        return jsonify({
            'success': True,
            'versions': versions
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/queries/<int:query_id>/versions', methods=['POST'])
@login_required
def save_query_version(query_id):
    """Save a new version of a query"""
    try:
        user = get_current_user()
        data = request.get_json()

        query_text = data.get('query_text', '')

        if not query_text:
            return jsonify({
                'success': False,
                'error': 'Query text is required'
            }), 400

        result = collaboration_manager.save_query_version(
            query_id=query_id,
            user_id=user['user_id'],
            query_text=query_text
        )

        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/queries/<int:query_id>/activity', methods=['GET'])
@login_required
def get_query_activity(query_id):
    """Get activity log for a query"""
    try:
        limit = request.args.get('limit', 50, type=int)
        activities = collaboration_manager.get_query_activity(query_id, limit=limit)

        return jsonify({
            'success': True,
            'activities': activities
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/collaboration/stats', methods=['GET'])
@login_required
def get_collaboration_stats():
    """Get collaboration statistics for current user"""
    try:
        user = get_current_user()
        stats = collaboration_manager.get_collaboration_stats(user['user_id'])

        return jsonify({
            'success': True,
            'stats': stats
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# ============================================================================
# SUBSCRIPTION & BILLING ENDPOINTS
# ============================================================================

@app.route('/api/subscription', methods=['GET'])
@login_required
def get_subscription():
    """Get user's current subscription and usage"""
    try:
        user = get_current_user()
        subscription = subscription_manager.get_user_subscription(user['user_id'])

        if not subscription:
            return jsonify({
                'success': False,
                'error': 'No subscription found'
            }), 404

        usage = subscription_manager.get_usage_today(user['user_id'])

        return jsonify({
            'success': True,
            'subscription': subscription,
            'usage': usage
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/subscription/create', methods=['POST'])
@login_required
def create_subscription():
    """Create or upgrade subscription"""
    try:
        user = get_current_user()
        data = request.get_json()
        plan = data.get('plan')

        if not plan:
            return jsonify({
                'success': False,
                'error': 'Plan is required'
            }), 400

        if plan not in SUBSCRIPTION_PLANS:
            return jsonify({
                'success': False,
                'error': 'Invalid plan'
            }), 400

        # Get user info
        user_info = user_model.get_user_by_id(user['user_id'])
        if not user_info:
            return jsonify({
                'success': False,
                'error': 'User not found'
            }), 404

        # DEMO MODE: Allow all subscriptions without Stripe
        # For production, uncomment Stripe integration code below

        # Directly update subscription in database (bypass Stripe for demo)
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE users SET
                subscription_plan = ?,
                subscription_status = 'active',
                subscription_start_date = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (plan, user['user_id']))

        conn.commit()
        conn.close()

        print(f"[SUBSCRIPTION] User {user['user_id']} upgraded to {plan} plan (demo mode - no payment required)")

        return jsonify({
            'success': True,
            'plan': plan,
            'status': 'active',
            'message': f'Successfully subscribed to {plan.upper()} plan!'
        })

        # PRODUCTION CODE (Stripe integration - currently disabled for demo):
        # Uncomment this section when Stripe is configured
        """
        # For free plan, just create subscription
        if plan == 'free':
            result = subscription_manager.create_subscription(
                user_id=user['user_id'],
                plan='free'
            )
            return jsonify(result)

        # For paid plans, need Stripe customer
        customer_id = user_info.get('stripe_customer_id')

        if not customer_id:
            # Create Stripe customer
            customer_id = subscription_manager.create_stripe_customer(
                user_id=user['user_id'],
                email=user_info['email'],
                name=user_info.get('full_name')
            )

            if not customer_id:
                return jsonify({
                    'success': False,
                    'error': 'Failed to create payment customer'
                }), 500

        # Create subscription
        result = subscription_manager.create_subscription(
            user_id=user['user_id'],
            plan=plan,
            stripe_customer_id=customer_id
        )

        return jsonify(result)
        """

    except Exception as e:
        import traceback
        print("=" * 80)
        print("[ERROR] Subscription creation failed!")
        print(f"Error: {str(e)}")
        print("Traceback:")
        print(traceback.format_exc())
        print("=" * 80)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/subscription/cancel', methods=['POST'])
@login_required
def cancel_subscription():
    """Cancel user's subscription"""
    try:
        user = get_current_user()
        result = subscription_manager.cancel_subscription(user['user_id'])
        return jsonify(result)

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/subscription/plans', methods=['GET'])
def get_subscription_plans():
    """Get all available subscription plans"""
    try:
        return jsonify({
            'success': True,
            'plans': SUBSCRIPTION_PLANS
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/subscription/payment-history', methods=['GET'])
@login_required
def get_payment_history():
    """Get user's payment history"""
    try:
        user = get_current_user()
        limit = request.args.get('limit', 10, type=int)

        payments = subscription_manager.get_payment_history(user['user_id'], limit)

        return jsonify({
            'success': True,
            'payments': payments,
            'count': len(payments)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/webhook/stripe', methods=['POST'])
def stripe_webhook():
    """Handle Stripe webhook events"""
    import stripe

    try:
        payload = request.get_data(as_text=True)
        sig_header = request.headers.get('Stripe-Signature')
        webhook_secret = os.environ.get('STRIPE_WEBHOOK_SECRET')

        if not webhook_secret:
            print("[WARNING] STRIPE_WEBHOOK_SECRET not configured")
            return jsonify({'success': True}), 200

        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, webhook_secret
            )
        except ValueError as e:
            # Invalid payload
            print(f"[ERROR] Invalid Stripe webhook payload: {e}")
            return jsonify({'error': 'Invalid payload'}), 400
        except stripe.error.SignatureVerificationError as e:
            # Invalid signature
            print(f"[ERROR] Invalid Stripe signature: {e}")
            return jsonify({'error': 'Invalid signature'}), 400

        # Handle the event
        event_type = event['type']
        print(f"[INFO] Received Stripe webhook: {event_type}")

        if event_type == 'customer.subscription.updated':
            # Handle subscription update
            subscription = event['data']['object']
            user_id = subscription.get('metadata', {}).get('user_id')

            if user_id:
                # Update subscription status in database
                print(f"[INFO] Subscription updated for user {user_id}")
                # You can add more logic here to update the database

        elif event_type == 'customer.subscription.deleted':
            # Handle subscription cancellation
            subscription = event['data']['object']
            user_id = subscription.get('metadata', {}).get('user_id')

            if user_id:
                print(f"[INFO] Subscription cancelled for user {user_id}")
                subscription_manager.cancel_subscription(int(user_id))

        elif event_type == 'invoice.payment_succeeded':
            # Handle successful payment
            invoice = event['data']['object']
            customer_id = invoice.get('customer')
            print(f"[INFO] Payment succeeded for customer {customer_id}")
            # You can add logic to record payment in payment_history table

        elif event_type == 'invoice.payment_failed':
            # Handle failed payment
            invoice = event['data']['object']
            customer_id = invoice.get('customer')
            print(f"[WARNING] Payment failed for customer {customer_id}")
            # You can add logic to notify user

        return jsonify({'success': True}), 200

    except Exception as e:
        print(f"[ERROR] Stripe webhook error: {e}")
        return jsonify({'error': str(e)}), 400


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for monitoring"""
    try:
        # Check database connection
        db_status = 'ok' if db_handler and db_handler.connection else 'disconnected'

        # Get table count
        table_count = len(schema) if schema else 0

        return jsonify({
            'status': 'healthy',
            'service': 'Voice AI Database System',
            'version': '1.0.0',
            'timestamp': datetime.now().isoformat(),
            'database': {
                'status': db_status,
                'tables': table_count
            },
            'features': {
                'voice_recognition': VOICE_ENABLED,
                'query_templates': True,
                'dashboards': True,
                'scheduled_queries': True,
                'export': True,
                'collaboration': True
            }
        }), 200
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 503


@app.route('/api/version', methods=['GET'])
def get_version():
    """Get system version info"""
    return jsonify({
        'success': True,
        'version': '1.0.0',
        'name': 'Voice AI Database System',
        'environment': os.environ.get('FLASK_ENV', 'development'),
        'features': {
            'voice_recognition': VOICE_ENABLED,
            'ai_converter': True,
            'query_templates': True,
            'dashboards': True,
            'scheduled_queries': True,
            'export_sharing': True,
            'collaboration': True
        }
    })


@app.errorhandler(404)
def not_found(e):
    """Handle 404 errors"""
    return jsonify({
        'success': False,
        'error': 'Endpoint not found'
    }), 404


@app.errorhandler(500)
def server_error(e):
    """Handle 500 errors"""
    return jsonify({
        'success': False,
        'error': 'Internal server error'
    }), 500


if __name__ == '__main__':
    try:
        # Run Flask app
        app.run(
            host='0.0.0.0',
            port=5000,
            debug=False,  # Disabled debug mode to prevent auto-reload
            use_reloader=False  # Disabled auto-reloader
        )
    except KeyboardInterrupt:
        print("\n\n[INFO] Shutting down web server...")
        db_handler.disconnect()
        print("[OK] Database connection closed")
        print("Goodbye!")
    except Exception as e:
        print(f"\n[ERROR] Server error: {e}")
        db_handler.disconnect()

