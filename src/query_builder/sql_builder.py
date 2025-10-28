"""
SQL Query Builder - Supports MySQL, PostgreSQL, SQLite
"""

from typing import Dict, Any, List, Optional
from .base_query_builder import BaseQueryBuilder, DatabaseType, QueryType, QueryResponse
import re


class SQLQueryBuilder(BaseQueryBuilder):
    """
    Universal SQL Query Builder
    Supports: MySQL, PostgreSQL, SQLite
    """

    def __init__(self, database_type: DatabaseType = DatabaseType.SQLITE):
        """Initialize SQL query builder"""
        if database_type not in [DatabaseType.MYSQL, DatabaseType.POSTGRESQL, DatabaseType.SQLITE]:
            raise ValueError(f"Unsupported SQL database type: {database_type}")

        super().__init__(database_type)
        self.placeholder = self._get_placeholder()

    def _get_placeholder(self) -> str:
        """Get appropriate placeholder for database type"""
        if self.database_type == DatabaseType.POSTGRESQL:
            return "%s"
        elif self.database_type == DatabaseType.MYSQL:
            return "%s"
        else:  # SQLite
            return "?"

    def build_select(self, table: str, columns: List[str] = None,
                     where: Dict[str, Any] = None, limit: int = None,
                     order_by: str = None, distinct: bool = False,
                     offset: int = None) -> str:
        """Build SELECT query"""

        # SELECT clause
        distinct_clause = "DISTINCT " if distinct else ""
        if columns:
            cols = ", ".join(columns)
        else:
            cols = "*"

        query = f"SELECT {distinct_clause}{cols} FROM {table}"

        # WHERE clause
        if where:
            conditions = self._build_where_clause(where)
            query += f" WHERE {conditions}"

        # ORDER BY clause
        if order_by:
            query += f" ORDER BY {order_by}"

        # LIMIT clause
        if limit:
            query += f" LIMIT {limit}"

        # OFFSET clause
        if offset:
            query += f" OFFSET {offset}"

        return query + ";"

    def build_insert(self, table: str, data: Dict[str, Any]) -> str:
        """Build INSERT query"""
        columns = ", ".join(data.keys())
        placeholders = ", ".join([self.placeholder] * len(data))

        query = f"INSERT INTO {table} ({columns}) VALUES ({placeholders});"
        return query

    def build_update(self, table: str, data: Dict[str, Any],
                     where: Dict[str, Any]) -> str:
        """Build UPDATE query"""
        set_clause = ", ".join([f"{k} = {self.placeholder}" for k in data.keys()])
        query = f"UPDATE {table} SET {set_clause}"

        if where:
            conditions = self._build_where_clause(where)
            query += f" WHERE {conditions}"

        return query + ";"

    def build_delete(self, table: str, where: Dict[str, Any]) -> str:
        """Build DELETE query"""
        query = f"DELETE FROM {table}"

        if where:
            conditions = self._build_where_clause(where)
            query += f" WHERE {conditions}"

        return query + ";"

    def build_count(self, table: str, where: Dict[str, Any] = None) -> str:
        """Build COUNT query"""
        query = f"SELECT COUNT(*) as count FROM {table}"

        if where:
            conditions = self._build_where_clause(where)
            query += f" WHERE {conditions}"

        return query + ";"

    def build_aggregate(self, table: str, aggregation: str,
                       column: str, where: Dict[str, Any] = None,
                       group_by: str = None) -> str:
        """Build aggregation query (AVG, SUM, MIN, MAX)"""
        agg_upper = aggregation.upper()
        query = f"SELECT {agg_upper}({column}) as {aggregation}_{column}"

        if group_by:
            query = f"SELECT {group_by}, {agg_upper}({column}) as {aggregation}_{column}"

        query += f" FROM {table}"

        if where:
            conditions = self._build_where_clause(where)
            query += f" WHERE {conditions}"

        if group_by:
            query += f" GROUP BY {group_by}"

        return query + ";"

    def build_join(self, table1: str, table2: str, join_type: str,
                   on_condition: str, columns: List[str] = None,
                   where: Dict[str, Any] = None) -> str:
        """Build JOIN query"""

        # Validate join type
        join_type_upper = join_type.upper()
        valid_joins = ['INNER', 'LEFT', 'RIGHT', 'FULL OUTER']
        if join_type_upper not in valid_joins:
            join_type_upper = 'INNER'

        # SELECT clause
        if columns:
            cols = ", ".join(columns)
        else:
            cols = "*"

        query = f"SELECT {cols} FROM {table1} {join_type_upper} JOIN {table2} ON {on_condition}"

        # WHERE clause
        if where:
            conditions = self._build_where_clause(where)
            query += f" WHERE {conditions}"

        return query + ";"

    def _build_where_clause(self, where: Dict[str, Any]) -> str:
        """Build WHERE clause from dictionary"""
        conditions = []

        for key, value in where.items():
            # Handle special operators
            if isinstance(value, dict):
                for op, val in value.items():
                    if op == '$gt':
                        conditions.append(f"{key} > {self._format_value(val)}")
                    elif op == '$gte':
                        conditions.append(f"{key} >= {self._format_value(val)}")
                    elif op == '$lt':
                        conditions.append(f"{key} < {self._format_value(val)}")
                    elif op == '$lte':
                        conditions.append(f"{key} <= {self._format_value(val)}")
                    elif op == '$ne':
                        conditions.append(f"{key} != {self._format_value(val)}")
                    elif op == '$in':
                        vals = ", ".join([self._format_value(v) for v in val])
                        conditions.append(f"{key} IN ({vals})")
                    elif op == '$like':
                        conditions.append(f"{key} LIKE {self._format_value(val)}")
                    elif op == '$between':
                        conditions.append(f"{key} BETWEEN {self._format_value(val[0])} AND {self._format_value(val[1])}")
            else:
                conditions.append(f"{key} = {self._format_value(value)}")

        return " AND ".join(conditions)

    def _format_value(self, value: Any) -> str:
        """Format value for SQL query"""
        if isinstance(value, str):
            # Escape single quotes
            escaped = value.replace("'", "''")
            return f"'{escaped}'"
        elif value is None:
            return "NULL"
        elif isinstance(value, bool):
            return "TRUE" if value else "FALSE"
        else:
            return str(value)

    def parse_natural_language(self, query: str, schema: Dict[str, Any] = None) -> QueryResponse:
        """
        Parse natural language query to SQL
        This is a simple pattern-based implementation
        For production, use the ML model
        """
        query_lower = query.lower().strip()

        # Import the enhanced converter if available
        try:
            from ..modules.free_text_to_sql import FreeTextToSQLConverter
            converter = FreeTextToSQLConverter()
            sql_query = converter.convert(query, schema)

            if sql_query:
                return QueryResponse(
                    query=sql_query,
                    query_type=QueryType.SELECT,  # Determine from query
                    database_type=self.database_type,
                    confidence=0.85
                )
        except Exception as e:
            print(f"Enhanced converter not available: {e}")

        # Fallback simple patterns
        if any(word in query_lower for word in ['show', 'get', 'list', 'select']):
            # Simple SELECT query
            # Extract table name (simplified)
            words = query_lower.split()
            table = words[-1] if words else "unknown_table"

            return QueryResponse(
                query=f"SELECT * FROM {table};",
                query_type=QueryType.SELECT,
                database_type=self.database_type,
                confidence=0.5
            )

        return QueryResponse(
            query="",
            query_type=QueryType.SELECT,
            database_type=self.database_type,
            confidence=0.0,
            explanation="Could not parse query"
        )

    def get_query_syntax(self) -> str:
        """Return SQL syntax identifier"""
        return f"SQL ({self.database_type.value})"

    def validate_query(self, query: str) -> Dict[str, Any]:
        """Validate SQL query"""
        errors = []
        warnings = []

        # Check for dangerous operations
        dangerous_ops = ['DROP', 'TRUNCATE', 'ALTER']
        query_upper = query.upper()

        for op in dangerous_ops:
            if re.search(rf'\b{op}\b', query_upper):
                errors.append(f"Dangerous operation detected: {op}")

        # Check for balanced parentheses
        if query.count('(') != query.count(')'):
            errors.append("Unbalanced parentheses")

        # Check if query ends with semicolon
        if not query.strip().endswith(';'):
            warnings.append("Query should end with semicolon")

        return {
            'valid': len(errors) == 0,
            'query': query,
            'errors': errors,
            'warnings': warnings
        }

    def build_bulk_insert(self, table: str, data_list: List[Dict[str, Any]]) -> str:
        """Build bulk INSERT query"""
        if not data_list:
            return ""

        columns = ", ".join(data_list[0].keys())

        # Build values for all rows
        values_list = []
        for data in data_list:
            placeholders = ", ".join([self.placeholder] * len(data))
            values_list.append(f"({placeholders})")

        values_str = ", ".join(values_list)

        return f"INSERT INTO {table} ({columns}) VALUES {values_str};"

    def build_upsert(self, table: str, data: Dict[str, Any],
                     conflict_columns: List[str]) -> str:
        """Build UPSERT query (INSERT ... ON CONFLICT / ON DUPLICATE KEY)"""

        if self.database_type == DatabaseType.POSTGRESQL:
            # PostgreSQL syntax
            columns = ", ".join(data.keys())
            placeholders = ", ".join([self.placeholder] * len(data))
            conflict_cols = ", ".join(conflict_columns)

            update_clause = ", ".join([f"{k} = EXCLUDED.{k}" for k in data.keys()])

            return f"""INSERT INTO {table} ({columns}) VALUES ({placeholders})
                      ON CONFLICT ({conflict_cols}) DO UPDATE SET {update_clause};"""

        elif self.database_type == DatabaseType.MYSQL:
            # MySQL syntax
            columns = ", ".join(data.keys())
            placeholders = ", ".join([self.placeholder] * len(data))

            update_clause = ", ".join([f"{k} = VALUES({k})" for k in data.keys()])

            return f"""INSERT INTO {table} ({columns}) VALUES ({placeholders})
                      ON DUPLICATE KEY UPDATE {update_clause};"""

        else:
            # SQLite - use INSERT OR REPLACE
            columns = ", ".join(data.keys())
            placeholders = ", ".join([self.placeholder] * len(data))

            return f"INSERT OR REPLACE INTO {table} ({columns}) VALUES ({placeholders});"
