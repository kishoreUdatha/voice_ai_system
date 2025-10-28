"""
Database Connection Manager
Allows users to connect to their own databases with secure credential storage
"""

import sqlite3
import json
import base64
from typing import Optional, List, Dict, Any
from pathlib import Path
from cryptography.fernet import Fernet
import os

# Import database drivers
import mysql.connector
try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    POSTGRESQL_AVAILABLE = True
except ImportError:
    POSTGRESQL_AVAILABLE = False


class CredentialEncryption:
    """Encrypt and decrypt database credentials"""

    def __init__(self):
        """Initialize encryption with key"""
        # In production, store this key in environment variable or secrets manager
        self.key = self._get_or_create_key()
        self.cipher = Fernet(self.key)

    def _get_or_create_key(self) -> bytes:
        """Get or create encryption key"""
        key_file = Path("./data/.encryption_key")
        key_file.parent.mkdir(parents=True, exist_ok=True)

        if key_file.exists():
            return key_file.read_bytes()
        else:
            key = Fernet.generate_key()
            key_file.write_bytes(key)
            # Set file permissions (read-only for owner)
            try:
                os.chmod(key_file, 0o600)
            except:
                pass  # Windows doesn't support chmod
            return key

    def encrypt(self, data: str) -> str:
        """Encrypt sensitive data"""
        if not data:
            return ""
        encrypted = self.cipher.encrypt(data.encode())
        return base64.b64encode(encrypted).decode()

    def decrypt(self, encrypted_data: str) -> str:
        """Decrypt sensitive data"""
        if not encrypted_data:
            return ""
        decoded = base64.b64decode(encrypted_data.encode())
        decrypted = self.cipher.decrypt(decoded)
        return decrypted.decode()


