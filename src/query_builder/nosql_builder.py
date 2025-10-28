"""
NoSQL Query Builder - Supports MongoDB, Redis
"""

from typing import Dict, Any, List, Optional
from .base_query_builder import BaseQueryBuilder, DatabaseType, QueryType, QueryResponse
import json


class NoSQLQueryBuilder(BaseQueryBuilder):
    """
    Universal NoSQL Query Builder
    Supports: MongoDB, Redis
    """

    def __init__(self, database_type: DatabaseType = DatabaseType.MONGODB):
        """Initialize NoSQL query builder"""
        if database_type not in [DatabaseType.MONGODB, DatabaseType.REDIS]:
            raise ValueError(f"Unsupported NoSQL database type: {database_type}")

        super().__init__(database_type)

    def build_select(self, table: str, columns: List[str] = None,
                     where: Dict[str, Any] = None, limit: int = None,
                     order_by: str = None, **kwargs) -> str:
        """Build SELECT equivalent (find for MongoDB)"""

        if self.database_type == DatabaseType.MONGODB:
            return self._build_mongodb_find(table, columns, where, limit, order_by)
        elif self.database_type == DatabaseType.REDIS:
            return self._build_redis_get(table, where)

    def build_insert(self, table: str, data: Dict[str, Any]) -> str:
        """Build INSERT equivalent"""

        if self.database_type == DatabaseType.MONGODB:
            return f"db.{table}.insertOne({json.dumps(data, indent=2)})"
        elif self.database_type == DatabaseType.REDIS:
            # Redis uses key-value, assume 'id' or '_id' as key
            key = data.get('_id') or data.get('id') or 'unknown_key'
            return f"SET {table}:{key} '{json.dumps(data)}'"

    def build_update(self, table: str, data: Dict[str, Any],
                     where: Dict[str, Any]) -> str:
        """Build UPDATE equivalent"""

        if self.database_type == DatabaseType.MONGODB:
            filter_doc = json.dumps(where, indent=2)
            update_doc = json.dumps({"$set": data}, indent=2)
            return f"db.{table}.updateOne({filter_doc}, {update_doc})"
        elif self.database_type == DatabaseType.REDIS:
            # Redis update is similar to SET
            key = where.get('_id') or where.get('id') or 'unknown_key'
            return f"SET {table}:{key} '{json.dumps(data)}'"

    def build_delete(self, table: str, where: Dict[str, Any]) -> str:
        """Build DELETE equivalent"""

        if self.database_type == DatabaseType.MONGODB:
            filter_doc = json.dumps(where, indent=2)
            return f"db.{table}.deleteOne({filter_doc})"
        elif self.database_type == DatabaseType.REDIS:
            key = where.get('_id') or where.get('id') or 'unknown_key'
            return f"DEL {table}:{key}"

    def build_count(self, table: str, where: Dict[str, Any] = None) -> str:
        """Build COUNT equivalent"""

        if self.database_type == DatabaseType.MONGODB:
            if where:
                filter_doc = json.dumps(where, indent=2)
                return f"db.{table}.countDocuments({filter_doc})"
            else:
                return f"db.{table}.countDocuments({{}})"
        elif self.database_type == DatabaseType.REDIS:
            return f"KEYS {table}:* | COUNT"

    def build_aggregate(self, table: str, aggregation: str,
                       column: str, where: Dict[str, Any] = None,
                       group_by: str = None) -> str:
        """Build aggregation query"""

        if self.database_type == DatabaseType.MONGODB:
            pipeline = []

            # Match stage (WHERE equivalent)
            if where:
                pipeline.append({"$match": where})

            # Group stage
            if group_by:
                group_stage = {
                    "$group": {
                        "_id": f"${group_by}",
                        f"{aggregation}_{column}": {f"${aggregation}": f"${column}"}
                    }
                }
            else:
                group_stage = {
                    "$group": {
                        "_id": None,
                        f"{aggregation}_{column}": {f"${aggregation}": f"${column}"}
                    }
                }

            pipeline.append(group_stage)

            return f"db.{table}.aggregate({json.dumps(pipeline, indent=2)})"

        elif self.database_type == DatabaseType.REDIS:
            return f"# Redis does not support aggregation natively. Use RedisJSON or application logic."

    def build_join(self, table1: str, table2: str, join_type: str,
                   on_condition: str, columns: List[str] = None,
                   where: Dict[str, Any] = None) -> str:
        """Build JOIN equivalent (MongoDB $lookup)"""

        if self.database_type == DatabaseType.MONGODB:
            # MongoDB $lookup (left outer join equivalent)
            pipeline = [
                {
                    "$lookup": {
                        "from": table2,
                        "localField": on_condition.split('=')[0].strip(),
                        "foreignField": on_condition.split('=')[1].strip() if '=' in on_condition else "_id",
                        "as": f"{table2}_data"
                    }
                }
            ]

            if where:
                pipeline.insert(0, {"$match": where})

            if columns:
                project = {col: 1 for col in columns}
                pipeline.append({"$project": project})

            return f"db.{table1}.aggregate({json.dumps(pipeline, indent=2)})"

        elif self.database_type == DatabaseType.REDIS:
            return "# Redis does not support JOIN operations. Use application logic."

    def _build_mongodb_find(self, collection: str, fields: List[str] = None,
                           filter_doc: Dict[str, Any] = None,
                           limit: int = None, sort: str = None) -> str:
        """Build MongoDB find query"""

        # Filter document
        filter_str = json.dumps(filter_doc, indent=2) if filter_doc else "{}"

        # Projection document
        if fields:
            projection = {field: 1 for field in fields}
            projection_str = json.dumps(projection)
            query = f"db.{collection}.find({filter_str}, {projection_str})"
        else:
            query = f"db.{collection}.find({filter_str})"

        # Sort
        if sort:
            # Assume format "field:1" or "field:-1"
            sort_order = 1 if ':1' in sort or sort.endswith('asc') else -1
            sort_field = sort.split(':')[0].strip()
            query += f".sort({{{sort_field}: {sort_order}}})"

        # Limit
        if limit:
            query += f".limit({limit})"

        return query

    def _build_redis_get(self, key_pattern: str, filter_doc: Dict[str, Any] = None) -> str:
        """Build Redis GET query"""
        if filter_doc and '_id' in filter_doc:
            key = f"{key_pattern}:{filter_doc['_id']}"
        else:
            key = f"{key_pattern}:*"

        if '*' in key:
            return f"KEYS {key}"
        else:
            return f"GET {key}"

    def parse_natural_language(self, query: str, schema: Dict[str, Any] = None) -> QueryResponse:
        """
        Parse natural language to NoSQL query
        """
        query_lower = query.lower().strip()

        # Detect collection/table name
        collection = self._extract_collection(query_lower, schema)

        # Detect query type and build query
        if any(word in query_lower for word in ['find', 'show', 'get', 'list']):
            # Find/Select query
            filter_doc = self._extract_filters(query_lower)
            generated_query = self.build_select(collection, where=filter_doc)

            return QueryResponse(
                query=generated_query,
                query_type=QueryType.FIND,
                database_type=self.database_type,
                confidence=0.7
            )

        elif any(word in query_lower for word in ['count', 'how many']):
            # Count query
            filter_doc = self._extract_filters(query_lower)
            generated_query = self.build_count(collection, where=filter_doc)

            return QueryResponse(
                query=generated_query,
                query_type=QueryType.COUNT,
                database_type=self.database_type,
                confidence=0.7
            )

        elif any(word in query_lower for word in ['average', 'sum', 'min', 'max']):
            # Aggregation query
            agg_type = None
            if 'average' in query_lower or 'avg' in query_lower:
                agg_type = 'avg'
            elif 'sum' in query_lower or 'total' in query_lower:
                agg_type = 'sum'
            elif 'min' in query_lower or 'minimum' in query_lower:
                agg_type = 'min'
            elif 'max' in query_lower or 'maximum' in query_lower:
                agg_type = 'max'

            column = self._extract_column(query_lower)
            generated_query = self.build_aggregate(collection, agg_type, column)

            return QueryResponse(
                query=generated_query,
                query_type=QueryType.AGGREGATE,
                database_type=self.database_type,
                confidence=0.6
            )

        return QueryResponse(
            query="",
            query_type=QueryType.FIND,
            database_type=self.database_type,
            confidence=0.0,
            explanation="Could not parse NoSQL query"
        )

    def _extract_collection(self, query: str, schema: Dict[str, Any] = None) -> str:
        """Extract collection/table name from query"""
        if schema:
            for collection_name in schema.keys():
                if collection_name.lower() in query:
                    return collection_name

        # Fallback: assume last word is collection
        words = query.split()
        return words[-1] if words else "unknown_collection"

    def _extract_filters(self, query: str) -> Dict[str, Any]:
        """Extract filter conditions from natural language"""
        filters = {}

        # Simple pattern matching for common filters
        # "where price > 100" → {"price": {"$gt": 100}}
        import re

        # Greater than
        gt_match = re.search(r'(\w+)\s+(?:>|greater\s+than)\s+(\d+)', query)
        if gt_match:
            field, value = gt_match.groups()
            filters[field] = {"$gt": int(value)}

        # Less than
        lt_match = re.search(r'(\w+)\s+(?:<|less\s+than)\s+(\d+)', query)
        if lt_match:
            field, value = lt_match.groups()
            filters[field] = {"$lt": int(value)}

        # Equals
        eq_match = re.search(r'(\w+)\s+(?:=|equals?|is)\s+["\']?([^"\']+)["\']?', query)
        if eq_match:
            field, value = eq_match.groups()
            # Try to convert to number if possible
            try:
                filters[field] = int(value)
            except ValueError:
                filters[field] = value.strip()

        return filters

    def _extract_column(self, query: str) -> str:
        """Extract column name from aggregation query"""
        # Look for patterns like "average price", "sum of quantity"
        import re

        match = re.search(r'(?:average|sum|min|max)\s+(?:of\s+)?(\w+)', query)
        if match:
            return match.group(1)

        return "value"  # Default

    def get_query_syntax(self) -> str:
        """Return query language syntax"""
        if self.database_type == DatabaseType.MONGODB:
            return "MongoDB Query Language"
        elif self.database_type == DatabaseType.REDIS:
            return "Redis Commands"
        return "NoSQL"

    def validate_query(self, query: str) -> Dict[str, Any]:
        """Validate NoSQL query"""
        errors = []
        warnings = []

        if self.database_type == DatabaseType.MONGODB:
            # Check for valid MongoDB syntax
            if not query.startswith('db.'):
                errors.append("MongoDB queries should start with 'db.'")

            # Check for balanced braces
            if query.count('{') != query.count('}'):
                errors.append("Unbalanced braces in MongoDB query")

        elif self.database_type == DatabaseType.REDIS:
            # Check for valid Redis commands
            valid_commands = ['GET', 'SET', 'DEL', 'KEYS', 'HGET', 'HSET', 'LPUSH', 'RPUSH']
            command = query.split()[0].upper() if query.split() else ""

            if command and command not in valid_commands:
                warnings.append(f"Uncommon Redis command: {command}")

        return {
            'valid': len(errors) == 0,
            'query': query,
            'errors': errors,
            'warnings': warnings
        }

    def build_find_one(self, collection: str, filter_doc: Dict[str, Any]) -> str:
        """Build findOne query (MongoDB)"""
        if self.database_type == DatabaseType.MONGODB:
            filter_str = json.dumps(filter_doc, indent=2)
            return f"db.{collection}.findOne({filter_str})"
        return self.build_select(collection, where=filter_doc, limit=1)

    def build_update_many(self, collection: str, filter_doc: Dict[str, Any],
                         update_doc: Dict[str, Any]) -> str:
        """Build updateMany query (MongoDB)"""
        if self.database_type == DatabaseType.MONGODB:
            filter_str = json.dumps(filter_doc, indent=2)
            update_str = json.dumps({"$set": update_doc}, indent=2)
            return f"db.{collection}.updateMany({filter_str}, {update_str})"
        return self.build_update(collection, update_doc, filter_doc)

    def build_delete_many(self, collection: str, filter_doc: Dict[str, Any]) -> str:
        """Build deleteMany query (MongoDB)"""
        if self.database_type == DatabaseType.MONGODB:
            filter_str = json.dumps(filter_doc, indent=2)
            return f"db.{collection}.deleteMany({filter_str})"
        return self.build_delete(collection, filter_doc)

    def build_bulk_insert(self, collection: str, documents: List[Dict[str, Any]]) -> str:
        """Build bulk insert query"""
        if self.database_type == DatabaseType.MONGODB:
            docs_str = json.dumps(documents, indent=2)
            return f"db.{collection}.insertMany({docs_str})"
        elif self.database_type == DatabaseType.REDIS:
            # Redis bulk insert using MSET
            kv_pairs = []
            for doc in documents:
                key = doc.get('_id') or doc.get('id', f'key_{documents.index(doc)}')
                kv_pairs.append(f"{collection}:{key} '{json.dumps(doc)}'")
            return f"MSET {' '.join(kv_pairs)}"
