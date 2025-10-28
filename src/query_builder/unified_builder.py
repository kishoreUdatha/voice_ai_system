"""
Unified Query Builder - Supports all SQL and NoSQL databases
"""

from typing import Dict, Any, List, Optional, Union
from .base_query_builder import BaseQueryBuilder, DatabaseType, QueryType, QueryResponse, QueryRequest
from .sql_builder import SQLQueryBuilder
from .nosql_builder import NoSQLQueryBuilder


class UnifiedQueryBuilder:
    """
    Unified interface for all query builders
    Automatically selects appropriate builder based on database type
    """

    def __init__(self):
        """Initialize unified query builder"""
        self.builders = {}
        self.current_database_type = None
        self.current_builder = None

        # Pre-initialize all builders
        self._initialize_builders()

    def _initialize_builders(self):
        """Initialize all supported query builders"""
        # SQL builders
        for db_type in [DatabaseType.MYSQL, DatabaseType.POSTGRESQL, DatabaseType.SQLITE]:
            self.builders[db_type] = SQLQueryBuilder(db_type)

        # NoSQL builders
        for db_type in [DatabaseType.MONGODB, DatabaseType.REDIS]:
            self.builders[db_type] = NoSQLQueryBuilder(db_type)

    def set_database(self, database_type: DatabaseType):
        """
        Set the current database type

        Args:
            database_type: Type of database to use
        """
        if database_type not in self.builders:
            raise ValueError(f"Unsupported database type: {database_type}")

        self.current_database_type = database_type
        self.current_builder = self.builders[database_type]
        print(f"[Unified Builder] Switched to {database_type.value}")

    def get_builder(self, database_type: DatabaseType = None) -> BaseQueryBuilder:
        """
        Get query builder for specific database type

        Args:
            database_type: Type of database (uses current if not specified)

        Returns:
            Query builder instance
        """
        db_type = database_type or self.current_database_type

        if db_type is None:
            raise ValueError("No database type specified. Use set_database() first.")

        return self.builders[db_type]

    def build_query_from_request(self, request: QueryRequest) -> QueryResponse:
        """
        Build query from structured request

        Args:
            request: QueryRequest object

        Returns:
            QueryResponse with generated query
        """
        builder = self.get_builder(request.database_type)

        # Set schema if provided
        if request.schema:
            builder.set_schema(request.schema)

        # Parse natural language
        return builder.parse_natural_language(request.natural_language, request.schema)

    def build_select(self, table: str, database_type: DatabaseType = None,
                     **kwargs) -> str:
        """Build SELECT query for specified database"""
        builder = self.get_builder(database_type)
        return builder.build_select(table, **kwargs)

    def build_insert(self, table: str, data: Dict[str, Any],
                     database_type: DatabaseType = None) -> str:
        """Build INSERT query for specified database"""
        builder = self.get_builder(database_type)
        return builder.build_insert(table, data)

    def build_update(self, table: str, data: Dict[str, Any],
                     where: Dict[str, Any], database_type: DatabaseType = None) -> str:
        """Build UPDATE query for specified database"""
        builder = self.get_builder(database_type)
        return builder.build_update(table, data, where)

    def build_delete(self, table: str, where: Dict[str, Any],
                     database_type: DatabaseType = None) -> str:
        """Build DELETE query for specified database"""
        builder = self.get_builder(database_type)
        return builder.build_delete(table, where)

    def build_count(self, table: str, where: Dict[str, Any] = None,
                    database_type: DatabaseType = None) -> str:
        """Build COUNT query for specified database"""
        builder = self.get_builder(database_type)
        return builder.build_count(table, where)

    def build_aggregate(self, table: str, aggregation: str, column: str,
                       where: Dict[str, Any] = None, group_by: str = None,
                       database_type: DatabaseType = None) -> str:
        """Build aggregation query for specified database"""
        builder = self.get_builder(database_type)
        return builder.build_aggregate(table, aggregation, column, where, group_by)

    def build_join(self, table1: str, table2: str, join_type: str,
                   on_condition: str, columns: List[str] = None,
                   where: Dict[str, Any] = None,
                   database_type: DatabaseType = None) -> str:
        """Build JOIN query for specified database"""
        builder = self.get_builder(database_type)
        return builder.build_join(table1, table2, join_type, on_condition, columns, where)

    def parse_natural_language(self, query: str, database_type: DatabaseType = None,
                              schema: Dict[str, Any] = None) -> QueryResponse:
        """
        Parse natural language query for any database type

        Args:
            query: Natural language query
            database_type: Target database type
            schema: Database schema

        Returns:
            QueryResponse with generated query
        """
        builder = self.get_builder(database_type)

        if schema:
            builder.set_schema(schema)

        return builder.parse_natural_language(query, schema)

    def translate_query(self, query: str, from_db: DatabaseType,
                       to_db: DatabaseType, schema: Dict[str, Any] = None) -> str:
        """
        Translate query from one database type to another

        Args:
            query: Query in source database language
            from_db: Source database type
            to_db: Target database type
            schema: Database schema

        Returns:
            Translated query for target database
        """
        # Parse the source query
        source_builder = self.get_builder(from_db)

        if schema:
            source_builder.set_schema(schema)

        # For now, we'll use natural language as intermediate representation
        # In production, implement proper query AST parsing and translation

        # Get natural language interpretation
        response = source_builder.parse_natural_language(query, schema)

        if response.confidence < 0.5:
            raise ValueError("Could not parse source query with sufficient confidence")

        # Generate query for target database
        target_builder = self.get_builder(to_db)

        if schema:
            target_builder.set_schema(schema)

        target_response = target_builder.parse_natural_language(response.explanation or query, schema)

        return target_response.query

    def validate_query(self, query: str, database_type: DatabaseType = None) -> Dict[str, Any]:
        """Validate query for specified database"""
        builder = self.get_builder(database_type)
        return builder.validate_query(query)

    def get_supported_databases(self) -> List[str]:
        """Get list of all supported database types"""
        return [db_type.value for db_type in self.builders.keys()]

    def get_database_info(self, database_type: DatabaseType = None) -> Dict[str, Any]:
        """Get information about a database type"""
        builder = self.get_builder(database_type)

        return {
            'database_type': builder.database_type.value,
            'query_syntax': builder.get_query_syntax(),
            'is_sql': builder.database_type in [DatabaseType.MYSQL, DatabaseType.POSTGRESQL, DatabaseType.SQLITE],
            'is_nosql': builder.database_type in [DatabaseType.MONGODB, DatabaseType.REDIS],
            'supports_joins': builder.database_type in [DatabaseType.MYSQL, DatabaseType.POSTGRESQL, DatabaseType.SQLITE, DatabaseType.MONGODB],
            'supports_transactions': builder.database_type in [DatabaseType.MYSQL, DatabaseType.POSTGRESQL, DatabaseType.SQLITE, DatabaseType.MONGODB]
        }

    def batch_generate_queries(self, queries: List[str], database_type: DatabaseType = None,
                              schema: Dict[str, Any] = None) -> List[QueryResponse]:
        """
        Generate multiple queries in batch

        Args:
            queries: List of natural language queries
            database_type: Target database type
            schema: Database schema

        Returns:
            List of QueryResponse objects
        """
        builder = self.get_builder(database_type)

        if schema:
            builder.set_schema(schema)

        responses = []
        for query in queries:
            response = builder.parse_natural_language(query, schema)
            responses.append(response)

        return responses

    def explain_query(self, query: str, database_type: DatabaseType = None) -> str:
        """
        Generate human-readable explanation of a query

        Args:
            query: Query to explain
            database_type: Database type of the query

        Returns:
            Human-readable explanation
        """
        builder = self.get_builder(database_type)

        # Basic query analysis
        query_upper = query.upper()

        explanations = []

        # Detect query type
        if 'SELECT' in query_upper or 'find(' in query.lower():
            explanations.append("This query retrieves data from the database.")

        if 'INSERT' in query_upper or 'insertOne(' in query.lower():
            explanations.append("This query inserts new data into the database.")

        if 'UPDATE' in query_upper or 'updateOne(' in query.lower():
            explanations.append("This query modifies existing data in the database.")

        if 'DELETE' in query_upper or 'deleteOne(' in query.lower():
            explanations.append("This query removes data from the database.")

        if 'WHERE' in query_upper or '"$match"' in query:
            explanations.append("It includes filtering conditions to select specific records.")

        if 'JOIN' in query_upper or '$lookup' in query:
            explanations.append("It combines data from multiple tables/collections.")

        if 'GROUP BY' in query_upper or '$group' in query:
            explanations.append("It groups results by specific fields.")

        if 'ORDER BY' in query_upper or '.sort(' in query:
            explanations.append("Results are sorted in a specific order.")

        if 'LIMIT' in query_upper or '.limit(' in query:
            explanations.append("The number of results is limited.")

        if not explanations:
            explanations.append("This is a database query.")

        return " ".join(explanations)

    def __repr__(self) -> str:
        """String representation"""
        current_db = self.current_database_type.value if self.current_database_type else "None"
        return f"UnifiedQueryBuilder(current_database={current_db}, supported={len(self.builders)} databases)"
