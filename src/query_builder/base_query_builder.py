"""
Base Query Builder - Abstract class for all query builders
"""

from abc import ABC, abstractmethod
from enum import Enum
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass


class QueryType(Enum):
    """Types of database queries"""
    SELECT = "select"
    INSERT = "insert"
    UPDATE = "update"
    DELETE = "delete"
    COUNT = "count"
    AGGREGATE = "aggregate"
    JOIN = "join"
    FIND = "find"  # NoSQL
    FIND_ONE = "find_one"  # NoSQL
    UPDATE_MANY = "update_many"  # NoSQL
    DELETE_MANY = "delete_many"  # NoSQL


class DatabaseType(Enum):
    """Supported database types"""
    MYSQL = "mysql"
    POSTGRESQL = "postgresql"
    SQLITE = "sqlite"
    MONGODB = "mongodb"
    REDIS = "redis"
    CASSANDRA = "cassandra"


@dataclass
class QueryRequest:
    """Structured query request"""
    natural_language: str
    database_type: DatabaseType
    schema: Optional[Dict[str, Any]] = None
    collection: Optional[str] = None  # For NoSQL
    table: Optional[str] = None  # For SQL
    parameters: Optional[Dict[str, Any]] = None


@dataclass
class QueryResponse:
    """Structured query response"""
    query: str  # Generated query
    query_type: QueryType
    database_type: DatabaseType
    parameters: Optional[Dict[str, Any]] = None
    explanation: Optional[str] = None
    confidence: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None


class BaseQueryBuilder(ABC):
    """
    Abstract base class for all query builders
    Defines the interface for SQL and NoSQL query builders
    """

    def __init__(self, database_type: DatabaseType):
        """
        Initialize the query builder

        Args:
            database_type: Type of database this builder supports
        """
        self.database_type = database_type
        self.schema = None

    @abstractmethod
    def build_select(self, table: str, columns: List[str] = None,
                     where: Dict[str, Any] = None, limit: int = None,
                     order_by: str = None, **kwargs) -> str:
        """
        Build a SELECT query (or equivalent for NoSQL)

        Args:
            table: Table/collection name
            columns: Columns to select
            where: WHERE conditions
            limit: Number of records to limit
            order_by: Column to order by

        Returns:
            Generated query string
        """
        pass

    @abstractmethod
    def build_insert(self, table: str, data: Dict[str, Any]) -> str:
        """
        Build an INSERT query (or equivalent for NoSQL)

        Args:
            table: Table/collection name
            data: Data to insert

        Returns:
            Generated query string
        """
        pass

    @abstractmethod
    def build_update(self, table: str, data: Dict[str, Any],
                     where: Dict[str, Any]) -> str:
        """
        Build an UPDATE query (or equivalent for NoSQL)

        Args:
            table: Table/collection name
            data: Data to update
            where: WHERE conditions

        Returns:
            Generated query string
        """
        pass

    @abstractmethod
    def build_delete(self, table: str, where: Dict[str, Any]) -> str:
        """
        Build a DELETE query (or equivalent for NoSQL)

        Args:
            table: Table/collection name
            where: WHERE conditions

        Returns:
            Generated query string
        """
        pass

    @abstractmethod
    def build_count(self, table: str, where: Dict[str, Any] = None) -> str:
        """
        Build a COUNT query

        Args:
            table: Table/collection name
            where: WHERE conditions

        Returns:
            Generated query string
        """
        pass

    @abstractmethod
    def build_aggregate(self, table: str, aggregation: str,
                       column: str, where: Dict[str, Any] = None,
                       group_by: str = None) -> str:
        """
        Build an aggregation query (AVG, SUM, MIN, MAX, etc.)

        Args:
            table: Table/collection name
            aggregation: Type of aggregation (avg, sum, min, max)
            column: Column to aggregate
            where: WHERE conditions
            group_by: Column to group by

        Returns:
            Generated query string
        """
        pass

    @abstractmethod
    def build_join(self, table1: str, table2: str, join_type: str,
                   on_condition: str, columns: List[str] = None,
                   where: Dict[str, Any] = None) -> str:
        """
        Build a JOIN query (SQL only, N/A for most NoSQL)

        Args:
            table1: First table
            table2: Second table
            join_type: Type of join (inner, left, right)
            on_condition: JOIN condition
            columns: Columns to select
            where: WHERE conditions

        Returns:
            Generated query string
        """
        pass

    @abstractmethod
    def parse_natural_language(self, query: str, schema: Dict[str, Any] = None) -> QueryResponse:
        """
        Parse natural language and generate appropriate query

        Args:
            query: Natural language query
            schema: Database schema

        Returns:
            QueryResponse object with generated query
        """
        pass

    def set_schema(self, schema: Dict[str, Any]):
        """Set the database schema for query generation"""
        self.schema = schema

    def validate_query(self, query: str) -> Dict[str, Any]:
        """
        Validate the generated query

        Args:
            query: Query to validate

        Returns:
            Validation result with status and messages
        """
        return {
            'valid': True,
            'query': query,
            'warnings': [],
            'errors': []
        }

    @abstractmethod
    def get_query_syntax(self) -> str:
        """Return the query language syntax (SQL, MongoDB Query Language, etc.)"""
        pass
