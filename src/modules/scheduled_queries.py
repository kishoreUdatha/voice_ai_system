"""
Scheduled Queries Module
Handles query scheduling, execution, and email delivery
"""

import sqlite3
import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
import uuid
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import io
import csv


class ScheduledQueryManager:
    """Manage scheduled queries and email reports"""

    # Schedule frequency options
    FREQUENCIES = {
        'once': 'Run Once',
        'hourly': 'Every Hour',
        'daily': 'Daily',
        'weekly': 'Weekly',
        'monthly': 'Monthly',
        'custom': 'Custom (Cron)'
    }

    # Email formats
    EMAIL_FORMATS = {
        'html': 'HTML Table',
        'csv': 'CSV Attachment',
        'both': 'HTML + CSV'
    }

    def __init__(self, db_path: str = 'voice_ai.db'):
        """Initialize scheduled query manager"""
        self.db_path = db_path
        self._init_database()

    def _init_database(self):
        """Create scheduled queries tables if they don't exist"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Scheduled queries table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS scheduled_queries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                uuid TEXT UNIQUE NOT NULL,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                query_text TEXT NOT NULL,
                connection_id INTEGER,
                frequency TEXT NOT NULL,
                cron_expression TEXT,
                email_recipients TEXT NOT NULL,
                email_subject TEXT,
                email_format TEXT DEFAULT 'html',
                is_active BOOLEAN DEFAULT 1,
                last_run_at TIMESTAMP,
                next_run_at TIMESTAMP,
                run_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (connection_id) REFERENCES db_connections(id) ON DELETE SET NULL
            )
        ''')

        # Schedule execution history table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS schedule_executions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                schedule_id INTEGER NOT NULL,
                executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT NOT NULL,
                result_count INTEGER,
                email_sent BOOLEAN DEFAULT 0,
                error_message TEXT,
                execution_time REAL,
                FOREIGN KEY (schedule_id) REFERENCES scheduled_queries(id) ON DELETE CASCADE
            )
        ''')

        # Indexes for performance
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_schedules_user ON scheduled_queries(user_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_schedules_active ON scheduled_queries(is_active, next_run_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_executions_schedule ON schedule_executions(schedule_id)')

        conn.commit()
        conn.close()

    def create_schedule(
        self,
        user_id: int,
        name: str,
        query_text: str,
        email_recipients: str,
        frequency: str,
        description: str = "",
        connection_id: Optional[int] = None,
        email_subject: Optional[str] = None,
        email_format: str = "html",
        cron_expression: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a new scheduled query"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        schedule_uuid = str(uuid.uuid4())

        # Calculate next run time
        next_run_at = self._calculate_next_run(frequency, cron_expression)

        # Default email subject
        if not email_subject:
            email_subject = f"Scheduled Report: {name}"

        try:
            cursor.execute('''
                INSERT INTO scheduled_queries (
                    uuid, user_id, name, description, query_text, connection_id,
                    frequency, cron_expression, email_recipients, email_subject,
                    email_format, next_run_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                schedule_uuid, user_id, name, description, query_text, connection_id,
                frequency, cron_expression, email_recipients, email_subject,
                email_format, next_run_at
            ))

            schedule_id = cursor.lastrowid
            conn.commit()

            return {
                'success': True,
                'schedule': {
                    'id': schedule_id,
                    'uuid': schedule_uuid,
                    'name': name,
                    'frequency': frequency,
                    'next_run_at': next_run_at
                }
            }
        except Exception as e:
            conn.rollback()
            return {'success': False, 'error': str(e)}
        finally:
            conn.close()

    def get_user_schedules(self, user_id: int, active_only: bool = False) -> List[Dict[str, Any]]:
        """Get all schedules for a user"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query = '''
            SELECT
                s.*,
                COUNT(DISTINCT e.id) as execution_count,
                MAX(e.executed_at) as last_execution
            FROM scheduled_queries s
            LEFT JOIN schedule_executions e ON s.id = e.schedule_id
            WHERE s.user_id = ?
        '''

        if active_only:
            query += ' AND s.is_active = 1'

        query += ' GROUP BY s.id ORDER BY s.created_at DESC'

        cursor.execute(query, (user_id,))
        schedules = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return schedules

    def get_schedule(self, schedule_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        """Get a specific schedule"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM scheduled_queries
            WHERE id = ? AND user_id = ?
        ''', (schedule_id, user_id))

        schedule = cursor.fetchone()
        conn.close()

        return dict(schedule) if schedule else None

    def update_schedule(
        self,
        schedule_id: int,
        user_id: int,
        **kwargs
    ) -> bool:
        """Update a schedule"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        allowed_fields = [
            'name', 'description', 'query_text', 'connection_id', 'frequency',
            'cron_expression', 'email_recipients', 'email_subject', 'email_format',
            'is_active'
        ]

        updates = []
        params = []

        for field, value in kwargs.items():
            if field in allowed_fields:
                updates.append(f'{field} = ?')
                params.append(value)

        if not updates:
            conn.close()
            return False

        # Recalculate next_run_at if frequency changed
        if 'frequency' in kwargs or 'cron_expression' in kwargs:
            frequency = kwargs.get('frequency')
            cron_expression = kwargs.get('cron_expression')

            # Get current values if not provided
            if not frequency or not cron_expression:
                cursor.execute('SELECT frequency, cron_expression FROM scheduled_queries WHERE id = ? AND user_id = ?',
                             (schedule_id, user_id))
                row = cursor.fetchone()
                if row:
                    if not frequency:
                        frequency = row[0]
                    if not cron_expression:
                        cron_expression = row[1]

            next_run_at = self._calculate_next_run(frequency, cron_expression)
            updates.append('next_run_at = ?')
            params.append(next_run_at)

        updates.append('updated_at = CURRENT_TIMESTAMP')
        params.extend([schedule_id, user_id])

        query = f'UPDATE scheduled_queries SET {", ".join(updates)} WHERE id = ? AND user_id = ?'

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

    def delete_schedule(self, schedule_id: int, user_id: int) -> bool:
        """Delete a schedule"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute('DELETE FROM scheduled_queries WHERE id = ? AND user_id = ?',
                          (schedule_id, user_id))
            conn.commit()
            success = cursor.rowcount > 0
        except Exception as e:
            conn.rollback()
            success = False
        finally:
            conn.close()

        return success

    def get_execution_history(self, schedule_id: int, user_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        """Get execution history for a schedule"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Verify ownership
        cursor.execute('SELECT id FROM scheduled_queries WHERE id = ? AND user_id = ?',
                      (schedule_id, user_id))
        if not cursor.fetchone():
            conn.close()
            return []

        cursor.execute('''
            SELECT * FROM schedule_executions
            WHERE schedule_id = ?
            ORDER BY executed_at DESC
            LIMIT ?
        ''', (schedule_id, limit))

        history = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return history

    def execute_schedule(self, schedule_id: int, db_handler=None) -> Dict[str, Any]:
        """Execute a scheduled query and send email"""
        import time
        start_time = time.time()

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Get schedule details
        cursor.execute('SELECT * FROM scheduled_queries WHERE id = ?', (schedule_id,))
        schedule = cursor.fetchone()

        if not schedule:
            conn.close()
            return {'success': False, 'error': 'Schedule not found'}

        schedule = dict(schedule)
        execution_result = {
            'success': False,
            'result_count': 0,
            'email_sent': False,
            'error_message': None
        }

        try:
            # Execute query
            if db_handler:
                results = db_handler.execute_query(schedule['query_text'])

                if results is not None:
                    execution_result['success'] = True
                    execution_result['result_count'] = len(results)

                    # Send email with results
                    email_sent = self._send_email_report(
                        schedule=schedule,
                        results=results
                    )
                    execution_result['email_sent'] = email_sent
                else:
                    execution_result['error_message'] = 'Query execution failed'
            else:
                execution_result['error_message'] = 'No database handler provided'

        except Exception as e:
            execution_result['error_message'] = str(e)

        execution_time = time.time() - start_time

        # Record execution
        cursor.execute('''
            INSERT INTO schedule_executions (
                schedule_id, status, result_count, email_sent, error_message, execution_time
            )
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            schedule_id,
            'success' if execution_result['success'] else 'failed',
            execution_result['result_count'],
            execution_result['email_sent'],
            execution_result['error_message'],
            execution_time
        ))

        # Update schedule
        next_run_at = self._calculate_next_run(schedule['frequency'], schedule['cron_expression'])
        cursor.execute('''
            UPDATE scheduled_queries
            SET last_run_at = CURRENT_TIMESTAMP,
                next_run_at = ?,
                run_count = run_count + 1
            WHERE id = ?
        ''', (next_run_at, schedule_id))

        conn.commit()
        conn.close()

        return execution_result

    def get_due_schedules(self) -> List[Dict[str, Any]]:
        """Get schedules that are due to run"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM scheduled_queries
            WHERE is_active = 1
            AND (next_run_at IS NULL OR next_run_at <= CURRENT_TIMESTAMP)
            ORDER BY next_run_at ASC
        ''')

        schedules = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return schedules

    def _calculate_next_run(self, frequency: str, cron_expression: Optional[str] = None) -> str:
        """Calculate next run time based on frequency"""
        now = datetime.now()

        if frequency == 'once':
            return None  # Run once, no next run

        elif frequency == 'hourly':
            next_run = now + timedelta(hours=1)

        elif frequency == 'daily':
            next_run = now + timedelta(days=1)

        elif frequency == 'weekly':
            next_run = now + timedelta(weeks=1)

        elif frequency == 'monthly':
            # Approximate - add 30 days
            next_run = now + timedelta(days=30)

        elif frequency == 'custom' and cron_expression:
            # For now, default to daily if cron parsing is complex
            # In production, use croniter library
            next_run = now + timedelta(days=1)

        else:
            next_run = now + timedelta(days=1)

        return next_run.isoformat()

    def _send_email_report(self, schedule: Dict[str, Any], results: List[Dict[str, Any]]) -> bool:
        """Send email report with query results"""
        try:
            # Get SMTP configuration from environment variables
            smtp_server = os.environ.get('SMTP_SERVER', 'smtp.gmail.com')
            smtp_port = int(os.environ.get('SMTP_PORT', 587))
            smtp_use_tls = os.environ.get('SMTP_USE_TLS', 'True').lower() == 'true'
            smtp_username = os.environ.get('SMTP_USERNAME', '')
            smtp_password = os.environ.get('SMTP_PASSWORD', '')
            smtp_from_email = os.environ.get('SMTP_FROM_EMAIL', smtp_username)
            smtp_from_name = os.environ.get('SMTP_FROM_NAME', 'Voice AI System')

            # Check if SMTP is configured
            if not smtp_username or not smtp_password:
                print(f"[WARNING] SMTP not configured. Email not sent for schedule: {schedule['name']}")
                print(f"[INFO] Configure SMTP credentials in .env file to enable email reports")
                return False

            # Parse recipients
            recipients = [r.strip() for r in schedule['email_recipients'].split(',')]

            # Generate email content
            email_format = schedule.get('email_format', 'html')

            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = schedule.get('email_subject', f"Scheduled Query Report: {schedule['name']}")
            msg['From'] = f"{smtp_from_name} <{smtp_from_email}>"
            msg['To'] = ', '.join(recipients)

            # Generate and attach content based on format
            if email_format in ['html', 'both']:
                html_content = self._generate_html_table(results)
                msg.attach(MIMEText(html_content, 'html'))

            if email_format in ['csv', 'both']:
                csv_content = self._generate_csv(results)

                # Attach CSV as file
                csv_part = MIMEBase('application', 'octet-stream')
                csv_part.set_payload(csv_content.encode('utf-8'))
                encoders.encode_base64(csv_part)
                csv_part.add_header(
                    'Content-Disposition',
                    f'attachment; filename=query_results_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
                )
                msg.attach(csv_part)

            # If only CSV, add a simple text part
            if email_format == 'csv':
                text_part = MIMEText(
                    f"Query Results for: {schedule['name']}\n\n"
                    f"Query executed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                    f"Results: {len(results)} rows\n\n"
                    f"See attached CSV file for details.",
                    'plain'
                )
                msg.attach(text_part)

            # Connect to SMTP server and send
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                if smtp_use_tls:
                    server.starttls()
                server.login(smtp_username, smtp_password)
                server.send_message(msg)

            print(f"[OK] Email sent successfully to: {recipients}")
            print(f"[INFO] Subject: {msg['Subject']}")
            print(f"[INFO] Format: {email_format}")
            print(f"[INFO] Results count: {len(results)}")

            return True

        except smtplib.SMTPAuthenticationError as e:
            print(f"[ERROR] SMTP Authentication failed: {e}")
            print(f"[INFO] Check your SMTP_USERNAME and SMTP_PASSWORD in .env file")
            return False
        except smtplib.SMTPException as e:
            print(f"[ERROR] SMTP error occurred: {e}")
            return False
        except Exception as e:
            print(f"[ERROR] Failed to send email: {e}")
            return False

    def _generate_html_table(self, results: List[Dict[str, Any]]) -> str:
        """Generate HTML table from results"""
        if not results:
            return "<p>No results to display</p>"

        keys = list(results[0].keys())

        html = """
        <html>
        <head>
            <style>
                table { border-collapse: collapse; width: 100%; font-family: Arial, sans-serif; }
                th { background-color: #4CAF50; color: white; padding: 12px; text-align: left; }
                td { border: 1px solid #ddd; padding: 8px; }
                tr:nth-child(even) { background-color: #f2f2f2; }
            </style>
        </head>
        <body>
            <h2>Query Results</h2>
            <table>
                <thead>
                    <tr>
        """

        # Add headers
        for key in keys:
            html += f"<th>{key}</th>"

        html += "</tr></thead><tbody>"

        # Add rows
        for row in results[:100]:  # Limit to 100 rows
            html += "<tr>"
            for key in keys:
                value = row.get(key, '')
                html += f"<td>{value}</td>"
            html += "</tr>"

        html += "</tbody></table>"

        if len(results) > 100:
            html += f"<p><em>Showing first 100 of {len(results)} results</em></p>"

        html += "</body></html>"

        return html

    def _generate_csv(self, results: List[Dict[str, Any]]) -> str:
        """Generate CSV content from results"""
        if not results:
            return ""

        output = io.StringIO()
        keys = list(results[0].keys())

        writer = csv.DictWriter(output, fieldnames=keys)
        writer.writeheader()
        writer.writerows(results)

        return output.getvalue()

    def get_schedule_stats(self, user_id: int) -> Dict[str, Any]:
        """Get schedule statistics for a user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT COUNT(*) FROM scheduled_queries WHERE user_id = ?', (user_id,))
        total_schedules = cursor.fetchone()[0]

        cursor.execute('SELECT COUNT(*) FROM scheduled_queries WHERE user_id = ? AND is_active = 1', (user_id,))
        active_schedules = cursor.fetchone()[0]

        cursor.execute('''
            SELECT COUNT(*) FROM schedule_executions e
            JOIN scheduled_queries s ON e.schedule_id = s.id
            WHERE s.user_id = ?
        ''', (user_id,))
        total_executions = cursor.fetchone()[0]

        cursor.execute('''
            SELECT COUNT(*) FROM schedule_executions e
            JOIN scheduled_queries s ON e.schedule_id = s.id
            WHERE s.user_id = ? AND e.status = 'success' AND e.email_sent = 1
        ''', (user_id,))
        emails_sent = cursor.fetchone()[0]

        conn.close()

        return {
            'total_schedules': total_schedules,
            'active_schedules': active_schedules,
            'total_executions': total_executions,
            'emails_sent': emails_sent
        }
