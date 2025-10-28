"""
Subscription Management Module
Handles subscription plans, billing, and usage tracking with Stripe integration
"""

import sqlite3
import stripe
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from pathlib import Path


# Subscription Plans Configuration
SUBSCRIPTION_PLANS = {
    'free': {
        'name': 'Free',
        'price': 0,
        'price_id': None,  # No Stripe price ID for free plan
        'queries_per_day': 10,
        'database_connections': 1,
        'features': [
            'Natural Language Queries',
            'Basic SQL Generation',
            '10 queries per day',
            '1 database connection',
            'Query history (7 days)',
        ],
        'limits': {
            'queries_per_day': 10,
            'database_connections': 1,
            'voice_input': False,
            'export': False,
            'collaboration': False,
            'scheduled_queries': False,
            'api_access': False,
            'support': 'community',
        }
    },
    'pro': {
        'name': 'Pro',
        'price': 19,
        'price_id': 'price_pro_monthly',  # Replace with actual Stripe price ID
        'queries_per_day': -1,  # Unlimited
        'database_connections': 5,
        'features': [
            'Everything in Free',
            'Unlimited queries',
            '5 database connections',
            'Voice input support',
            'Export (CSV, JSON, Excel)',
            'Query history (unlimited)',
            'Email support',
        ],
        'limits': {
            'queries_per_day': -1,  # -1 means unlimited
            'database_connections': 5,
            'voice_input': True,
            'export': True,
            'collaboration': False,
            'scheduled_queries': True,
            'api_access': False,
            'support': 'email',
        }
    },
    'enterprise': {
        'name': 'Enterprise',
        'price': 99,
        'price_id': 'price_enterprise_monthly',  # Replace with actual Stripe price ID
        'queries_per_day': -1,  # Unlimited
        'database_connections': -1,  # Unlimited
        'features': [
            'Everything in Pro',
            'Unlimited database connections',
            'Team collaboration',
            'API access',
            'Advanced analytics',
            'Priority support',
            'Custom integrations',
            'Dedicated account manager',
        ],
        'limits': {
            'queries_per_day': -1,
            'database_connections': -1,
            'voice_input': True,
            'export': True,
            'collaboration': True,
            'scheduled_queries': True,
            'api_access': True,
            'support': 'priority',
        }
    }
}