class UserDatabaseConnection:
    """Manage user database connections"""

    def __init__(self, db_path: str = "./data/database.db"):
        """Initialize connection manager"""
        self.db_path = db_path
        self.encryption = CredentialEncryption()
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_table()

    def _get_connection(self):
        """Get database connection"""
        return sqlite3.connect(self.db_path)

    def _init_table(self):
        """Initialize user_connections table"""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_connections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                connection_name TEXT NOT NULL,
                db_type TEXT NOT NULL,
                host TEXT,
                port INTEGER,
                database_name TEXT,
                username TEXT,
                password_encrypted TEXT,
                is_default INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1,
                last_tested TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                UNIQUE(user_id, connection_name)
            )
        """)

        conn.commit()
        conn.close()
        print("[OK] User connections table initialized")

    def add_connection(
        self,
        user_id: int,
        connection_name: str,
        db_type: str,
        host: str = None,
        port: int = None,
        database_name: str = None,
        username: str = None,
        password: str = None,
        is_default: bool = False
    ) -> Optional[int]:
        """
        Add a new database connection for user

        Args:
            user_id: User ID
            connection_name: Friendly name for the connection
            db_type: Database type (sqlite, mysql, postgresql)
            host: Database host
            port: Database port
            database_name: Database name
            username: Database username
            password: Database password (will be encrypted)
            is_default: Set as default connection

        Returns:
            Connection ID if successful
        """
        try:
            # Encrypt password
            password_encrypted = self.encryption.encrypt(password) if password else ""

            conn = self._get_connection()
            cursor = conn.cursor()

            # If setting as default, unset other defaults
            if is_default:
                cursor.execute("""
                    UPDATE user_connections
                    SET is_default = 0
                    WHERE user_id = ?
                """, (user_id,))

            # Delete any inactive connections with the same name to allow reuse
            cursor.execute("""
                DELETE FROM user_connections
                WHERE user_id = ? AND connection_name = ? AND is_active = 0
            """, (user_id, connection_name))

            cursor.execute("""
                INSERT INTO user_connections
                (user_id, connection_name, db_type, host, port, database_name,
                 username, password_encrypted, is_default)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (user_id, connection_name, db_type, host, port, database_name,
                  username, password_encrypted, int(is_default)))

            connection_id = cursor.lastrowid
            conn.commit()
            conn.close()

            print(f"[OK] Connection added: {connection_name} (ID: {connection_id})")
            return connection_id

        except sqlite3.IntegrityError as e:
            print(f"[ERROR] Connection name already exists: {e}")
            return None
        except Exception as e:
            print(f"[ERROR] Failed to add connection: {e}")
            return None

    def update_connection(
        self,
        connection_id: int,
        user_id: int,
        connection_name: str,
        db_type: str,
        host: str = None,
        port: int = None,
        database_name: str = None,
        username: str = None,
        password: str = None,
        is_default: bool = False
    ) -> bool:
        """
        Update an existing database connection

        Args:
            connection_id: Connection ID to update
            user_id: User ID (for verification)
            connection_name: Friendly name for the connection
            db_type: Database type (sqlite, mysql, postgresql)
            host: Database host
            port: Database port
            database_name: Database name
            username: Database username
            password: Database password (will be encrypted, empty string to keep existing)
            is_default: Set as default connection

        Returns:
            True if successful, False otherwise
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # Verify connection belongs to user
            cursor.execute("""
                SELECT id FROM user_connections
                WHERE id = ? AND user_id = ? AND is_active = 1
            """, (connection_id, user_id))

            if not cursor.fetchone():
                print(f"[ERROR] Connection {connection_id} not found for user {user_id}")
                conn.close()
                return False

            # If setting as default, unset other defaults
            if is_default:
                cursor.execute("""
                    UPDATE user_connections
                    SET is_default = 0
                    WHERE user_id = ? AND id != ?
                """, (user_id, connection_id))

            # Build update query based on whether password is provided
            if password and password.strip():
                # Encrypt new password
                password_encrypted = self.encryption.encrypt(password)
                cursor.execute("""
                    UPDATE user_connections
                    SET connection_name = ?, db_type = ?, host = ?, port = ?,
                        database_name = ?, username = ?, password_encrypted = ?,
                        is_default = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ? AND user_id = ?
                """, (connection_name, db_type, host, port, database_name,
                      username, password_encrypted, int(is_default), connection_id, user_id))
            else:
                # Keep existing password
                cursor.execute("""
                    UPDATE user_connections
                    SET connection_name = ?, db_type = ?, host = ?, port = ?,
                        database_name = ?, username = ?, is_default = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ? AND user_id = ?
                """, (connection_name, db_type, host, port, database_name,
                      username, int(is_default), connection_id, user_id))

            conn.commit()
            conn.close()

            print(f"[OK] Connection updated: {connection_name} (ID: {connection_id})")
            return True

        except sqlite3.IntegrityError as e:
            print(f"[ERROR] Connection name already exists: {e}")
            return False
        except Exception as e:
            print(f"[ERROR] Failed to update connection: {e}")
            return False

    def get_user_connections(self, user_id: int) -> List[Dict[str, Any]]:
        """Get all connections for a user"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.row_factory = sqlite3.Row

            cursor.execute("""
                SELECT id, user_id, connection_name, db_type, host, port,
                       database_name, username, is_default, is_active,
                       last_tested, created_at, updated_at
                FROM user_connections
                WHERE user_id = ? AND is_active = 1
                ORDER BY is_default DESC, connection_name
            """, (user_id,))

            connections = [dict(row) for row in cursor.fetchall()]
            conn.close()

            return connections

        except Exception as e:
            print(f"[ERROR] Failed to get connections: {e}")
            return []

    def get_connection_by_id(self, connection_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        """Get connection details with decrypted password"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.row_factory = sqlite3.Row

            cursor.execute("""
                SELECT * FROM user_connections
                WHERE id = ? AND user_id = ? AND is_active = 1
            """, (connection_id, user_id))

            row = cursor.fetchone()
            conn.close()

            if not row:
                return None

            connection = dict(row)
            # Decrypt password
            if connection.get('password_encrypted'):
                connection['password'] = self.encryption.decrypt(connection['password_encrypted'])
            else:
                connection['password'] = ""

            # Remove encrypted password from response
            connection.pop('password_encrypted', None)

            return connection

        except Exception as e:
            print(f"[ERROR] Failed to get connection: {e}")
            return None

    def get_default_connection(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get user's default connection"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.row_factory = sqlite3.Row

            cursor.execute("""
                SELECT * FROM user_connections
                WHERE user_id = ? AND is_default = 1 AND is_active = 1
            """, (user_id,))

            row = cursor.fetchone()
            conn.close()

            if not row:
                return None

            connection = dict(row)
            # Decrypt password
            if connection.get('password_encrypted'):
                connection['password'] = self.encryption.decrypt(connection['password_encrypted'])

            connection.pop('password_encrypted', None)
            return connection

        except Exception as e:
            print(f"[ERROR] Failed to get default connection: {e}")
            return None

    def test_connection(self, connection_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Test database connection

        Returns:
            Dict with success status and message
        """
        db_type = connection_config.get('db_type')

        try:
            if db_type == 'sqlite':
                db_path = connection_config.get('database_name', './data/database.db')
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                conn.close()
                return {
                    'success': True,
                    'message': 'Connection successful',
                    'db_type': 'sqlite'
                }

            elif db_type == 'mysql':
                # Convert port to int, use default if empty/None
                port = connection_config.get('port')
                if port == '' or port is None:
                    port = 3306
                else:
                    port = int(port)

                conn = mysql.connector.connect(
                    host=connection_config.get('host', 'localhost'),
                    port=port,
                    database=connection_config.get('database_name'),
                    user=connection_config.get('username'),
                    password=connection_config.get('password', ''),
                    connect_timeout=5
                )
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                conn.close()
                return {
                    'success': True,
                    'message': 'Connection successful',
                    'db_type': 'mysql'
                }

            elif db_type == 'postgresql':
                if not POSTGRESQL_AVAILABLE:
                    return {
                        'success': False,
                        'message': 'PostgreSQL driver not installed',
                        'error': 'Install with: pip install psycopg2-binary'
                    }

                # Convert port to int, use default if empty/None
                port = connection_config.get('port')
                if port == '' or port is None:
                    port = 5432
                else:
                    port = int(port)

                conn = psycopg2.connect(
                    host=connection_config.get('host', 'localhost'),
                    port=port,
                    database=connection_config.get('database_name'),
                    user=connection_config.get('username'),
                    password=connection_config.get('password', ''),
                    connect_timeout=5
                )
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                conn.close()
                return {
                    'success': True,
                    'message': 'Connection successful',
                    'db_type': 'postgresql'
                }

            else:
                return {
                    'success': False,
                    'message': f'Unsupported database type: {db_type}'
                }

        except Exception as e:
            return {
                'success': False,
                'message': 'Connection failed',
                'error': str(e)
            }

    def update_last_tested(self, connection_id: int, user_id: int):
        """Update last tested timestamp"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE user_connections
                SET last_tested = CURRENT_TIMESTAMP
                WHERE id = ? AND user_id = ?
            """, (connection_id, user_id))

            conn.commit()
            conn.close()
        except Exception as e:
            print(f"[ERROR] Failed to update last_tested: {e}")

    def set_default_connection(self, connection_id: int, user_id: int) -> bool:
        """Set a connection as default"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # Unset all defaults for this user
            cursor.execute("""
                UPDATE user_connections
                SET is_default = 0
                WHERE user_id = ?
            """, (user_id,))

            # Set new default
            cursor.execute("""
                UPDATE user_connections
                SET is_default = 1
                WHERE id = ? AND user_id = ?
            """, (connection_id, user_id))

            conn.commit()
            conn.close()
            return True

        except Exception as e:
            print(f"[ERROR] Failed to set default connection: {e}")
            return False

    def delete_connection(self, connection_id: int, user_id: int) -> bool:
        """Delete (deactivate) a connection"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE user_connections
                SET is_active = 0
                WHERE id = ? AND user_id = ?
            """, (connection_id, user_id))

            conn.commit()
            conn.close()
            return True

        except Exception as e:
            print(f"[ERROR] Failed to delete connection: {e}")
            return False


class DynamicDatabaseHandler:
    """Dynamic database handler that uses user-specific connections"""

    def __init__(self, connection_config: Dict[str, Any]):
        """Initialize with connection configuration"""
        self.config = connection_config
        self.db_type = connection_config.get('db_type')
        self.connection = None
        self.cursor = None

    def connect(self) -> bool:
        """Establish database connection"""
        try:
            if self.db_type == 'sqlite':
                db_path = self.config.get('database_name', './data/database.db')
                self.connection = sqlite3.connect(db_path, check_same_thread=False)
                self.cursor = self.connection.cursor()
                return True

            elif self.db_type == 'mysql':
                # Convert port to int, use default if empty/None
                port = self.config.get('port')
                if port == '' or port is None:
                    port = 3306
                else:
                    port = int(port)

                self.connection = mysql.connector.connect(
                    host=self.config.get('host', 'localhost'),
                    port=port,
                    database=self.config.get('database_name'),
                    user=self.config.get('username'),
                    password=self.config.get('password', '')
                )
                self.cursor = self.connection.cursor(dictionary=True)
                return True

            elif self.db_type == 'postgresql':
                if not POSTGRESQL_AVAILABLE:
                    print("[ERROR] PostgreSQL driver not available")
                    return False

                # Convert port to int, use default if empty/None
                port = self.config.get('port')
                if port == '' or port is None:
                    port = 5432
                else:
                    port = int(port)

                self.connection = psycopg2.connect(
                    host=self.config.get('host', 'localhost'),
                    port=port,
                    database=self.config.get('database_name'),
                    user=self.config.get('username'),
                    password=self.config.get('password', '')
                )
                self.cursor = self.connection.cursor(cursor_factory=RealDictCursor)
                return True

            return False

        except Exception as e:
            print(f"[ERROR] Connection failed: {e}")
            return False

    def disconnect(self):
        """Close database connection"""
        try:
            if self.cursor:
                self.cursor.close()
            if self.connection:
                self.connection.close()
        except Exception as e:
            print(f"[ERROR] Disconnect failed: {e}")

    def execute_query(self, sql_query: str) -> Optional[List[Dict[str, Any]]]:
        """Execute SQL query and return results"""
        if not self.connection:
            if not self.connect():
                return None

        try:
            self.cursor.execute(sql_query)

            if sql_query.strip().upper().startswith('SELECT'):
                if self.db_type == 'sqlite':
                    columns = [description[0] for description in self.cursor.description]
                    results = [dict(zip(columns, row)) for row in self.cursor.fetchall()]
                elif self.db_type == 'postgresql':
                    results = [dict(row) for row in self.cursor.fetchall()]
                else:
                    results = self.cursor.fetchall()

                return results
            else:
                self.connection.commit()
                return [{'affected_rows': self.cursor.rowcount, 'message': 'Success'}]

        except Exception as e:
            print(f"[ERROR] Query execution failed: {e}")
            if self.connection:
                self.connection.rollback()
            return None

    def get_schema_info(self) -> Dict[str, List[Dict[str, str]]]:
        """Get database schema information"""
        if not self.connection:
            if not self.connect():
                return {}

        schema_info = {}

        try:
            if self.db_type == 'sqlite':
                self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
                tables = [row[0] for row in self.cursor.fetchall()]

                for table in tables:
                    self.cursor.execute(f"PRAGMA table_info({table});")
                    columns = [{"name": row[1], "type": row[2]} for row in self.cursor.fetchall()]
                    schema_info[table] = columns

            elif self.db_type == 'mysql':
                self.cursor.execute("SHOW TABLES;")
                tables = [list(row.values())[0] for row in self.cursor.fetchall()]

                for table in tables:
                    self.cursor.execute(f"DESCRIBE {table};")
                    columns = [{"name": row['Field'], "type": row['Type']} for row in self.cursor.fetchall()]
                    schema_info[table] = columns

            elif self.db_type == 'postgresql':
                self.cursor.execute("""
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = 'public' AND table_type = 'BASE TABLE';
                """)
                tables = [row['table_name'] for row in self.cursor.fetchall()]

                for table in tables:
                    self.cursor.execute("""
                        SELECT column_name, data_type
                        FROM information_schema.columns
                        WHERE table_name = %s AND table_schema = 'public'
                        ORDER BY ordinal_position;
                    """, (table,))
                    columns = [{"name": row['column_name'], "type": row['data_type']} for row in self.cursor.fetchall()]
                    schema_info[table] = columns

            return schema_info

        except Exception as e:
            print(f"[ERROR] Failed to get schema: {e}")
            return {}


if __name__ == "__main__":
    # Test the connection manager
    print("\n=== Testing Connection Manager ===\n")

    manager = UserDatabaseConnection()

    # Test adding a connection
    conn_id = manager.add_connection(
        user_id=1,
        connection_name="My Local DB",
        db_type="sqlite",
        database_name="./data/database.db",
        is_default=True
    )

    if conn_id:
        print(f"✓ Connection added: ID {conn_id}")

        # Get connections
        connections = manager.get_user_connections(1)
        print(f"✓ User has {len(connections)} connection(s)")

        # Test connection
        conn_config = manager.get_connection_by_id(conn_id, 1)
        if conn_config:
            result = manager.test_connection(conn_config)
            print(f"✓ Connection test: {result['message']}")

    print("\n=== Test Complete ===\n")
