"""
Data Export & Sharing Manager
Handles exporting query results to multiple formats and managing shareable links
"""

import json
import csv
import io
import sqlite3
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import uuid
import secrets


class ExportManager:
    """Manage data exports and shareable links"""

    def __init__(self, db_path: str = './data/database.db'):
        self.db_path = db_path
        self.init_tables()

    def init_tables(self):
        """Initialize export-related tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Export history table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS export_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                export_uuid TEXT UNIQUE NOT NULL,
                user_id INTEGER NOT NULL,
                query_text TEXT NOT NULL,
                format TEXT NOT NULL,
                file_size INTEGER,
                row_count INTEGER,
                column_count INTEGER,
                file_path TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                downloaded INTEGER DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')

        # Shareable links table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS shareable_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                link_uuid TEXT UNIQUE NOT NULL,
                share_token TEXT UNIQUE NOT NULL,
                user_id INTEGER NOT NULL,
                query_text TEXT NOT NULL,
                results_json TEXT NOT NULL,
                format TEXT DEFAULT 'json',
                title TEXT,
                description TEXT,
                expires_at TIMESTAMP,
                view_count INTEGER DEFAULT 0,
                max_views INTEGER,
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')

        # Export settings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS export_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE NOT NULL,
                default_format TEXT DEFAULT 'csv',
                include_headers INTEGER DEFAULT 1,
                date_format TEXT DEFAULT 'YYYY-MM-DD',
                max_rows INTEGER DEFAULT 10000,
                auto_download INTEGER DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')

        conn.commit()
        conn.close()

    def export_to_csv(self, results: List[Dict[str, Any]], include_headers: bool = True) -> str:
        """Export results to CSV format"""
        if not results:
            return ""

        output = io.StringIO()

        # Get column names from first row
        fieldnames = list(results[0].keys())

        writer = csv.DictWriter(output, fieldnames=fieldnames)

        if include_headers:
            writer.writeheader()

        writer.writerows(results)

        return output.getvalue()

    def export_to_json(self, results: List[Dict[str, Any]], pretty: bool = True) -> str:
        """Export results to JSON format"""
        if pretty:
            return json.dumps(results, indent=2, default=str)
        return json.dumps(results, default=str)

    def export_to_sql(self, results: List[Dict[str, Any]], table_name: str = "exported_data") -> str:
        """Export results as SQL INSERT statements"""
        if not results:
            return ""

        sql_statements = []

        # Get column names
        columns = list(results[0].keys())
        columns_str = ", ".join(columns)

        # Generate INSERT statements
        for row in results:
            values = []
            for col in columns:
                value = row[col]
                if value is None:
                    values.append("NULL")
                elif isinstance(value, (int, float)):
                    values.append(str(value))
                else:
                    # Escape single quotes
                    escaped = str(value).replace("'", "''")
                    values.append(f"'{escaped}'")

            values_str = ", ".join(values)
            sql_statements.append(f"INSERT INTO {table_name} ({columns_str}) VALUES ({values_str});")

        return "\n".join(sql_statements)

    def export_to_excel_data(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Prepare data for Excel export (requires openpyxl on client side)
        Returns structured data that can be converted to Excel
        """
        if not results:
            return {"headers": [], "rows": []}

        headers = list(results[0].keys())
        rows = [[row.get(col, '') for col in headers] for row in results]

        return {
            "headers": headers,
            "rows": rows,
            "metadata": {
                "total_rows": len(rows),
                "total_columns": len(headers),
                "exported_at": datetime.now().isoformat()
            }
        }

    def create_export_record(self, user_id: int, query_text: str, results: List[Dict[str, Any]],
                           format: str) -> Dict[str, Any]:
        """Create a record of the export in history"""
        export_uuid = str(uuid.uuid4())

        # Calculate metadata
        row_count = len(results)
        column_count = len(results[0].keys()) if results else 0

        # Generate export based on format
        if format == 'csv':
            export_data = self.export_to_csv(results)
        elif format == 'json':
            export_data = self.export_to_json(results)
        elif format == 'sql':
            export_data = self.export_to_sql(results)
        elif format == 'excel':
            export_data = json.dumps(self.export_to_excel_data(results))
        else:
            export_data = self.export_to_json(results)

        file_size = len(export_data.encode('utf-8'))

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO export_history
            (export_uuid, user_id, query_text, format, file_size, row_count, column_count)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (export_uuid, user_id, query_text, format, file_size, row_count, column_count))

        conn.commit()
        conn.close()

        return {
            'export_uuid': export_uuid,
            'format': format,
            'file_size': file_size,
            'row_count': row_count,
            'column_count': column_count,
            'data': export_data
        }

    def get_export_history(self, user_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        """Get export history for a user"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT export_uuid, query_text, format, file_size, row_count,
                   column_count, created_at, downloaded
            FROM export_history
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT ?
        ''', (user_id, limit))

        exports = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return exports

    def create_shareable_link(self, user_id: int, query_text: str, results: List[Dict[str, Any]],
                             title: str = None, description: str = None,
                             expires_hours: int = 24, max_views: int = None) -> Dict[str, Any]:
        """Create a shareable link for query results"""
        link_uuid = str(uuid.uuid4())
        share_token = secrets.token_urlsafe(32)

        # Store results as JSON
        results_json = json.dumps(results, default=str)

        # Calculate expiration
        expires_at = None
        if expires_hours:
            expires_at = datetime.now() + timedelta(hours=expires_hours)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO shareable_links
            (link_uuid, share_token, user_id, query_text, results_json, title, description,
             expires_at, max_views)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (link_uuid, share_token, user_id, query_text, results_json, title, description,
              expires_at.isoformat() if expires_at else None, max_views))

        conn.commit()
        conn.close()

        return {
            'link_uuid': link_uuid,
            'share_token': share_token,
            'share_url': f"/share/{share_token}",
            'expires_at': expires_at.isoformat() if expires_at else None,
            'max_views': max_views
        }

    def get_shared_link(self, share_token: str) -> Optional[Dict[str, Any]]:
        """Get shared results by token"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM shareable_links
            WHERE share_token = ? AND is_active = 1
        ''', (share_token,))

        link = cursor.fetchone()

        if not link:
            conn.close()
            return None

        link_dict = dict(link)

        # Check expiration
        if link_dict['expires_at']:
            expires_at = datetime.fromisoformat(link_dict['expires_at'])
            if datetime.now() > expires_at:
                conn.close()
                return None

        # Check max views
        if link_dict['max_views'] and link_dict['view_count'] >= link_dict['max_views']:
            conn.close()
            return None

        # Increment view count
        cursor.execute('''
            UPDATE shareable_links
            SET view_count = view_count + 1
            WHERE share_token = ?
        ''', (share_token,))

        conn.commit()
        conn.close()

        # Parse results
        link_dict['results'] = json.loads(link_dict['results_json'])
        del link_dict['results_json']

        return link_dict

    def get_user_shared_links(self, user_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        """Get all shareable links created by user"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT link_uuid, share_token, title, description, view_count, max_views,
                   expires_at, is_active, created_at
            FROM shareable_links
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT ?
        ''', (user_id, limit))

        links = [dict(row) for row in cursor.fetchall()]
        conn.close()

        # Add share URLs
        for link in links:
            link['share_url'] = f"/share/{link['share_token']}"

        return links

    def deactivate_shared_link(self, user_id: int, link_uuid: str) -> Dict[str, Any]:
        """Deactivate a shareable link"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE shareable_links
            SET is_active = 0
            WHERE link_uuid = ? AND user_id = ?
        ''', (link_uuid, user_id))

        success = cursor.rowcount > 0
        conn.commit()
        conn.close()

        return {'success': success}

    def get_export_settings(self, user_id: int) -> Dict[str, Any]:
        """Get export settings for user"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM export_settings
            WHERE user_id = ?
        ''', (user_id,))

        settings = cursor.fetchone()

        if not settings:
            # Create default settings
            cursor.execute('''
                INSERT INTO export_settings (user_id)
                VALUES (?)
            ''', (user_id,))
            conn.commit()

            cursor.execute('''
                SELECT * FROM export_settings
                WHERE user_id = ?
            ''', (user_id,))

            settings = cursor.fetchone()

        conn.close()

        return dict(settings) if settings else {}

    def update_export_settings(self, user_id: int, settings: Dict[str, Any]) -> Dict[str, Any]:
        """Update export settings for user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Ensure user has settings record
        cursor.execute('''
            INSERT OR IGNORE INTO export_settings (user_id)
            VALUES (?)
        ''', (user_id,))

        # Update settings
        update_fields = []
        values = []

        allowed_fields = ['default_format', 'include_headers', 'date_format',
                         'max_rows', 'auto_download']

        for field in allowed_fields:
            if field in settings:
                update_fields.append(f"{field} = ?")
                values.append(settings[field])

        if update_fields:
            values.append(user_id)
            query = f"UPDATE export_settings SET {', '.join(update_fields)} WHERE user_id = ?"
            cursor.execute(query, values)

        conn.commit()
        conn.close()

        return {'success': True}

    def get_export_stats(self, user_id: int) -> Dict[str, Any]:
        """Get export statistics for user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Total exports
        cursor.execute('''
            SELECT COUNT(*) as total FROM export_history WHERE user_id = ?
        ''', (user_id,))
        total_exports = cursor.fetchone()[0]

        # Total rows exported
        cursor.execute('''
            SELECT SUM(row_count) as total FROM export_history WHERE user_id = ?
        ''', (user_id,))
        total_rows = cursor.fetchone()[0] or 0

        # Exports by format
        cursor.execute('''
            SELECT format, COUNT(*) as count
            FROM export_history
            WHERE user_id = ?
            GROUP BY format
        ''', (user_id,))
        by_format = {row[0]: row[1] for row in cursor.fetchall()}

        # Total shared links
        cursor.execute('''
            SELECT COUNT(*) as total FROM shareable_links WHERE user_id = ?
        ''', (user_id,))
        total_shares = cursor.fetchone()[0]

        # Active shared links
        cursor.execute('''
            SELECT COUNT(*) as total FROM shareable_links
            WHERE user_id = ? AND is_active = 1
        ''', (user_id,))
        active_shares = cursor.fetchone()[0]

        conn.close()

        return {
            'total_exports': total_exports,
            'total_rows_exported': total_rows,
            'exports_by_format': by_format,
            'total_shared_links': total_shares,
            'active_shared_links': active_shares
        }
