"""
Query Templates Module
Provides pre-built query templates for common use cases
"""

from typing import List, Dict, Optional
import sqlite3


class QueryTemplates:
    """Manage pre-built query templates"""

    # Predefined templates organized by category
    TEMPLATES = {
        "analytics": [
            {
                "id": "top_products",
                "name": "Top 10 Products by Sales",
                "description": "Shows the best-selling products",
                "natural_query": "Show me the top 10 products by sales",
                "sql_template": "SELECT product_name, SUM(quantity) as total_sold, SUM(price * quantity) as revenue FROM orders o JOIN products p ON o.product_id = p.id GROUP BY product_name ORDER BY revenue DESC LIMIT 10",
                "tags": ["sales", "products", "analytics"],
                "category": "analytics",
                "difficulty": "beginner"
            },
            {
                "id": "daily_sales",
                "name": "Daily Sales Report",
                "description": "Sales performance by day",
                "natural_query": "Show me daily sales for the last 30 days",
                "sql_template": "SELECT DATE(order_date) as date, COUNT(*) as orders, SUM(total_amount) as revenue FROM orders WHERE order_date >= DATE('now', '-30 days') GROUP BY DATE(order_date) ORDER BY date DESC",
                "tags": ["sales", "daily", "reports"],
                "category": "analytics",
                "difficulty": "beginner"
            },
            {
                "id": "revenue_by_region",
                "name": "Revenue by Region",
                "description": "Compare sales across different regions",
                "natural_query": "Show me revenue breakdown by region",
                "sql_template": "SELECT region, COUNT(DISTINCT customer_id) as customers, SUM(total_amount) as revenue FROM orders o JOIN customers c ON o.customer_id = c.id GROUP BY region ORDER BY revenue DESC",
                "tags": ["sales", "region", "geography"],
                "category": "analytics",
                "difficulty": "intermediate"
            }
        ],
        "customers": [
            {
                "id": "new_customers",
                "name": "New Customers This Week",
                "description": "Customers who joined in the last 7 days",
                "natural_query": "Show me new customers from this week",
                "sql_template": "SELECT * FROM customers WHERE created_at >= DATE('now', '-7 days') ORDER BY created_at DESC",
                "tags": ["customers", "new", "growth"],
                "category": "customers",
                "difficulty": "beginner"
            },
            {
                "id": "top_customers",
                "name": "Top 20 Customers by Spend",
                "description": "Best customers by total purchase value",
                "natural_query": "Who are my top 20 customers by total spending",
                "sql_template": "SELECT c.customer_name, c.email, COUNT(o.id) as order_count, SUM(o.total_amount) as lifetime_value FROM customers c JOIN orders o ON c.id = o.customer_id GROUP BY c.id ORDER BY lifetime_value DESC LIMIT 20",
                "tags": ["customers", "loyalty", "revenue"],
                "category": "customers",
                "difficulty": "intermediate"
            },
            {
                "id": "inactive_customers",
                "name": "Inactive Customers (60+ days)",
                "description": "Customers who haven't ordered recently",
                "natural_query": "Show me customers who haven't ordered in 60 days",
                "sql_template": "SELECT c.*, MAX(o.order_date) as last_order FROM customers c LEFT JOIN orders o ON c.id = o.customer_id GROUP BY c.id HAVING last_order < DATE('now', '-60 days') OR last_order IS NULL ORDER BY last_order DESC",
                "tags": ["customers", "churn", "retention"],
                "category": "customers",
                "difficulty": "advanced"
            }
        ],
        "inventory": [
            {
                "id": "low_stock",
                "name": "Low Stock Alert",
                "description": "Products running low on inventory",
                "natural_query": "Show me products with low stock levels",
                "sql_template": "SELECT product_name, stock_quantity, reorder_level FROM products WHERE stock_quantity <= reorder_level ORDER BY stock_quantity ASC",
                "tags": ["inventory", "stock", "alerts"],
                "category": "inventory",
                "difficulty": "beginner"
            },
            {
                "id": "out_of_stock",
                "name": "Out of Stock Items",
                "description": "Products that are currently out of stock",
                "natural_query": "Which products are out of stock",
                "sql_template": "SELECT product_name, category, last_restocked FROM products WHERE stock_quantity = 0 ORDER BY last_restocked DESC",
                "tags": ["inventory", "stock", "critical"],
                "category": "inventory",
                "difficulty": "beginner"
            },
            {
                "id": "fast_moving",
                "name": "Fast-Moving Products",
                "description": "Products with highest turnover rate",
                "natural_query": "Show me the fastest selling products",
                "sql_template": "SELECT p.product_name, COUNT(oi.id) as times_sold, SUM(oi.quantity) as total_quantity FROM products p JOIN order_items oi ON p.id = oi.product_id WHERE oi.created_at >= DATE('now', '-30 days') GROUP BY p.id ORDER BY times_sold DESC LIMIT 20",
                "tags": ["inventory", "sales", "velocity"],
                "category": "inventory",
                "difficulty": "intermediate"
            }
        ],
        "operations": [
            {
                "id": "pending_orders",
                "name": "Pending Orders",
                "description": "Orders awaiting fulfillment",
                "natural_query": "Show me all pending orders",
                "sql_template": "SELECT o.*, c.customer_name FROM orders o JOIN customers c ON o.customer_id = c.id WHERE o.status = 'pending' ORDER BY o.order_date ASC",
                "tags": ["orders", "operations", "pending"],
                "category": "operations",
                "difficulty": "beginner"
            },
            {
                "id": "today_orders",
                "name": "Today's Orders",
                "description": "All orders placed today",
                "natural_query": "Show me orders from today",
                "sql_template": "SELECT * FROM orders WHERE DATE(order_date) = DATE('now') ORDER BY order_date DESC",
                "tags": ["orders", "daily", "operations"],
                "category": "operations",
                "difficulty": "beginner"
            },
            {
                "id": "avg_order_value",
                "name": "Average Order Value Trend",
                "description": "Track average order value over time",
                "natural_query": "What is the average order value by month",
                "sql_template": "SELECT strftime('%Y-%m', order_date) as month, COUNT(*) as orders, AVG(total_amount) as avg_order_value, SUM(total_amount) as total_revenue FROM orders GROUP BY month ORDER BY month DESC LIMIT 12",
                "tags": ["orders", "analytics", "kpi"],
                "category": "operations",
                "difficulty": "intermediate"
            }
        ],
        "finance": [
            {
                "id": "monthly_revenue",
                "name": "Monthly Revenue Report",
                "description": "Revenue breakdown by month",
                "natural_query": "Show me revenue by month for this year",
                "sql_template": "SELECT strftime('%Y-%m', order_date) as month, COUNT(*) as orders, SUM(total_amount) as revenue FROM orders WHERE strftime('%Y', order_date) = strftime('%Y', 'now') GROUP BY month ORDER BY month DESC",
                "tags": ["finance", "revenue", "monthly"],
                "category": "finance",
                "difficulty": "beginner"
            },
            {
                "id": "payment_methods",
                "name": "Payment Method Distribution",
                "description": "Breakdown of payment methods used",
                "natural_query": "Show me payment method usage",
                "sql_template": "SELECT payment_method, COUNT(*) as transactions, SUM(total_amount) as total_value FROM orders GROUP BY payment_method ORDER BY transactions DESC",
                "tags": ["finance", "payments", "methods"],
                "category": "finance",
                "difficulty": "beginner"
            }
        ]
    }

    def __init__(self, db_path: str = './data/database.db'):
        """Initialize query templates manager"""
        self.db_path = db_path
        self._create_templates_table()

    def _create_templates_table(self):
        """Create table to store custom user templates"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS query_templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                template_id TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                natural_query TEXT NOT NULL,
                sql_template TEXT NOT NULL,
                category TEXT DEFAULT 'custom',
                tags TEXT,
                difficulty TEXT DEFAULT 'beginner',
                is_public INTEGER DEFAULT 0,
                usage_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        conn.commit()
        conn.close()

    def get_all_templates(self, category: Optional[str] = None) -> List[Dict]:
        """Get all predefined templates, optionally filtered by category"""
        if category:
            return self.TEMPLATES.get(category, [])

        # Return all templates
        all_templates = []
        for cat_templates in self.TEMPLATES.values():
            all_templates.extend(cat_templates)

        return all_templates

    def get_categories(self) -> List[str]:
        """Get list of all template categories"""
        return list(self.TEMPLATES.keys())

    def get_template_by_id(self, template_id: str) -> Optional[Dict]:
        """Get a specific template by ID"""
        for templates in self.TEMPLATES.values():
            for template in templates:
                if template['id'] == template_id:
                    return template
        return None

    def search_templates(self, query: str) -> List[Dict]:
        """Search templates by name, description, or tags"""
        query = query.lower()
        results = []

        for templates in self.TEMPLATES.values():
            for template in templates:
                # Search in name, description, and tags
                if (query in template['name'].lower() or
                    query in template['description'].lower() or
                    any(query in tag for tag in template['tags'])):
                    results.append(template)

        return results

    def save_custom_template(self, user_id: int, template_data: Dict) -> bool:
        """Save a custom user template"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO query_templates
                (user_id, template_id, name, description, natural_query, sql_template, category, tags, difficulty, is_public)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                user_id,
                template_data.get('id', f"custom_{user_id}_{template_data['name'].lower().replace(' ', '_')}"),
                template_data['name'],
                template_data.get('description', ''),
                template_data['natural_query'],
                template_data['sql_template'],
                template_data.get('category', 'custom'),
                ','.join(template_data.get('tags', [])),
                template_data.get('difficulty', 'beginner'),
                template_data.get('is_public', 0)
            ))

            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error saving template: {e}")
            return False

    def get_user_templates(self, user_id: int) -> List[Dict]:
        """Get all custom templates created by a user"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM query_templates
            WHERE user_id = ? OR is_public = 1
            ORDER BY usage_count DESC, created_at DESC
        """, (user_id,))

        templates = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return templates

    def increment_usage(self, template_id: str):
        """Increment usage counter for analytics"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE query_templates
                SET usage_count = usage_count + 1
                WHERE template_id = ?
            """, (template_id,))

            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Error incrementing usage: {e}")

    def get_popular_templates(self, limit: int = 10) -> List[Dict]:
        """Get most used templates"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM query_templates
            WHERE is_public = 1
            ORDER BY usage_count DESC
            LIMIT ?
        """, (limit,))

        templates = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return templates

    @staticmethod
    def generate_dynamic_templates(schema_info: Dict[str, List[Dict[str, str]]], db_type: str = 'sqlite') -> List[Dict]:
        """
        Generate query templates dynamically based on database schema

        Args:
            schema_info: Dictionary mapping table names to list of column info
            db_type: Database type (sqlite, mysql, postgresql)

        Returns:
            List of dynamically generated query templates
        """
        templates = []

        if not schema_info or not isinstance(schema_info, dict):
            return templates

        # Helper function to identify numeric columns
        def is_numeric_column(col_type: str) -> bool:
            col_type_lower = col_type.lower()
            return any(t in col_type_lower for t in ['int', 'float', 'double', 'decimal', 'numeric', 'real', 'number'])

        # Helper function to identify date columns
        def is_date_column(col_name: str, col_type: str) -> bool:
            col_name_lower = col_name.lower()
            col_type_lower = col_type.lower()
            return ('date' in col_name_lower or 'time' in col_name_lower or
                    'created' in col_name_lower or 'updated' in col_name_lower or
                    'date' in col_type_lower or 'time' in col_type_lower)

        # Helper function to identify ID columns
        def is_id_column(col_name: str) -> bool:
            col_name_lower = col_name.lower()
            return col_name_lower == 'id' or col_name_lower.endswith('_id')

        # Get table names
        table_names = list(schema_info.keys())

        # Skip system tables
        system_tables = ['sqlite_sequence', 'query_history', 'saved_queries', 'user_connections',
                        'query_templates', 'users', 'dashboards', 'dashboard_widgets',
                        'scheduled_queries', 'query_schedules', 'subscriptions']
        table_names = [t for t in table_names if t not in system_tables]

        if not table_names:
            return templates

        # BASIC QUERIES
        # 1. View all records from each table
        for table in table_names[:5]:  # Limit to first 5 tables
            columns = schema_info[table]
            col_names = [col['name'] for col in columns[:5]]  # First 5 columns

            # Debug: Log columns being used
            print(f"[TEMPLATE DEBUG] Table '{table}' has columns: {col_names}")

            templates.append({
                'id': f'view_all_{table}',
                'name': f'View All {table.replace("_", " ").title()}',
                'description': f'Retrieve all records from {table}',
                'natural_query': f'Show all {table}',
                'sql_template': f'SELECT * FROM {table} LIMIT 100;',
                'category': 'basic',
                'tags': ['select', 'view', table],
                'difficulty': 'beginner'
            })

            # 2. Select specific columns (using schema-validated columns)
            if len(columns) >= 2:
                # Get column names from schema - these are guaranteed to exist
                col_names = [col['name'] for col in columns[:5]]  # First 5 columns
                columns_str = ', '.join(col_names)

                templates.append({
                    'id': f'select_columns_{table}',
                    'name': f'View Key Details from {table.replace("_", " ").title()}',
                    'description': f'Show important information from {table}',
                    'natural_query': f'Show key information from {table}',
                    'sql_template': f'SELECT {columns_str} FROM {table} LIMIT 100;',
                    'category': 'basic',
                    'tags': ['select', 'columns', table],
                    'difficulty': 'beginner'
                })

            # 3. Select top records with ordering
            if len(columns) > 0:
                # Use first column for ordering (usually ID)
                first_col = columns[0]['name']
                templates.append({
                    'id': f'select_top_{table}',
                    'name': f'Top {table.replace("_", " ").title()} Records',
                    'description': f'Get first 10 records from {table}',
                    'natural_query': f'Show top 10 {table}',
                    'sql_template': f'SELECT * FROM {table} ORDER BY {first_col} LIMIT 10;',
                    'category': 'basic',
                    'tags': ['select', 'top', table],
                    'difficulty': 'beginner'
                })

        # COUNT QUERIES
        for table in table_names[:5]:
            templates.append({
                'id': f'count_{table}',
                'name': f'Count {table.replace("_", " ").title()}',
                'description': f'Get total number of records in {table}',
                'natural_query': f'How many {table} are there',
                'sql_template': f'SELECT COUNT(*) as total FROM {table};',
                'category': 'analytics',
                'tags': ['count', 'aggregate', table],
                'difficulty': 'beginner'
            })

        # AGGREGATION QUERIES - find numeric columns
        for table in table_names[:3]:
            columns = schema_info[table]
            numeric_cols = [col for col in columns if is_numeric_column(col['type']) and not is_id_column(col['name'])]

            if numeric_cols:
                col = numeric_cols[0]
                col_name = col['name']

                # SUM
                templates.append({
                    'id': f'sum_{table}_{col_name}',
                    'name': f'Total {col_name.replace("_", " ").title()} in {table.replace("_", " ").title()}',
                    'description': f'Calculate total {col_name} from {table}',
                    'natural_query': f'What is the total {col_name} in {table}',
                    'sql_template': f'SELECT SUM({col_name}) as total_{col_name} FROM {table};',
                    'category': 'analytics',
                    'tags': ['sum', 'aggregate', table],
                    'difficulty': 'beginner'
                })

                # AVG
                templates.append({
                    'id': f'avg_{table}_{col_name}',
                    'name': f'Average {col_name.replace("_", " ").title()} in {table.replace("_", " ").title()}',
                    'description': f'Calculate average {col_name} from {table}',
                    'natural_query': f'What is the average {col_name} in {table}',
                    'sql_template': f'SELECT AVG({col_name}) as avg_{col_name} FROM {table};',
                    'category': 'analytics',
                    'tags': ['average', 'aggregate', table],
                    'difficulty': 'beginner'
                })

        # GROUP BY QUERIES - find potential grouping columns
        for table in table_names[:3]:
            columns = schema_info[table]

            # Find text/category columns for grouping
            grouping_cols = [col for col in columns
                           if not is_numeric_column(col['type'])
                           and not is_date_column(col['name'], col['type'])
                           and not is_id_column(col['name'])]

            if grouping_cols:
                group_col = grouping_cols[0]['name']

                templates.append({
                    'id': f'group_by_{table}_{group_col}',
                    'name': f'Count {table.replace("_", " ").title()} by {group_col.replace("_", " ").title()}',
                    'description': f'Group {table} records by {group_col}',
                    'natural_query': f'Show me {table} grouped by {group_col}',
                    'sql_template': f'SELECT {group_col}, COUNT(*) as count FROM {table} GROUP BY {group_col} ORDER BY count DESC;',
                    'category': 'analytics',
                    'tags': ['group by', 'count', table],
                    'difficulty': 'intermediate'
                })

        # WHERE QUERIES - find date columns for filtering
        for table in table_names[:3]:
            columns = schema_info[table]
            date_cols = [col for col in columns if is_date_column(col['name'], col['type'])]

            if date_cols:
                date_col = date_cols[0]['name']

                if db_type == 'sqlite':
                    date_filter = f"DATE('now', '-7 days')"
                elif db_type == 'mysql':
                    date_filter = "DATE_SUB(NOW(), INTERVAL 7 DAY)"
                elif db_type == 'postgresql':
                    date_filter = "CURRENT_DATE - INTERVAL '7 days'"
                else:
                    date_filter = "DATE('now', '-7 days')"

                templates.append({
                    'id': f'recent_{table}',
                    'name': f'Recent {table.replace("_", " ").title()} (Last 7 Days)',
                    'description': f'Get {table} from last 7 days',
                    'natural_query': f'Show me recent {table} from the last week',
                    'sql_template': f'SELECT * FROM {table} WHERE {date_col} >= {date_filter} ORDER BY {date_col} DESC LIMIT 100;',
                    'category': 'filters',
                    'tags': ['where', 'date', table],
                    'difficulty': 'intermediate'
                })

        # JOIN QUERIES - find foreign key relationships
        for table in table_names[:2]:
            columns = schema_info[table]
            fk_cols = [col for col in columns if col['name'].endswith('_id') and col['name'] != 'id']

            if fk_cols:
                fk_col = fk_cols[0]['name']
                # Guess the related table name (e.g., user_id -> users)
                related_table = fk_col.replace('_id', '') + 's'

                if related_table in table_names:
                    templates.append({
                        'id': f'join_{table}_{related_table}',
                        'name': f'{table.replace("_", " ").title()} with {related_table.replace("_", " ").title()}',
                        'description': f'Join {table} and {related_table}',
                        'natural_query': f'Show {table} with {related_table}',
                        'sql_template': f'SELECT * FROM {table} INNER JOIN {related_table} ON {table}.{fk_col} = {related_table}.id LIMIT 100;',
                        'category': 'joins',
                        'tags': ['join', 'inner join', table, related_table],
                        'difficulty': 'intermediate'
                    })

        return templates


# Template metadata
TEMPLATE_METADATA = {
    "total_templates": sum(len(templates) for templates in QueryTemplates.TEMPLATES.values()),
    "categories": list(QueryTemplates.TEMPLATES.keys()),
    "difficulty_levels": ["beginner", "intermediate", "advanced"],
    "version": "1.0.0"
}
