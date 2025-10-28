"""
Database Handler Module
Manages database connections and query execution for MySQL and SQLite
"""

import sqlite3
import mysql.connector
try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    POSTGRESQL_AVAILABLE = True
except ImportError:
    POSTGRESQL_AVAILABLE = False
    print("[WARNING] PostgreSQL driver not available. Install with: pip install psycopg2-binary")

from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from .config_loader import get_config


class DatabaseHandler:
    """Handles database operations for MySQL, PostgreSQL, and SQLite"""

    def __init__(self):
        """Initialize database handler"""
        self.config = get_config()
        self.db_config = self.config.get_database_config()
        self.connection = None
        self.cursor = None
        self.db_type = self.db_config['type']

        print(f"Database type: {self.db_type}")

    def connect(self) -> bool:
        """
        Establish database connection

        Returns:
            True if connection successful, False otherwise
        """
        try:
            if self.db_type == 'sqlite':
                db_path = self.db_config['config'].get('database_path', './data/database.db')

                # Create directory if it doesn't exist
                Path(db_path).parent.mkdir(parents=True, exist_ok=True)

                # check_same_thread=False allows SQLite to be used by multiple threads in Flask
                self.connection = sqlite3.connect(db_path, check_same_thread=False)
                self.cursor = self.connection.cursor()
                print(f"Connected to SQLite database: {db_path}")

            elif self.db_type == 'mysql':
                config = self.db_config['config']
                self.connection = mysql.connector.connect(
                    host=config.get('host', 'localhost'),
                    port=config.get('port', 3306),
                    database=config.get('database'),
                    user=config.get('user', 'root'),
                    password=config.get('password', '')
                )
                self.cursor = self.connection.cursor(dictionary=True)
                print(f"Connected to MySQL database: {config.get('database')}")

            elif self.db_type == 'postgresql':
                if not POSTGRESQL_AVAILABLE:
                    print("[ERROR] PostgreSQL driver not available. Install with: pip install psycopg2-binary")
                    return False

                config = self.db_config['config']
                self.connection = psycopg2.connect(
                    host=config.get('host', 'localhost'),
                    port=config.get('port', 5432),
                    database=config.get('database'),
                    user=config.get('user', 'postgres'),
                    password=config.get('password', '')
                )
                self.cursor = self.connection.cursor(cursor_factory=RealDictCursor)
                print(f"Connected to PostgreSQL database: {config.get('database')}")

            else:
                print(f"Unsupported database type: {self.db_type}")
                return False

            return True

        except Exception as e:
            print(f"Error connecting to database: {e}")
            return False

    def disconnect(self):
        """Close database connection"""
        try:
            if self.cursor:
                self.cursor.close()
            if self.connection:
                self.connection.close()
            print("Database connection closed")
        except Exception as e:
            print(f"Error closing database connection: {e}")

    def execute_query(self, sql_query: str, params: Tuple = None) -> Optional[List[Dict[str, Any]]]:
        """
        Execute SQL query and return results

        Args:
            sql_query: SQL query to execute
            params: Optional query parameters

        Returns:
            List of result rows as dictionaries, or None if error
        """
        if not self.connection:
            print("No database connection. Call connect() first.")
            return None

        try:
            print(f"Executing query: {sql_query}")

            if params:
                self.cursor.execute(sql_query, params)
            else:
                self.cursor.execute(sql_query)

            # Check if query returns results (SELECT queries)
            if sql_query.strip().upper().startswith('SELECT'):
                if self.db_type == 'sqlite':
                    # Convert SQLite results to list of dictionaries
                    columns = [description[0] for description in self.cursor.description]
                    results = [dict(zip(columns, row)) for row in self.cursor.fetchall()]
                elif self.db_type == 'postgresql':
                    # PostgreSQL with RealDictCursor returns dictionaries
                    results = [dict(row) for row in self.cursor.fetchall()]
                else:
                    # MySQL already returns dictionaries
                    results = self.cursor.fetchall()

                print(f"Query returned {len(results)} rows")
                return results
            else:
                # For INSERT, UPDATE queries
                self.connection.commit()
                affected_rows = self.cursor.rowcount
                print(f"Query executed successfully. {affected_rows} rows affected.")
                return [{'affected_rows': affected_rows, 'message': 'Success'}]

        except Exception as e:
            print(f"Error executing query: {e}")
            self.connection.rollback()
            return None

    def get_schema_info(self) -> Dict[str, List[Dict[str, str]]]:
        """
        Get database schema information

        Returns:
            Dictionary mapping table names to list of column info dicts {name, type}
        """
        schema_info = {}

        try:
            if self.db_type == 'sqlite':
                # Get all tables
                self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
                tables = [row[0] for row in self.cursor.fetchall()]

                # Get columns for each table
                for table in tables:
                    self.cursor.execute(f"PRAGMA table_info({table});")
                    # PRAGMA table_info returns: cid, name, type, notnull, default, pk
                    columns = [{"name": row[1], "type": row[2]} for row in self.cursor.fetchall()]
                    schema_info[table] = columns

            elif self.db_type == 'mysql':
                # Get all tables
                self.cursor.execute("SHOW TABLES;")
                tables = [list(row.values())[0] for row in self.cursor.fetchall()]

                # Get columns for each table
                for table in tables:
                    self.cursor.execute(f"DESCRIBE {table};")
                    columns = [{"name": row['Field'], "type": row['Type']} for row in self.cursor.fetchall()]
                    schema_info[table] = columns

            elif self.db_type == 'postgresql':
                # Get all tables from public schema
                self.cursor.execute("""
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = 'public' AND table_type = 'BASE TABLE';
                """)
                tables = [row['table_name'] for row in self.cursor.fetchall()]

                # Get columns for each table
                for table in tables:
                    self.cursor.execute("""
                        SELECT column_name, data_type
                        FROM information_schema.columns
                        WHERE table_name = %s AND table_schema = 'public'
                        ORDER BY ordinal_position;
                    """, (table,))
                    columns = [{"name": row['column_name'], "type": row['data_type']} for row in self.cursor.fetchall()]
                    schema_info[table] = columns

            # Add database type to schema_info for database-agnostic query generation
            schema_info['__db_type__'] = self.db_type

            print(f"Retrieved schema for {len(schema_info) - 1} tables (db_type: {self.db_type})")
            return schema_info

        except Exception as e:
            print(f"Error getting schema info: {e}")
            return {}

    def create_sample_tables(self):
        """Create sample tables for testing"""
        try:
            # Users table
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Orders table
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    product_name TEXT NOT NULL,
                    quantity INTEGER DEFAULT 1,
                    price REAL NOT NULL,
                    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id)
                )
            """)

            # Products table
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    category TEXT,
                    price REAL NOT NULL,
                    stock INTEGER DEFAULT 0
                )
            """)

            self.connection.commit()
            print("Sample tables created successfully!")

        except Exception as e:
            print(f"Error creating sample tables: {e}")

    def insert_sample_data(self):
        """Insert sample data for testing"""
        try:
            # Sample users
            users = [
                ("John Doe", "john@example.com"),
                ("Jane Smith", "jane@example.com"),
                ("Bob Johnson", "bob@example.com")
            ]

            for user in users:
                self.cursor.execute(
                    "INSERT OR IGNORE INTO users (name, email) VALUES (?, ?)",
                    user
                )

            # Sample products
            products = [
                ("Laptop", "Electronics", 999.99, 10),
                ("Mouse", "Electronics", 29.99, 50),
                ("Keyboard", "Electronics", 79.99, 30),
                ("Monitor", "Electronics", 299.99, 15)
            ]

            for product in products:
                self.cursor.execute(
                    "INSERT OR IGNORE INTO products (name, category, price, stock) VALUES (?, ?, ?, ?)",
                    product
                )

            # Sample orders
            orders = [
                (1, "Laptop", 1, 999.99),
                (1, "Mouse", 2, 29.99),
                (2, "Keyboard", 1, 79.99),
                (3, "Monitor", 1, 299.99)
            ]

            for order in orders:
                self.cursor.execute(
                    "INSERT INTO orders (user_id, product_name, quantity, price) VALUES (?, ?, ?, ?)",
                    order
                )

            self.connection.commit()
            print("Sample data inserted successfully!")

        except Exception as e:
            print(f"Error inserting sample data: {e}")


def test_database():
    """Test the database handler"""
    db = DatabaseHandler()

    print("\n=== Database Handler Test ===\n")

    # Connect
    if db.connect():
        # Create sample tables and data
        db.create_sample_tables()
        db.insert_sample_data()

        # Get schema
        schema = db.get_schema_info()
        print(f"\nDatabase Schema: {schema}")

        # Test query
        results = db.execute_query("SELECT * FROM users LIMIT 3;")
        if results:
            print(f"\nSample Users:")
            for row in results:
                print(f"  {row}")

        # Disconnect
        db.disconnect()
    else:
        print("Failed to connect to database")


if __name__ == "__main__":
    test_database()
