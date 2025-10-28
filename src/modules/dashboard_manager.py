"""
Dashboard Manager Module
Handles dashboard creation, management, widget configuration, and sharing
"""

import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Optional, Any
import uuid


class DashboardManager:
    """Manage dashboards, widgets, and layouts"""

    # Default widget types available
    WIDGET_TYPES = {
        'table': {
            'name': 'Data Table',
            'description': 'Display query results in a table format',
            'icon': '📊',
            'default_size': {'width': 6, 'height': 4}
        },
        'chart_bar': {
            'name': 'Bar Chart',
            'description': 'Visualize data with vertical bars',
            'icon': '📊',
            'default_size': {'width': 6, 'height': 4}
        },
        'chart_line': {
            'name': 'Line Chart',
            'description': 'Show trends over time',
            'icon': '📈',
            'default_size': {'width': 6, 'height': 4}
        },
        'chart_pie': {
            'name': 'Pie Chart',
            'description': 'Show proportions and percentages',
            'icon': '🥧',
            'default_size': {'width': 4, 'height': 4}
        },
        'metric': {
            'name': 'Metric Card',
            'description': 'Display a single key metric',
            'icon': '🔢',
            'default_size': {'width': 3, 'height': 2}
        },
        'kpi': {
            'name': 'KPI Indicator',
            'description': 'Show key performance indicator with trend',
            'icon': '📍',
            'default_size': {'width': 3, 'height': 3}
        }
    }

    # Default dashboard layouts
    DEFAULT_LAYOUTS = {
        'blank': {
            'name': 'Blank Dashboard',
            'description': 'Start with an empty canvas',
            'grid_columns': 12,
            'widgets': []
        },
        'executive': {
            'name': 'Executive Summary',
            'description': '4 KPIs + 2 charts layout',
            'grid_columns': 12,
            'widgets': [
                {'type': 'kpi', 'x': 0, 'y': 0, 'w': 3, 'h': 3},
                {'type': 'kpi', 'x': 3, 'y': 0, 'w': 3, 'h': 3},
                {'type': 'kpi', 'x': 6, 'y': 0, 'w': 3, 'h': 3},
                {'type': 'kpi', 'x': 9, 'y': 0, 'w': 3, 'h': 3},
                {'type': 'chart_line', 'x': 0, 'y': 3, 'w': 6, 'h': 4},
                {'type': 'chart_bar', 'x': 6, 'y': 3, 'w': 6, 'h': 4}
            ]
        },
        'analytics': {
            'name': 'Analytics Dashboard',
            'description': '2 metrics + 3 charts',
            'grid_columns': 12,
            'widgets': [
                {'type': 'metric', 'x': 0, 'y': 0, 'w': 3, 'h': 2},
                {'type': 'metric', 'x': 3, 'y': 0, 'w': 3, 'h': 2},
                {'type': 'chart_line', 'x': 6, 'y': 0, 'w': 6, 'h': 4},
                {'type': 'chart_bar', 'x': 0, 'y': 2, 'w': 6, 'h': 4},
                {'type': 'chart_pie', 'x': 6, 'y': 4, 'w': 6, 'h': 4}
            ]
        },
        'operations': {
            'name': 'Operations Monitor',
            'description': 'Table + charts for operational data',
            'grid_columns': 12,
            'widgets': [
                {'type': 'table', 'x': 0, 'y': 0, 'w': 12, 'h': 4},
                {'type': 'chart_bar', 'x': 0, 'y': 4, 'w': 6, 'h': 4},
                {'type': 'chart_line', 'x': 6, 'y': 4, 'w': 6, 'h': 4}
            ]
        }
    }

    def __init__(self, db_path: str = 'voice_ai.db'):
        """Initialize dashboard manager"""
        self.db_path = db_path
        self._init_database()

    def _init_database(self):
        """Create dashboards and widgets tables if they don't exist"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Dashboards table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS dashboards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                uuid TEXT UNIQUE NOT NULL,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                layout_type TEXT DEFAULT 'blank',
                grid_columns INTEGER DEFAULT 12,
                is_public BOOLEAN DEFAULT 0,
                is_favorite BOOLEAN DEFAULT 0,
                refresh_interval INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_viewed_at TIMESTAMP,
                view_count INTEGER DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')

        # Dashboard widgets table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS dashboard_widgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                uuid TEXT UNIQUE NOT NULL,
                dashboard_id INTEGER NOT NULL,
                widget_type TEXT NOT NULL,
                title TEXT NOT NULL,
                query_text TEXT,
                connection_id INTEGER,
                position_x INTEGER NOT NULL,
                position_y INTEGER NOT NULL,
                width INTEGER NOT NULL,
                height INTEGER NOT NULL,
                config JSON,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (dashboard_id) REFERENCES dashboards(id) ON DELETE CASCADE,
                FOREIGN KEY (connection_id) REFERENCES db_connections(id) ON DELETE SET NULL
            )
        ''')

        # Dashboard sharing table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS dashboard_shares (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dashboard_id INTEGER NOT NULL,
                shared_with_user_id INTEGER,
                share_token TEXT UNIQUE,
                permission_level TEXT DEFAULT 'view',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP,
                FOREIGN KEY (dashboard_id) REFERENCES dashboards(id) ON DELETE CASCADE,
                FOREIGN KEY (shared_with_user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')

        # Indexes for performance
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_dashboards_user ON dashboards(user_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_dashboards_uuid ON dashboards(uuid)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_widgets_dashboard ON dashboard_widgets(dashboard_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_shares_dashboard ON dashboard_shares(dashboard_id)')

        conn.commit()
        conn.close()

    def create_dashboard(
        self,
        user_id: int,
        name: str,
        description: str = "",
        layout_type: str = "blank"
    ) -> Dict[str, Any]:
        """Create a new dashboard"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        dashboard_uuid = str(uuid.uuid4())

        # Get layout configuration
        layout = self.DEFAULT_LAYOUTS.get(layout_type, self.DEFAULT_LAYOUTS['blank'])

        try:
            cursor.execute('''
                INSERT INTO dashboards (uuid, user_id, name, description, layout_type, grid_columns)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (dashboard_uuid, user_id, name, description, layout_type, layout['grid_columns']))

            dashboard_id = cursor.lastrowid

            # Create default widgets if layout has them
            for widget_config in layout['widgets']:
                widget_uuid = str(uuid.uuid4())
                cursor.execute('''
                    INSERT INTO dashboard_widgets
                    (uuid, dashboard_id, widget_type, title, position_x, position_y, width, height, config)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    widget_uuid,
                    dashboard_id,
                    widget_config['type'],
                    f"New {self.WIDGET_TYPES[widget_config['type']]['name']}",
                    widget_config['x'],
                    widget_config['y'],
                    widget_config['w'],
                    widget_config['h'],
                    json.dumps({})
                ))

            conn.commit()

            return {
                'success': True,
                'dashboard': {
                    'id': dashboard_id,
                    'uuid': dashboard_uuid,
                    'name': name,
                    'description': description,
                    'layout_type': layout_type,
                    'grid_columns': layout['grid_columns']
                }
            }
        except Exception as e:
            conn.rollback()
            return {'success': False, 'error': str(e)}
        finally:
            conn.close()

    def get_user_dashboards(self, user_id: int) -> List[Dict[str, Any]]:
        """Get all dashboards for a user"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT
                d.*,
                COUNT(DISTINCT w.id) as widget_count
            FROM dashboards d
            LEFT JOIN dashboard_widgets w ON d.id = w.dashboard_id
            WHERE d.user_id = ?
            GROUP BY d.id
            ORDER BY d.is_favorite DESC, d.updated_at DESC
        ''', (user_id,))

        dashboards = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return dashboards

    def get_dashboard(self, dashboard_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        """Get a specific dashboard with all widgets"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Get dashboard
        cursor.execute('''
            SELECT * FROM dashboards
            WHERE id = ? AND user_id = ?
        ''', (dashboard_id, user_id))

        dashboard = cursor.fetchone()
        if not dashboard:
            conn.close()
            return None

        dashboard_dict = dict(dashboard)

        # Get widgets
        cursor.execute('''
            SELECT * FROM dashboard_widgets
            WHERE dashboard_id = ?
            ORDER BY position_y, position_x
        ''', (dashboard_id,))

        widgets = [dict(row) for row in cursor.fetchall()]

        # Parse config JSON for each widget
        for widget in widgets:
            if widget['config']:
                try:
                    widget['config'] = json.loads(widget['config'])
                except:
                    widget['config'] = {}

        dashboard_dict['widgets'] = widgets

        # Update view count and last viewed
        cursor.execute('''
            UPDATE dashboards
            SET view_count = view_count + 1,
                last_viewed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (dashboard_id,))

        conn.commit()
        conn.close()

        return dashboard_dict

    def get_dashboard_by_uuid(self, dashboard_uuid: str, user_id: int) -> Optional[Dict[str, Any]]:
        """Get dashboard by UUID"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('SELECT id FROM dashboards WHERE uuid = ? AND user_id = ?',
                      (dashboard_uuid, user_id))
        result = cursor.fetchone()
        conn.close()

        if result:
            return self.get_dashboard(result['id'], user_id)
        return None

    def update_dashboard(
        self,
        dashboard_id: int,
        user_id: int,
        name: Optional[str] = None,
        description: Optional[str] = None,
        is_favorite: Optional[bool] = None,
        refresh_interval: Optional[int] = None
    ) -> bool:
        """Update dashboard metadata"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        updates = []
        params = []

        if name is not None:
            updates.append('name = ?')
            params.append(name)
        if description is not None:
            updates.append('description = ?')
            params.append(description)
        if is_favorite is not None:
            updates.append('is_favorite = ?')
            params.append(1 if is_favorite else 0)
        if refresh_interval is not None:
            updates.append('refresh_interval = ?')
            params.append(refresh_interval)

        if not updates:
            conn.close()
            return False

        updates.append('updated_at = CURRENT_TIMESTAMP')
        params.extend([dashboard_id, user_id])

        query = f'UPDATE dashboards SET {", ".join(updates)} WHERE id = ? AND user_id = ?'

        try:
            cursor.execute(query, params)
            conn.commit()
            success = cursor.rowcount > 0
        except Exception as e:
            conn.rollback()
            success = False
        finally:
            conn.close()

        return success

    def delete_dashboard(self, dashboard_id: int, user_id: int) -> bool:
        """Delete a dashboard and all its widgets"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute('DELETE FROM dashboards WHERE id = ? AND user_id = ?',
                          (dashboard_id, user_id))
            conn.commit()
            success = cursor.rowcount > 0
        except Exception as e:
            conn.rollback()
            success = False
        finally:
            conn.close()

        return success

    def add_widget(
        self,
        dashboard_id: int,
        user_id: int,
        widget_type: str,
        title: str,
        position_x: int,
        position_y: int,
        width: int,
        height: int,
        query_text: Optional[str] = None,
        connection_id: Optional[int] = None,
        config: Optional[Dict] = None
    ) -> Optional[Dict[str, Any]]:
        """Add a widget to a dashboard"""
        # Verify dashboard ownership
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT id FROM dashboards WHERE id = ? AND user_id = ?',
                      (dashboard_id, user_id))
        if not cursor.fetchone():
            conn.close()
            return None

        widget_uuid = str(uuid.uuid4())
        config_json = json.dumps(config or {})

        try:
            cursor.execute('''
                INSERT INTO dashboard_widgets
                (uuid, dashboard_id, widget_type, title, query_text, connection_id,
                 position_x, position_y, width, height, config)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                widget_uuid, dashboard_id, widget_type, title, query_text, connection_id,
                position_x, position_y, width, height, config_json
            ))

            widget_id = cursor.lastrowid

            # Update dashboard updated_at
            cursor.execute('UPDATE dashboards SET updated_at = CURRENT_TIMESTAMP WHERE id = ?',
                          (dashboard_id,))

            conn.commit()

            return {
                'id': widget_id,
                'uuid': widget_uuid,
                'dashboard_id': dashboard_id,
                'widget_type': widget_type,
                'title': title,
                'query_text': query_text,
                'connection_id': connection_id,
                'position_x': position_x,
                'position_y': position_y,
                'width': width,
                'height': height,
                'config': config or {}
            }
        except Exception as e:
            conn.rollback()
            return None
        finally:
            conn.close()

    def update_widget(
        self,
        widget_id: int,
        dashboard_id: int,
        user_id: int,
        **kwargs
    ) -> bool:
        """Update a widget"""
        # Verify dashboard ownership
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT id FROM dashboards WHERE id = ? AND user_id = ?',
                      (dashboard_id, user_id))
        if not cursor.fetchone():
            conn.close()
            return False

        allowed_fields = [
            'title', 'query_text', 'connection_id', 'position_x', 'position_y',
            'width', 'height', 'config'
        ]

        updates = []
        params = []

        for field, value in kwargs.items():
            if field in allowed_fields:
                if field == 'config':
                    value = json.dumps(value)
                updates.append(f'{field} = ?')
                params.append(value)

        if not updates:
            conn.close()
            return False

        updates.append('updated_at = CURRENT_TIMESTAMP')
        params.extend([widget_id, dashboard_id])

        query = f'UPDATE dashboard_widgets SET {", ".join(updates)} WHERE id = ? AND dashboard_id = ?'

        try:
            cursor.execute(query, params)

            # Update dashboard timestamp
            cursor.execute('UPDATE dashboards SET updated_at = CURRENT_TIMESTAMP WHERE id = ?',
                          (dashboard_id,))

            conn.commit()
            success = cursor.rowcount > 0
        except Exception as e:
            conn.rollback()
            success = False
        finally:
            conn.close()

        return success

    def delete_widget(self, widget_id: int, dashboard_id: int, user_id: int) -> bool:
        """Delete a widget from a dashboard"""
        # Verify dashboard ownership
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT id FROM dashboards WHERE id = ? AND user_id = ?',
                      (dashboard_id, user_id))
        if not cursor.fetchone():
            conn.close()
            return False

        try:
            cursor.execute('DELETE FROM dashboard_widgets WHERE id = ? AND dashboard_id = ?',
                          (widget_id, dashboard_id))

            # Update dashboard timestamp
            cursor.execute('UPDATE dashboards SET updated_at = CURRENT_TIMESTAMP WHERE id = ?',
                          (dashboard_id,))

            conn.commit()
            success = cursor.rowcount > 0
        except Exception as e:
            conn.rollback()
            success = False
        finally:
            conn.close()

        return success

    def get_widget_types(self) -> Dict[str, Any]:
        """Get all available widget types"""
        return self.WIDGET_TYPES

    def get_layout_templates(self) -> Dict[str, Any]:
        """Get all available dashboard layout templates"""
        return self.DEFAULT_LAYOUTS

    def duplicate_dashboard(self, dashboard_id: int, user_id: int, new_name: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Duplicate an existing dashboard"""
        # Get original dashboard
        original = self.get_dashboard(dashboard_id, user_id)
        if not original:
            return None

        # Create new dashboard
        name = new_name or f"{original['name']} (Copy)"
        result = self.create_dashboard(
            user_id=user_id,
            name=name,
            description=original.get('description', ''),
            layout_type='blank'
        )

        if not result['success']:
            return None

        new_dashboard_id = result['dashboard']['id']

        # Copy all widgets
        for widget in original.get('widgets', []):
            self.add_widget(
                dashboard_id=new_dashboard_id,
                user_id=user_id,
                widget_type=widget['widget_type'],
                title=widget['title'],
                position_x=widget['position_x'],
                position_y=widget['position_y'],
                width=widget['width'],
                height=widget['height'],
                query_text=widget.get('query_text'),
                connection_id=widget.get('connection_id'),
                config=widget.get('config', {})
            )

        return result['dashboard']

    def create_share_link(self, dashboard_id: int, user_id: int, expires_in_days: Optional[int] = None) -> Optional[str]:
        """Create a public share link for a dashboard"""
        # Verify ownership
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT id FROM dashboards WHERE id = ? AND user_id = ?',
                      (dashboard_id, user_id))
        if not cursor.fetchone():
            conn.close()
            return None

        share_token = str(uuid.uuid4())
        expires_at = None
        if expires_in_days:
            from datetime import timedelta
            expires_at = (datetime.now() + timedelta(days=expires_in_days)).isoformat()

        try:
            cursor.execute('''
                INSERT INTO dashboard_shares (dashboard_id, share_token, permission_level, expires_at)
                VALUES (?, ?, 'view', ?)
            ''', (dashboard_id, share_token, expires_at))

            # Mark dashboard as public
            cursor.execute('UPDATE dashboards SET is_public = 1 WHERE id = ?', (dashboard_id,))

            conn.commit()
            return share_token
        except Exception as e:
            conn.rollback()
            return None
        finally:
            conn.close()

    def get_dashboard_stats(self, user_id: int) -> Dict[str, Any]:
        """Get dashboard statistics for a user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT COUNT(*) FROM dashboards WHERE user_id = ?', (user_id,))
        total_dashboards = cursor.fetchone()[0]

        cursor.execute('SELECT COUNT(*) FROM dashboards WHERE user_id = ? AND is_favorite = 1', (user_id,))
        favorite_count = cursor.fetchone()[0]

        cursor.execute('''
            SELECT COUNT(*) FROM dashboard_widgets w
            JOIN dashboards d ON w.dashboard_id = d.id
            WHERE d.user_id = ?
        ''', (user_id,))
        total_widgets = cursor.fetchone()[0]

        cursor.execute('''
            SELECT SUM(view_count) FROM dashboards WHERE user_id = ?
        ''', (user_id,))
        total_views = cursor.fetchone()[0] or 0

        conn.close()

        return {
            'total_dashboards': total_dashboards,
            'favorite_count': favorite_count,
            'total_widgets': total_widgets,
            'total_views': total_views
        }
