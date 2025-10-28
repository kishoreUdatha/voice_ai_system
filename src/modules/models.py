"""
Database Models for User Authentication and Query Management
"""

import sqlite3
import bcrypt
from datetime import datetime
from typing import Optional, List, Dict, Any
from pathlib import Path


class UserModel:
    """User authentication and management"""

    def __init__(self, db_path: str = "./data/database.db"):
        """Initialize user model with database path"""
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_tables()

    def _get_connection(self):
        """Get database connection"""
        return sqlite3.connect(self.db_path)

    def _init_tables(self):
        """Initialize database tables"""
        conn = self._get_connection()
        cursor = conn.cursor()

        # Users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT,
                role TEXT DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP,
                is_active INTEGER DEFAULT 1
            )
        """)

        # Query history table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS query_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                natural_query TEXT NOT NULL,
                sql_query TEXT NOT NULL,
                execution_time REAL,
                result_count INTEGER,
                status TEXT DEFAULT 'success',
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        # Saved queries table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS saved_queries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                natural_query TEXT NOT NULL,
                sql_query TEXT NOT NULL,
                folder TEXT DEFAULT 'default',
                tags TEXT,
                is_favorite INTEGER DEFAULT 0,
                shared INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        # Query shares table (for collaboration)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS query_shares (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query_id INTEGER NOT NULL,
                shared_by_user_id INTEGER NOT NULL,
                shared_with_user_id INTEGER,
                share_link TEXT UNIQUE,
                permissions TEXT DEFAULT 'view',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP,
                FOREIGN KEY (query_id) REFERENCES saved_queries(id) ON DELETE CASCADE,
                FOREIGN KEY (shared_by_user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (shared_with_user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        # Conversation context table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversation_context (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                session_id TEXT NOT NULL,
                query_sequence INTEGER NOT NULL,
                natural_query TEXT NOT NULL,
                sql_query TEXT NOT NULL,
                context_data TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        conn.commit()
        conn.close()
        print("[OK] Database tables initialized")

    def create_user(self, username: str, email: str, password: str,
                   full_name: Optional[str] = None, role: str = 'user') -> Optional[int]:
        """
        Create a new user

        Args:
            username: Unique username
            email: Unique email address
            password: Plain text password (will be hashed)
            full_name: User's full name
            role: User role (user, admin, analyst)

        Returns:
            User ID if successful, None otherwise
        """
        try:
            # Hash password
            password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO users (username, email, password_hash, full_name, role)
                VALUES (?, ?, ?, ?, ?)
            """, (username, email, password_hash, full_name, role))

            user_id = cursor.lastrowid
            conn.commit()
            conn.close()

            print(f"[OK] User created: {username} (ID: {user_id})")
            return user_id

        except sqlite3.IntegrityError as e:
            print(f"[ERROR] User creation failed: {e}")
            return None
        except Exception as e:
            print(f"[ERROR] Unexpected error creating user: {e}")
            return None

    def authenticate_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """
        Authenticate user with username and password

        Args:
            username: Username or email
            password: Plain text password

        Returns:
            User dict if authenticated, None otherwise
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.row_factory = sqlite3.Row

            # Check username or email
            cursor.execute("""
                SELECT * FROM users
                WHERE (username = ? OR email = ?) AND is_active = 1
            """, (username, username))

            user = cursor.fetchone()

            if not user:
                conn.close()
                return None

            # Verify password
            if bcrypt.checkpw(password.encode('utf-8'), user['password_hash'].encode('utf-8')):
                # Update last login
                cursor.execute("""
                    UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?
                """, (user['id'],))
                conn.commit()

                # Convert to dict
                user_dict = dict(user)
                user_dict.pop('password_hash')  # Remove password hash from response

                conn.close()
                return user_dict

            conn.close()
            return None

        except Exception as e:
            print(f"[ERROR] Authentication error: {e}")
            return None

    def get_user_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get user by ID"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.row_factory = sqlite3.Row

            cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            user = cursor.fetchone()
            conn.close()

            if user:
                user_dict = dict(user)
                user_dict.pop('password_hash')
                return user_dict
            return None

        except Exception as e:
            print(f"[ERROR] Error fetching user: {e}")
            return None

    def update_user(self, user_id: int, **kwargs) -> bool:
        """Update user information"""
        try:
            allowed_fields = ['username', 'email', 'full_name', 'role']
            updates = {k: v for k, v in kwargs.items() if k in allowed_fields}

            if not updates:
                return False

            conn = self._get_connection()
            cursor = conn.cursor()

            set_clause = ', '.join([f"{k} = ?" for k in updates.keys()])
            values = list(updates.values()) + [user_id]

            cursor.execute(f"UPDATE users SET {set_clause} WHERE id = ?", values)
            conn.commit()
            conn.close()

            return True

        except Exception as e:
            print(f"[ERROR] Error updating user: {e}")
            return False


class QueryHistoryModel:
    """Query history management"""

    def __init__(self, db_path: str = "./data/database.db"):
        """Initialize query history model"""
        self.db_path = db_path

    def _get_connection(self):
        """Get database connection"""
        return sqlite3.connect(self.db_path)

    def add_query(self, user_id: int, natural_query: str, sql_query: str,
                 execution_time: float = 0, result_count: int = 0,
                 status: str = 'success', error_message: str = None) -> Optional[int]:
        """
        Add query to history

        Args:
            user_id: User ID who executed the query
            natural_query: Natural language query
            sql_query: Generated SQL query
            execution_time: Query execution time in seconds
            result_count: Number of results returned
            status: Query status (success, error)
            error_message: Error message if failed

        Returns:
            Query history ID if successful
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO query_history
                (user_id, natural_query, sql_query, execution_time, result_count, status, error_message)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (user_id, natural_query, sql_query, execution_time, result_count, status, error_message))

            query_id = cursor.lastrowid
            conn.commit()
            conn.close()

            return query_id

        except Exception as e:
            print(f"[ERROR] Error adding query to history: {e}")
            return None

    def get_user_history(self, user_id: int, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """Get user's query history"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.row_factory = sqlite3.Row

            cursor.execute("""
                SELECT * FROM query_history
                WHERE user_id = ?
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
            """, (user_id, limit, offset))

            history = [dict(row) for row in cursor.fetchall()]
            conn.close()

            return history

        except Exception as e:
            print(f"[ERROR] Error fetching query history: {e}")
            return []

    def search_history(self, user_id: int, search_term: str) -> List[Dict[str, Any]]:
        """Search user's query history"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.row_factory = sqlite3.Row

            cursor.execute("""
                SELECT * FROM query_history
                WHERE user_id = ? AND (
                    natural_query LIKE ? OR
                    sql_query LIKE ?
                )
                ORDER BY created_at DESC
                LIMIT 50
            """, (user_id, f'%{search_term}%', f'%{search_term}%'))

            results = [dict(row) for row in cursor.fetchall()]
            conn.close()

            return results

        except Exception as e:
            print(f"[ERROR] Error searching history: {e}")
            return []


class SavedQueryModel:
    """Saved queries and favorites management"""

    def __init__(self, db_path: str = "./data/database.db"):
        """Initialize saved query model"""
        self.db_path = db_path

    def _get_connection(self):
        """Get database connection"""
        return sqlite3.connect(self.db_path)

    def save_query(self, user_id: int, name: str, natural_query: str, sql_query: str,
                  description: str = None, folder: str = 'default', tags: str = None,
                  is_favorite: bool = False) -> Optional[int]:
        """
        Save a query

        Args:
            user_id: User ID
            name: Query name
            natural_query: Natural language query
            sql_query: SQL query
            description: Query description
            folder: Folder/category
            tags: Comma-separated tags
            is_favorite: Mark as favorite

        Returns:
            Saved query ID if successful
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO saved_queries
                (user_id, name, description, natural_query, sql_query, folder, tags, is_favorite)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (user_id, name, description, natural_query, sql_query, folder, tags, int(is_favorite)))

            query_id = cursor.lastrowid
            conn.commit()
            conn.close()

            return query_id

        except Exception as e:
            print(f"[ERROR] Error saving query: {e}")
            return None

    def get_user_saved_queries(self, user_id: int, folder: str = None) -> List[Dict[str, Any]]:
        """Get user's saved queries, optionally filtered by folder"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.row_factory = sqlite3.Row

            if folder:
                cursor.execute("""
                    SELECT * FROM saved_queries
                    WHERE user_id = ? AND folder = ?
                    ORDER BY is_favorite DESC, created_at DESC
                """, (user_id, folder))
            else:
                cursor.execute("""
                    SELECT * FROM saved_queries
                    WHERE user_id = ?
                    ORDER BY is_favorite DESC, created_at DESC
                """, (user_id,))

            queries = [dict(row) for row in cursor.fetchall()]
            conn.close()

            return queries

        except Exception as e:
            print(f"[ERROR] Error fetching saved queries: {e}")
            return []

    def get_favorites(self, user_id: int) -> List[Dict[str, Any]]:
        """Get user's favorite queries"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.row_factory = sqlite3.Row

            cursor.execute("""
                SELECT * FROM saved_queries
                WHERE user_id = ? AND is_favorite = 1
                ORDER BY created_at DESC
            """, (user_id,))

            favorites = [dict(row) for row in cursor.fetchall()]
            conn.close()

            return favorites

        except Exception as e:
            print(f"[ERROR] Error fetching favorites: {e}")
            return []

    def toggle_favorite(self, query_id: int, user_id: int) -> bool:
        """Toggle favorite status of a query"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE saved_queries
                SET is_favorite = NOT is_favorite,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND user_id = ?
            """, (query_id, user_id))

            conn.commit()
            conn.close()

            return True

        except Exception as e:
            print(f"[ERROR] Error toggling favorite: {e}")
            return False

    def delete_query(self, query_id: int, user_id: int) -> bool:
        """Delete a saved query"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                DELETE FROM saved_queries
                WHERE id = ? AND user_id = ?
            """, (query_id, user_id))

            conn.commit()
            conn.close()

            return True

        except Exception as e:
            print(f"[ERROR] Error deleting query: {e}")
            return False


# Initialize models on import
def init_models(db_path: str = "./data/database.db"):
    """Initialize all database models"""
    user_model = UserModel(db_path)
    return user_model


if __name__ == "__main__":
    # Test the models
    print("\n=== Testing Database Models ===\n")

    # Initialize
    user_model = UserModel()

    # Create test user
    user_id = user_model.create_user(
        username="admin",
        email="admin@example.com",
        password="admin123",
        full_name="Admin User",
        role="admin"
    )

    if user_id:
        print(f"✓ Test user created: ID {user_id}")

        # Test authentication
        user = user_model.authenticate_user("admin", "admin123")
        if user:
            print(f"✓ Authentication successful: {user['username']}")

        # Test query history
        history_model = QueryHistoryModel()
        query_id = history_model.add_query(
            user_id=user_id,
            natural_query="Show all users",
            sql_query="SELECT * FROM users",
            execution_time=0.05,
            result_count=10
        )
        print(f"✓ Query added to history: ID {query_id}")

        # Test saved queries
        saved_model = SavedQueryModel()
        saved_id = saved_model.save_query(
            user_id=user_id,
            name="All Users Query",
            natural_query="Show all users",
            sql_query="SELECT * FROM users",
            description="Retrieves all users from database",
            is_favorite=True
        )
        print(f"✓ Query saved: ID {saved_id}")

    print("\n=== Models Test Complete ===\n")
