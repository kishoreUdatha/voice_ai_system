"""
Query Collaboration Manager
Handles query sharing, comments, team workspaces, and collaborative features
"""

import json
import sqlite3
from datetime import datetime
from typing import List, Dict, Any, Optional
import uuid


class CollaborationManager:
    """Manage query collaboration, sharing, and team features"""

    # Permission levels
    PERMISSIONS = {
        'view': 'Can view query and results',
        'edit': 'Can view and edit query',
        'admin': 'Can view, edit, and manage sharing'
    }

    def __init__(self, db_path: str = './data/database.db'):
        self.db_path = db_path
        self.init_tables()

    def init_tables(self):
        """Initialize collaboration-related tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Shared queries table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS shared_queries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query_id INTEGER NOT NULL,
                owner_id INTEGER NOT NULL,
                shared_with_user_id INTEGER,
                team_id INTEGER,
                permission_level TEXT DEFAULT 'view',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (query_id) REFERENCES saved_queries (id),
                FOREIGN KEY (owner_id) REFERENCES users (id),
                FOREIGN KEY (shared_with_user_id) REFERENCES users (id),
                FOREIGN KEY (team_id) REFERENCES teams (id)
            )
        ''')

        # Query comments table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS query_comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                comment_uuid TEXT UNIQUE NOT NULL,
                query_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                comment_text TEXT NOT NULL,
                parent_comment_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP,
                is_deleted INTEGER DEFAULT 0,
                FOREIGN KEY (query_id) REFERENCES saved_queries (id),
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (parent_comment_id) REFERENCES query_comments (id)
            )
        ''')

        # Teams table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS teams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                team_uuid TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                owner_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active INTEGER DEFAULT 1,
                FOREIGN KEY (owner_id) REFERENCES users (id)
            )
        ''')

        # Team members table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS team_members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                team_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                role TEXT DEFAULT 'member',
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (team_id) REFERENCES teams (id),
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(team_id, user_id)
            )
        ''')

        # Query activity log
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS query_activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                activity_type TEXT NOT NULL,
                activity_data TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (query_id) REFERENCES saved_queries (id),
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')

        # Query versions table (for version history)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS query_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                version_uuid TEXT UNIQUE NOT NULL,
                query_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                query_text TEXT NOT NULL,
                version_number INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (query_id) REFERENCES saved_queries (id),
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')

        conn.commit()
        conn.close()

    def share_query(self, query_id: int, owner_id: int, shared_with_user_id: int = None,
                   team_id: int = None, permission_level: str = 'view') -> Dict[str, Any]:
        """Share a query with a user or team"""
        if not shared_with_user_id and not team_id:
            return {'success': False, 'error': 'Must specify user or team to share with'}

        if permission_level not in self.PERMISSIONS:
            return {'success': False, 'error': 'Invalid permission level'}

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            # Check if already shared
            cursor.execute('''
                SELECT id FROM shared_queries
                WHERE query_id = ? AND owner_id = ? AND
                      (shared_with_user_id = ? OR team_id = ?)
            ''', (query_id, owner_id, shared_with_user_id, team_id))

            if cursor.fetchone():
                return {'success': False, 'error': 'Query already shared with this user/team'}

            # Create share
            cursor.execute('''
                INSERT INTO shared_queries
                (query_id, owner_id, shared_with_user_id, team_id, permission_level)
                VALUES (?, ?, ?, ?, ?)
            ''', (query_id, owner_id, shared_with_user_id, team_id, permission_level))

            # Log activity
            self._log_activity(cursor, query_id, owner_id, 'shared', {
                'shared_with_user_id': shared_with_user_id,
                'team_id': team_id,
                'permission': permission_level
            })

            conn.commit()
            return {
                'success': True,
                'share_id': cursor.lastrowid,
                'permission': permission_level
            }

        except Exception as e:
            conn.rollback()
            return {'success': False, 'error': str(e)}
        finally:
            conn.close()

    def get_shared_queries(self, user_id: int) -> List[Dict[str, Any]]:
        """Get all queries shared with a user"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Get user's teams
        cursor.execute('''
            SELECT team_id FROM team_members WHERE user_id = ?
        ''', (user_id,))
        team_ids = [row[0] for row in cursor.fetchall()]

        # Get shared queries
        team_ids_str = ','.join(str(tid) for tid in team_ids) if team_ids else '0'

        cursor.execute(f'''
            SELECT sq.*, q.name, q.description, q.query_text, q.created_at as query_created_at,
                   u.username as owner_username, sh.permission_level
            FROM saved_queries sq
            JOIN shared_queries sh ON sq.id = sh.query_id
            JOIN users u ON sh.owner_id = u.id
            LEFT JOIN saved_queries q ON sq.id = q.id
            WHERE sh.shared_with_user_id = ? OR sh.team_id IN ({team_ids_str})
            ORDER BY sh.created_at DESC
        ''', (user_id,))

        queries = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return queries

    def add_comment(self, query_id: int, user_id: int, comment_text: str,
                   parent_comment_id: int = None) -> Dict[str, Any]:
        """Add a comment to a query"""
        if not comment_text.strip():
            return {'success': False, 'error': 'Comment cannot be empty'}

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            comment_uuid = str(uuid.uuid4())

            cursor.execute('''
                INSERT INTO query_comments
                (comment_uuid, query_id, user_id, comment_text, parent_comment_id)
                VALUES (?, ?, ?, ?, ?)
            ''', (comment_uuid, query_id, user_id, comment_text, parent_comment_id))

            # Log activity
            self._log_activity(cursor, query_id, user_id, 'commented', {
                'comment_id': cursor.lastrowid,
                'is_reply': parent_comment_id is not None
            })

            conn.commit()

            return {
                'success': True,
                'comment': {
                    'id': cursor.lastrowid,
                    'uuid': comment_uuid,
                    'query_id': query_id,
                    'user_id': user_id,
                    'comment_text': comment_text,
                    'parent_comment_id': parent_comment_id,
                    'created_at': datetime.now().isoformat()
                }
            }

        except Exception as e:
            conn.rollback()
            return {'success': False, 'error': str(e)}
        finally:
            conn.close()

    def get_comments(self, query_id: int) -> List[Dict[str, Any]]:
        """Get all comments for a query"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT qc.*, u.username, u.email
            FROM query_comments qc
            JOIN users u ON qc.user_id = u.id
            WHERE qc.query_id = ? AND qc.is_deleted = 0
            ORDER BY qc.created_at ASC
        ''', (query_id,))

        comments = [dict(row) for row in cursor.fetchall()]
        conn.close()

        # Organize into threads
        comment_map = {c['id']: c for c in comments}
        for comment in comments:
            comment['replies'] = []

        threaded_comments = []
        for comment in comments:
            if comment['parent_comment_id']:
                parent = comment_map.get(comment['parent_comment_id'])
                if parent:
                    parent['replies'].append(comment)
            else:
                threaded_comments.append(comment)

        return threaded_comments

    def create_team(self, owner_id: int, name: str, description: str = None) -> Dict[str, Any]:
        """Create a new team"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            team_uuid = str(uuid.uuid4())

            cursor.execute('''
                INSERT INTO teams (team_uuid, name, description, owner_id)
                VALUES (?, ?, ?, ?)
            ''', (team_uuid, name, description, owner_id))

            team_id = cursor.lastrowid

            # Add owner as admin member
            cursor.execute('''
                INSERT INTO team_members (team_id, user_id, role)
                VALUES (?, ?, 'admin')
            ''', (team_id, owner_id))

            conn.commit()

            return {
                'success': True,
                'team': {
                    'id': team_id,
                    'uuid': team_uuid,
                    'name': name,
                    'description': description,
                    'owner_id': owner_id
                }
            }

        except Exception as e:
            conn.rollback()
            return {'success': False, 'error': str(e)}
        finally:
            conn.close()

    def add_team_member(self, team_id: int, user_id: int, role: str = 'member') -> Dict[str, Any]:
        """Add a member to a team"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute('''
                INSERT INTO team_members (team_id, user_id, role)
                VALUES (?, ?, ?)
            ''', (team_id, user_id, role))

            conn.commit()

            return {
                'success': True,
                'member_id': cursor.lastrowid
            }

        except sqlite3.IntegrityError:
            return {'success': False, 'error': 'User already in team'}
        except Exception as e:
            conn.rollback()
            return {'success': False, 'error': str(e)}
        finally:
            conn.close()

    def get_user_teams(self, user_id: int) -> List[Dict[str, Any]]:
        """Get all teams a user belongs to"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT t.*, tm.role, COUNT(DISTINCT tm2.user_id) as member_count
            FROM teams t
            JOIN team_members tm ON t.id = tm.team_id
            LEFT JOIN team_members tm2 ON t.id = tm2.team_id
            WHERE tm.user_id = ? AND t.is_active = 1
            GROUP BY t.id
            ORDER BY t.created_at DESC
        ''', (user_id,))

        teams = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return teams

    def get_team_members(self, team_id: int) -> List[Dict[str, Any]]:
        """Get all members of a team"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT tm.*, u.username, u.email
            FROM team_members tm
            JOIN users u ON tm.user_id = u.id
            WHERE tm.team_id = ?
            ORDER BY tm.joined_at DESC
        ''', (team_id,))

        members = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return members

    def save_query_version(self, query_id: int, user_id: int, query_text: str) -> Dict[str, Any]:
        """Save a version of a query"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            # Get current version number
            cursor.execute('''
                SELECT MAX(version_number) FROM query_versions WHERE query_id = ?
            ''', (query_id,))

            max_version = cursor.fetchone()[0]
            version_number = (max_version or 0) + 1

            version_uuid = str(uuid.uuid4())

            cursor.execute('''
                INSERT INTO query_versions
                (version_uuid, query_id, user_id, query_text, version_number)
                VALUES (?, ?, ?, ?, ?)
            ''', (version_uuid, query_id, user_id, query_text, version_number))

            # Log activity
            self._log_activity(cursor, query_id, user_id, 'version_saved', {
                'version_number': version_number
            })

            conn.commit()

            return {
                'success': True,
                'version': {
                    'id': cursor.lastrowid,
                    'uuid': version_uuid,
                    'version_number': version_number
                }
            }

        except Exception as e:
            conn.rollback()
            return {'success': False, 'error': str(e)}
        finally:
            conn.close()

    def get_query_versions(self, query_id: int) -> List[Dict[str, Any]]:
        """Get all versions of a query"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT qv.*, u.username
            FROM query_versions qv
            JOIN users u ON qv.user_id = u.id
            WHERE qv.query_id = ?
            ORDER BY qv.version_number DESC
        ''', (query_id,))

        versions = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return versions

    def get_query_activity(self, query_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        """Get activity log for a query"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT qa.*, u.username
            FROM query_activity qa
            JOIN users u ON qa.user_id = u.id
            WHERE qa.query_id = ?
            ORDER BY qa.created_at DESC
            LIMIT ?
        ''', (query_id, limit))

        activities = [dict(row) for row in cursor.fetchall()]

        # Parse JSON activity_data
        for activity in activities:
            if activity['activity_data']:
                activity['activity_data'] = json.loads(activity['activity_data'])

        conn.close()

        return activities

    def _log_activity(self, cursor, query_id: int, user_id: int, activity_type: str,
                     activity_data: Dict[str, Any] = None):
        """Internal method to log query activity"""
        cursor.execute('''
            INSERT INTO query_activity (query_id, user_id, activity_type, activity_data)
            VALUES (?, ?, ?, ?)
        ''', (query_id, user_id, activity_type, json.dumps(activity_data) if activity_data else None))

    def get_collaboration_stats(self, user_id: int) -> Dict[str, Any]:
        """Get collaboration statistics for a user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Queries shared by user
        cursor.execute('''
            SELECT COUNT(DISTINCT query_id) FROM shared_queries WHERE owner_id = ?
        ''', (user_id,))
        shared_by_user = cursor.fetchone()[0]

        # Queries shared with user
        cursor.execute('''
            SELECT COUNT(DISTINCT query_id) FROM shared_queries WHERE shared_with_user_id = ?
        ''', (user_id,))
        shared_with_user = cursor.fetchone()[0]

        # Total comments by user
        cursor.execute('''
            SELECT COUNT(*) FROM query_comments WHERE user_id = ? AND is_deleted = 0
        ''', (user_id,))
        comments_by_user = cursor.fetchone()[0]

        # Teams user belongs to
        cursor.execute('''
            SELECT COUNT(*) FROM team_members WHERE user_id = ?
        ''', (user_id,))
        teams_count = cursor.fetchone()[0]

        conn.close()

        return {
            'queries_shared_by_me': shared_by_user,
            'queries_shared_with_me': shared_with_user,
            'comments_made': comments_by_user,
            'teams': teams_count
        }