class SubscriptionManager:
    """Manages user subscriptions and billing"""

    def __init__(self, db_path: str = "./data/database.db", stripe_api_key: Optional[str] = None):
        """
        Initialize subscription manager

        Args:
            db_path: Path to SQLite database
            stripe_api_key: Stripe secret API key
        """
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        # Initialize Stripe
        self.stripe_api_key = stripe_api_key or os.environ.get('STRIPE_SECRET_KEY')
        if self.stripe_api_key:
            stripe.api_key = self.stripe_api_key

        self._init_tables()

    def _get_connection(self):
        """Get database connection"""
        return sqlite3.connect(self.db_path)

    def _init_tables(self):
        """Initialize subscription-related tables"""
        conn = self._get_connection()
        cursor = conn.cursor()

        # Add subscription columns to users table if they don't exist
        try:
            cursor.execute("""
                ALTER TABLE users ADD COLUMN subscription_plan TEXT DEFAULT 'free'
            """)
        except sqlite3.OperationalError:
            pass  # Column already exists

        try:
            cursor.execute("""
                ALTER TABLE users ADD COLUMN subscription_status TEXT DEFAULT 'active'
            """)
        except sqlite3.OperationalError:
            pass

        try:
            cursor.execute("""
                ALTER TABLE users ADD COLUMN subscription_start_date TIMESTAMP
            """)
        except sqlite3.OperationalError:
            pass

        try:
            cursor.execute("""
                ALTER TABLE users ADD COLUMN subscription_end_date TIMESTAMP
            """)
        except sqlite3.OperationalError:
            pass

        try:
            cursor.execute("""
                ALTER TABLE users ADD COLUMN stripe_customer_id TEXT
            """)
        except sqlite3.OperationalError:
            pass

        try:
            cursor.execute("""
                ALTER TABLE users ADD COLUMN stripe_subscription_id TEXT
            """)
        except sqlite3.OperationalError:
            pass

        # Usage tracking table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usage_tracking (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                date DATE NOT NULL,
                queries_count INTEGER DEFAULT 0,
                api_calls_count INTEGER DEFAULT 0,
                export_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, date),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        # Payment history table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS payment_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                currency TEXT DEFAULT 'usd',
                status TEXT NOT NULL,
                stripe_payment_id TEXT,
                stripe_invoice_id TEXT,
                plan TEXT NOT NULL,
                period_start TIMESTAMP,
                period_end TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        conn.commit()
        conn.close()

    def get_user_subscription(self, user_id: int) -> Dict[str, Any]:
        """
        Get user's subscription details

        Args:
            user_id: User ID

        Returns:
            Dictionary with subscription details
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT subscription_plan, subscription_status, subscription_start_date,
                   subscription_end_date, stripe_customer_id, stripe_subscription_id
            FROM users
            WHERE id = ?
        """, (user_id,))

        result = cursor.fetchone()
        conn.close()

        if not result:
            return None

        plan = result[0] or 'free'

        return {
            'plan': plan,
            'status': result[1] or 'active',
            'start_date': result[2],
            'end_date': result[3],
            'stripe_customer_id': result[4],
            'stripe_subscription_id': result[5],
            'plan_details': SUBSCRIPTION_PLANS.get(plan, SUBSCRIPTION_PLANS['free'])
        }

    def get_usage_today(self, user_id: int) -> Dict[str, int]:
        """
        Get user's usage for today

        Args:
            user_id: User ID

        Returns:
            Dictionary with usage counts
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        today = datetime.now().date()

        cursor.execute("""
            SELECT queries_count, api_calls_count, export_count
            FROM usage_tracking
            WHERE user_id = ? AND date = ?
        """, (user_id, today))

        result = cursor.fetchone()
        conn.close()

        if not result:
            return {
                'queries_count': 0,
                'api_calls_count': 0,
                'export_count': 0
            }

        return {
            'queries_count': result[0],
            'api_calls_count': result[1],
            'export_count': result[2]
        }

    def increment_usage(self, user_id: int, usage_type: str = 'queries'):
        """
        Increment usage counter for user

        Args:
            user_id: User ID
            usage_type: Type of usage (queries, api_calls, export)
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        today = datetime.now().date()
        field_map = {
            'queries': 'queries_count',
            'api_calls': 'api_calls_count',
            'export': 'export_count'
        }

        field = field_map.get(usage_type, 'queries_count')

        # Insert or update usage record
        cursor.execute(f"""
            INSERT INTO usage_tracking (user_id, date, {field})
            VALUES (?, ?, 1)
            ON CONFLICT(user_id, date) DO UPDATE SET
                {field} = {field} + 1,
                updated_at = CURRENT_TIMESTAMP
        """, (user_id, today))

        conn.commit()
        conn.close()

    def check_usage_limit(self, user_id: int, usage_type: str = 'queries') -> Dict[str, Any]:
        """
        Check if user has exceeded usage limits

        Args:
            user_id: User ID
            usage_type: Type of usage to check

        Returns:
            Dictionary with limit check results
        """
        subscription = self.get_user_subscription(user_id)
        if not subscription:
            return {'allowed': False, 'reason': 'No subscription found'}

        plan = subscription['plan']
        plan_details = SUBSCRIPTION_PLANS.get(plan, SUBSCRIPTION_PLANS['free'])

        # Check subscription status
        if subscription['status'] != 'active':
            return {'allowed': False, 'reason': 'Subscription not active'}

        # Check expiration
        if subscription['end_date']:
            end_date = datetime.fromisoformat(subscription['end_date'])
            if datetime.now() > end_date:
                return {'allowed': False, 'reason': 'Subscription expired'}

        # Check query limits
        if usage_type == 'queries':
            limit = plan_details['limits']['queries_per_day']

            # -1 means unlimited
            if limit == -1:
                return {'allowed': True, 'limit': -1, 'used': 0}

            usage = self.get_usage_today(user_id)
            used = usage['queries_count']

            if used >= limit:
                return {
                    'allowed': False,
                    'reason': f'Daily query limit reached ({limit} queries)',
                    'limit': limit,
                    'used': used
                }

            return {
                'allowed': True,
                'limit': limit,
                'used': used,
                'remaining': limit - used
            }

        # Check feature access
        if usage_type in plan_details['limits']:
            allowed = plan_details['limits'][usage_type]
            if not allowed:
                return {
                    'allowed': False,
                    'reason': f'{usage_type.replace("_", " ").title()} not available in {plan_details["name"]} plan'
                }
            return {'allowed': True}

        return {'allowed': True}

    def create_stripe_customer(self, user_id: int, email: str, name: Optional[str] = None) -> Optional[str]:
        """
        Create Stripe customer for user

        Args:
            user_id: User ID
            email: User email
            name: User name

        Returns:
            Stripe customer ID
        """
        if not self.stripe_api_key:
            print("[WARNING] Stripe API key not configured")
            return None

        try:
            customer = stripe.Customer.create(
                email=email,
                name=name,
                metadata={'user_id': user_id}
            )

            # Save customer ID to database
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE users SET stripe_customer_id = ? WHERE id = ?
            """, (customer.id, user_id))
            conn.commit()
            conn.close()

            return customer.id

        except Exception as e:
            print(f"[ERROR] Failed to create Stripe customer: {e}")
            return None

    def create_subscription(self, user_id: int, plan: str, stripe_customer_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Create subscription for user

        Args:
            user_id: User ID
            plan: Plan name (free, pro, enterprise)
            stripe_customer_id: Stripe customer ID (optional)

        Returns:
            Subscription creation result
        """
        if plan not in SUBSCRIPTION_PLANS:
            return {'success': False, 'error': 'Invalid plan'}

        plan_details = SUBSCRIPTION_PLANS[plan]

        # Free plan doesn't require Stripe
        if plan == 'free':
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE users SET
                    subscription_plan = ?,
                    subscription_status = 'active',
                    subscription_start_date = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (plan, user_id))

            conn.commit()
            conn.close()

            return {'success': True, 'plan': plan, 'status': 'active'}

        # Paid plans require Stripe
        if not self.stripe_api_key:
            return {'success': False, 'error': 'Payment system not configured'}

        if not stripe_customer_id:
            return {'success': False, 'error': 'Stripe customer ID required'}

        try:
            # Create Stripe subscription
            subscription = stripe.Subscription.create(
                customer=stripe_customer_id,
                items=[{'price': plan_details['price_id']}],
                metadata={'user_id': user_id, 'plan': plan}
            )

            # Update database
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE users SET
                    subscription_plan = ?,
                    subscription_status = ?,
                    subscription_start_date = ?,
                    subscription_end_date = ?,
                    stripe_subscription_id = ?
                WHERE id = ?
            """, (
                plan,
                subscription.status,
                datetime.fromtimestamp(subscription.current_period_start),
                datetime.fromtimestamp(subscription.current_period_end),
                subscription.id,
                user_id
            ))

            conn.commit()
            conn.close()

            return {
                'success': True,
                'plan': plan,
                'status': subscription.status,
                'subscription_id': subscription.id
            }

        except Exception as e:
            print(f"[ERROR] Failed to create subscription: {e}")
            return {'success': False, 'error': str(e)}

    def cancel_subscription(self, user_id: int) -> Dict[str, Any]:
        """
        Cancel user's subscription

        Args:
            user_id: User ID

        Returns:
            Cancellation result
        """
        subscription = self.get_user_subscription(user_id)
        if not subscription:
            return {'success': False, 'error': 'No subscription found'}

        # If Stripe subscription exists, cancel it
        if subscription['stripe_subscription_id'] and self.stripe_api_key:
            try:
                stripe.Subscription.delete(subscription['stripe_subscription_id'])
            except Exception as e:
                print(f"[ERROR] Failed to cancel Stripe subscription: {e}")

        # Downgrade to free plan
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE users SET
                subscription_plan = 'free',
                subscription_status = 'active',
                stripe_subscription_id = NULL
            WHERE id = ?
        """, (user_id,))

        conn.commit()
        conn.close()

        return {'success': True, 'message': 'Subscription cancelled, downgraded to Free plan'}

    def get_payment_history(self, user_id: int, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get user's payment history

        Args:
            user_id: User ID
            limit: Number of records to return

        Returns:
            List of payment records
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT amount, currency, status, plan, period_start, period_end, created_at
            FROM payment_history
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT ?
        """, (user_id, limit))

        results = cursor.fetchall()
        conn.close()

        payments = []
        for row in results:
            payments.append({
                'amount': row[0],
                'currency': row[1],
                'status': row[2],
                'plan': row[3],
                'period_start': row[4],
                'period_end': row[5],
                'date': row[6]
            })

        return payments

    @staticmethod
    def get_all_plans() -> Dict[str, Dict[str, Any]]:
        """Get all available subscription plans"""
        return SUBSCRIPTION_PLANS
