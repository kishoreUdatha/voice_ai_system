"""
FREE Text-to-SQL Converter
Uses pattern matching and simple NLP - No API costs!
Enhanced version with JOIN support, fuzzy matching, and comprehensive patterns.
"""

import re
from typing import Optional, Dict, Any, List, Tuple
from difflib import get_close_matches


class FreeTextToSQLConverter:
    """
    Free text-to-SQL converter using pattern matching
    No API costs, works offline, unlimited queries!

    Features:
    - JOIN queries (INNER, LEFT, RIGHT)
    - Complex WHERE clauses (AND, OR, BETWEEN, IN, LIKE)
    - Advanced aggregates (MIN, MAX, COUNT DISTINCT, GROUP_CONCAT)
    - Fuzzy table/column name matching
    - Schema-aware query generation
    """

    def __init__(self):
        """Initialize the free converter"""
        print("Free Text-to-SQL initialized (Enhanced Edition - No API costs!)")
        self.patterns = self._load_patterns()
        self.schema_cache = None
        self.relationships_cache = {}  # Cache for detected relationships

    def _load_patterns(self) -> List[Dict[str, Any]]:
        """Load comprehensive SQL generation patterns"""
        return [
            # ========== JOIN PATTERNS (MUST BE FIRST - More specific than SELECT) ==========
            # JOIN with date filter - "last week" (MUST come before simple JOINs!)
            {
                'patterns': [
                    r'(?:show|get|display|find)\s+(?:me\s+)?(?:all\s+)?(\w+)\s+with\s+(?:their\s+)?(\w+)\s+from\s+(?:the\s+)?last\s+week',
                    r'(?:show|get|display)\s+(?:me\s+)?(?:all\s+)?(\w+)\s+(?:and|with)\s+(?:their\s+)?(\w+)\s+from\s+(?:the\s+)?last\s+week',
                ],
                'template': 'SELECT * FROM {table1} INNER JOIN {table2} ON {table1}.{fk_column} = {table2}.{pk_column} WHERE {table1}.{date_column} >= datetime(\'now\', \'-7 days\');',
                'extract': ['table1', 'table2']
            },

            # JOIN with date filter - "last N days" (MUST come before simple JOINs!)
            {
                'patterns': [
                    r'(?:show|get|display|find)\s+(?:me\s+)?(?:all\s+)?(\w+)\s+with\s+(?:their\s+)?(\w+)\s+from\s+(?:the\s+)?last\s+(\d+)\s+days?',
                    r'(?:show|get|display)\s+(?:me\s+)?(?:all\s+)?(\w+)\s+(?:and|with)\s+(?:their\s+)?(\w+)\s+from\s+(?:the\s+)?last\s+(\d+)\s+days?',
                ],
                'template': 'SELECT * FROM {table1} INNER JOIN {table2} ON {table1}.{fk_column} = {table2}.{pk_column} WHERE {table1}.{date_column} >= datetime(\'now\', \'-{days} days\');',
                'extract': ['table1', 'table2', 'days']
            },

            # JOIN with date filter - "this week/month/year"
            {
                'patterns': [
                    r'(?:show|get|display)\s+(?:me\s+)?(?:all\s+)?(\w+)\s+with\s+(?:their\s+)?(\w+)\s+(?:from|in)\s+this\s+(week|month|year)',
                ],
                'template': 'SELECT * FROM {table1} INNER JOIN {table2} ON {table1}.{fk_column} = {table2}.{pk_column} WHERE {table1}.{date_column} >= datetime(\'now\', \'start of {period}\');',
                'extract': ['table1', 'table2', 'period']
            },

            # JOIN with date filter - "today"
            {
                'patterns': [
                    r'(?:show|get|display)\s+(?:me\s+)?(?:all\s+)?(\w+)\s+with\s+(?:their\s+)?(\w+)\s+(?:from|created)\s+today',
                    r'today\'?s\s+(\w+)\s+with\s+(?:their\s+)?(\w+)',
                ],
                'template': 'SELECT * FROM {table1} INNER JOIN {table2} ON {table1}.{fk_column} = {table2}.{pk_column} WHERE DATE({table1}.{date_column}) = DATE(\'now\');',
                'extract': ['table1', 'table2']
            },

            # Simple INNER JOIN
            {
                'patterns': [
                    r'(?:join|combine|merge)\s+(\w+)\s+(?:and|with)\s+(\w+)\s+on\s+(\w+)',
                    r'(?:show|get)\s+(\w+)\s+(?:joined\s+with|with)\s+(\w+)\s+on\s+(\w+)',
                ],
                'template': 'SELECT * FROM {table1} INNER JOIN {table2} ON {table1}.{join_col} = {table2}.{join_col};',
                'extract': ['table1', 'table2', 'join_col']
            },

            # JOIN with specific columns (users with orders) - THIS IS THE KEY PATTERN!
            {
                'patterns': [
                    r'(?:show|get|find|display)\s+(?:me\s+)?(?:all\s+)?(\w+)\s+(?:and|with)\s+(?:their\s+)?(\w+)',
                    r'(\w+)\s+with\s+their\s+(\w+)',
                ],
                'template': 'SELECT * FROM {table1} INNER JOIN {table2} ON {table1}.{fk_column} = {table2}.{pk_column};',
                'extract': ['table1', 'table2']
            },

            # LEFT JOIN
            {
                'patterns': [
                    r'(?:all\s+)?(\w+)\s+(?:including|with)\s+(?:their\s+)?(?:matching\s+)?(\w+)',
                    r'(?:show|get|display)\s+(?:me\s+)?all\s+(\w+)\s+and\s+their\s+(\w+)',
                ],
                'template': 'SELECT * FROM {table1} LEFT JOIN {table2} ON {table1}.{fk_column} = {table2}.{pk_column};',
                'extract': ['table1', 'table2']
            },

            # ========== BASIC SELECT PATTERNS (After JOINs) ==========
            # SELECT ALL patterns (no longer need negative lookahead since JOINs are checked first)
            {
                'patterns': [
                    r'show\s+(?:me\s+)?all\s+(\w+)',
                    r'get\s+all\s+(\w+)',
                    r'list\s+(?:all\s+)?(\w+)',
                    r'display\s+(?:all\s+)?(\w+)',
                    r'fetch\s+all\s+(\w+)',
                    r'retrieve\s+all\s+(\w+)'
                ],
                'template': 'SELECT * FROM {table};',
                'extract': ['table']
            },

            # SELECT DISTINCT patterns
            {
                'patterns': [
                    r'(?:show|get|list)\s+(?:all\s+)?(?:unique|distinct)\s+(\w+)\s+from\s+(\w+)',
                    r'distinct\s+(\w+)\s+in\s+(\w+)',
                    r'unique\s+(\w+)\s+in\s+(\w+)'
                ],
                'template': 'SELECT DISTINCT {column} FROM {table};',
                'extract': ['column', 'table']
            },

            # SELECT multiple columns (flexible - handles comma-separated and "and")
            {
                'patterns': [
                    r'(?:show|get|select|display|fetch)\s+([\w\s,]+?)\s+from\s+(\w+)',
                    r'(?:show|get|select|display)\s+(?:the\s+)?([\w\s,]+?)\s+(?:of|in)\s+(\w+)',
                ],
                'template': 'SELECT {columns} FROM {table};',
                'extract': ['columns', 'table'],
                'process_columns': True  # Special flag to process column list
            },

            # SELECT specific 2 columns (fallback for explicit "and")
            {
                'patterns': [
                    r'(?:show|get|select)\s+(\w+)\s+and\s+(\w+)\s+from\s+(\w+)',
                ],
                'template': 'SELECT {col1}, {col2} FROM {table};',
                'extract': ['col1', 'col2', 'table']
            },

            # ========== COUNT PATTERNS ==========
            {
                'patterns': [
                    r'how\s+many\s+(\w+)',
                    r'count\s+(?:the\s+)?(\w+)',
                    r'total\s+(?:number\s+of\s+)?(\w+)',
                    r'number\s+of\s+(\w+)'
                ],
                'template': 'SELECT COUNT(*) as total FROM {table};',
                'extract': ['table']
            },

            # COUNT DISTINCT
            {
                'patterns': [
                    r'(?:how\s+many|count)\s+(?:unique|distinct)\s+(\w+)\s+in\s+(\w+)',
                    r'count\s+distinct\s+(\w+)\s+from\s+(\w+)'
                ],
                'template': 'SELECT COUNT(DISTINCT {column}) as total FROM {table};',
                'extract': ['column', 'table']
            },

            # ========== WHERE CLAUSE PATTERNS ==========
            # Greater than
            {
                'patterns': [
                    r'(?:find|show|get)\s+(\w+)\s+(?:with|where)\s+(\w+)\s+(?:greater\s+than|more\s+than|>|above)\s+(["\']?\w+["\']?)',
                    r'(\w+)\s+(?:with|where)\s+(\w+)\s+>\s+(["\']?\w+["\']?)',
                ],
                'template': 'SELECT * FROM {table} WHERE {column} > {value};',
                'extract': ['table', 'column', 'value']
            },

            # Less than
            {
                'patterns': [
                    r'(?:find|show|get)\s+(\w+)\s+(?:with|where)\s+(\w+)\s+(?:less\s+than|<|below)\s+(["\']?\w+["\']?)',
                    r'(\w+)\s+(?:with|where)\s+(\w+)\s+<\s+(["\']?\w+["\']?)',
                ],
                'template': 'SELECT * FROM {table} WHERE {column} < {value};',
                'extract': ['table', 'column', 'value']
            },

            # Equals
            {
                'patterns': [
                    r'(?:find|show|get)\s+(\w+)\s+(?:with|where)\s+(\w+)\s+(?:is|equals?|=)\s+["\']?([^"\']+)["\']?',
                    r'(\w+)\s+where\s+(\w+)\s+=\s+["\']?([^"\']+)["\']?',
                ],
                'template': 'SELECT * FROM {table} WHERE {column} = \'{value}\';',
                'extract': ['table', 'column', 'value']
            },

            # BETWEEN
            {
                'patterns': [
                    r'(?:find|show|get)\s+(\w+)\s+(?:with|where)\s+(\w+)\s+between\s+(\d+)\s+and\s+(\d+)',
                    r'(\w+)\s+where\s+(\w+)\s+between\s+(\d+)\s+and\s+(\d+)',
                ],
                'template': 'SELECT * FROM {table} WHERE {column} BETWEEN {value1} AND {value2};',
                'extract': ['table', 'column', 'value1', 'value2']
            },

            # IN clause
            {
                'patterns': [
                    r'(?:find|show|get)\s+(\w+)\s+where\s+(\w+)\s+in\s+\(([^)]+)\)',
                    r'(\w+)\s+with\s+(\w+)\s+in\s+\(([^)]+)\)',
                ],
                'template': 'SELECT * FROM {table} WHERE {column} IN ({values});',
                'extract': ['table', 'column', 'values']
            },

            # LIKE pattern
            {
                'patterns': [
                    r'(?:find|show|get)\s+(\w+)\s+(?:with|where)\s+(\w+)\s+(?:like|contains|matching)\s+["\']([^"\']+)["\']',
                    r'(\w+)\s+(?:that\s+)?(?:contain|contains|match|matches)\s+["\']([^"\']+)["\']',
                ],
                'template': 'SELECT * FROM {table} WHERE {column} LIKE \'%{value}%\';',
                'extract': ['table', 'column', 'value']
            },

            # WHERE with AND
            {
                'patterns': [
                    r'(?:find|show|get)\s+(\w+)\s+where\s+(\w+)\s+>\s+(\d+)\s+and\s+(\w+)\s+<\s+(\d+)',
                    r'(\w+)\s+with\s+(\w+)\s+>\s+(\d+)\s+and\s+(\w+)\s+<\s+(\d+)',
                ],
                'template': 'SELECT * FROM {table} WHERE {col1} > {val1} AND {col2} < {val2};',
                'extract': ['table', 'col1', 'val1', 'col2', 'val2']
            },

            # WHERE with OR
            {
                'patterns': [
                    r'(?:find|show|get)\s+(\w+)\s+where\s+(\w+)\s+=\s+["\']?([^"\']+)["\']?\s+or\s+(\w+)\s+=\s+["\']?([^"\']+)["\']?',
                ],
                'template': 'SELECT * FROM {table} WHERE {col1} = \'{val1}\' OR {col2} = \'{val2}\';',
                'extract': ['table', 'col1', 'val1', 'col2', 'val2']
            },

            # ========== AGGREGATE FUNCTIONS ==========
            # MIN
            {
                'patterns': [
                    r'(?:minimum|min|lowest|smallest)\s+(\w+)\s+(?:of|in|from)\s+(\w+)',
                    r'(?:find|get|show)\s+(?:the\s+)?(?:minimum|lowest|smallest)\s+(\w+)\s+from\s+(\w+)',
                ],
                'template': 'SELECT MIN({column}) as minimum FROM {table};',
                'extract': ['column', 'table']
            },

            # MAX
            {
                'patterns': [
                    r'(?:maximum|max|highest|largest)\s+(\w+)\s+(?:of|in|from)\s+(\w+)',
                    r'(?:find|get|show)\s+(?:the\s+)?(?:maximum|highest|largest)\s+(\w+)\s+from\s+(\w+)',
                ],
                'template': 'SELECT MAX({column}) as maximum FROM {table};',
                'extract': ['column', 'table']
            },

            # AVERAGE
            {
                'patterns': [
                    r'average\s+(\w+)\s+(?:of|for|in)\s+(\w+)',
                    r'avg\s+(\w+)\s+(?:of|for|in)\s+(\w+)',
                    r'mean\s+(\w+)\s+(?:of|for|in)\s+(\w+)',
                ],
                'template': 'SELECT AVG({column}) as average FROM {table};',
                'extract': ['column', 'table']
            },

            # SUM
            {
                'patterns': [
                    r'(?:total|sum)\s+(?:of\s+)?(\w+)\s+(?:in|for|of|from)\s+(\w+)',
                    r'(?:add\s+up|sum\s+up)\s+(\w+)\s+in\s+(\w+)',
                ],
                'template': 'SELECT SUM({column}) as total FROM {table};',
                'extract': ['column', 'table']
            },

            # ========== ORDER BY PATTERNS ==========
            {
                'patterns': [
                    r'(?:show|get)\s+(\w+)\s+ordered\s+by\s+(\w+)(?:\s+(asc|desc))?',
                    r'(?:sort|order)\s+(\w+)\s+by\s+(\w+)(?:\s+(asc|desc))?',
                    r'(\w+)\s+sorted\s+by\s+(\w+)(?:\s+(asc|desc))?',
                ],
                'template': 'SELECT * FROM {table} ORDER BY {column} {direction};',
                'extract': ['table', 'column', 'direction'],
                'default': {'direction': 'ASC'}
            },

            # ORDER BY DESC specifically
            {
                'patterns': [
                    r'(?:show|get)\s+(\w+)\s+ordered\s+by\s+(\w+)\s+(?:descending|desc)',
                    r'(\w+)\s+sorted\s+by\s+(\w+)\s+(?:highest|descending|desc)',
                ],
                'template': 'SELECT * FROM {table} ORDER BY {column} DESC;',
                'extract': ['table', 'column']
            },

            # ========== LIMIT PATTERNS ==========
            {
                'patterns': [
                    r'(?:top|first)\s+(\d+)\s+(\w+)',
                    r'show\s+(?:me\s+)?(\d+)\s+(\w+)',
                    r'(?:get|fetch)\s+(\d+)\s+(\w+)',
                    r'limit\s+(\d+)\s+(\w+)',
                ],
                'template': 'SELECT * FROM {table} LIMIT {limit};',
                'extract': ['limit', 'table']
            },

            # TOP N with ORDER BY
            {
                'patterns': [
                    r'(?:top|first)\s+(\d+)\s+(\w+)\s+(?:ordered\s+)?by\s+(\w+)(?:\s+(asc|desc))?',
                    r'(\d+)\s+(\w+)\s+with\s+(?:highest|lowest)\s+(\w+)',
                ],
                'template': 'SELECT * FROM {table} ORDER BY {column} {direction} LIMIT {limit};',
                'extract': ['limit', 'table', 'column', 'direction'],
                'default': {'direction': 'DESC'}
            },

            # ========== MOST/LEAST EXPENSIVE ==========
            {
                'patterns': [
                    r'most\s+expensive\s+(\w+)',
                    r'highest\s+priced?\s+(\w+)',
                    r'most\s+costly\s+(\w+)',
                ],
                'template': 'SELECT * FROM {table} ORDER BY price DESC LIMIT 1;',
                'extract': ['table']
            },
            {
                'patterns': [
                    r'(?:least|cheapest)\s+expensive\s+(\w+)',
                    r'lowest\s+priced?\s+(\w+)',
                    r'least\s+costly\s+(\w+)',
                ],
                'template': 'SELECT * FROM {table} ORDER BY price ASC LIMIT 1;',
                'extract': ['table']
            },

            # ========== GROUP BY PATTERNS ==========
            {
                'patterns': [
                    r'(?:count|number\s+of)\s+(\w+)\s+(?:per|for\s+each|by|grouped\s+by)\s+(\w+)',
                    r'(?:how\s+many)\s+(\w+)\s+per\s+(\w+)',
                ],
                'template': 'SELECT {group_by}, COUNT(*) as count FROM {table} GROUP BY {group_by};',
                'extract': ['table', 'group_by']
            },

            # GROUP BY with aggregate
            {
                'patterns': [
                    r'(?:total|sum)\s+(\w+)\s+(?:per|for\s+each|by)\s+(\w+)\s+in\s+(\w+)',
                    r'(\w+)\s+sum\s+per\s+(\w+)\s+in\s+(\w+)',
                ],
                'template': 'SELECT {group_by}, SUM({column}) as total FROM {table} GROUP BY {group_by};',
                'extract': ['column', 'group_by', 'table']
            },

            # ========== DATE/TIME PATTERNS (Non-JOIN date filters) ==========
            {
                'patterns': [
                    r'(\w+)\s+(?:from|in|on)\s+(?:the\s+)?(?:last\s+)?(\d+)\s+days?',
                    r'recent\s+(\w+)\s+from\s+last\s+(\d+)\s+days?',
                ],
                'template': 'SELECT * FROM {table} WHERE {date_column} >= datetime(\'now\', \'-{days} days\');',
                'extract': ['table', 'days']
            },

            {
                'patterns': [
                    r'(\w+)\s+(?:created|added|made)\s+today',
                    r'today\'?s\s+(\w+)',
                ],
                'template': 'SELECT * FROM {table} WHERE DATE({date_column}) = DATE(\'now\');',
                'extract': ['table']
            },

            # ========== ADVANCED JOIN PATTERNS ==========
            # RIGHT JOIN
            {
                'patterns': [
                    r'(?:show|get)\s+all\s+(\w+)\s+with\s+(?:their\s+)?matching\s+(\w+)',
                    r'right\s+join\s+(\w+)\s+(?:and|with)\s+(\w+)',
                ],
                'template': 'SELECT * FROM {table1} RIGHT JOIN {table2} ON {table1}.id = {table2}.{table1_singular}_id;',
                'extract': ['table1', 'table2']
            },

            # FULL OUTER JOIN
            {
                'patterns': [
                    r'(?:full|complete)\s+(?:join|merge)\s+(\w+)\s+and\s+(\w+)',
                    r'all\s+(\w+)\s+and\s+all\s+(\w+)',
                ],
                'template': 'SELECT * FROM {table1} FULL OUTER JOIN {table2} ON {table1}.id = {table2}.{table1_singular}_id;',
                'extract': ['table1', 'table2']
            },

            # JOIN with WHERE clause
            {
                'patterns': [
                    r'(\w+)\s+with\s+(\w+)\s+where\s+(\w+)\s*([><=!]+)\s*(["\']?\w+["\']?)',
                ],
                'template': 'SELECT * FROM {table1} INNER JOIN {table2} ON {table1}.id = {table2}.{table1_singular}_id WHERE {column} {operator} {value};',
                'extract': ['table1', 'table2', 'column', 'operator', 'value']
            },

            # Multiple table JOIN
            {
                'patterns': [
                    r'join\s+(\w+),\s*(\w+),?\s*(?:and\s+)?(\w+)',
                ],
                'template': 'SELECT * FROM {table1} JOIN {table2} ON {table1}.id = {table2}.{table1_singular}_id JOIN {table3} ON {table2}.id = {table3}.{table2_singular}_id;',
                'extract': ['table1', 'table2', 'table3']
            },

            # ========== SUBQUERY PATTERNS ==========
            # IN subquery
            {
                'patterns': [
                    r'(\w+)\s+where\s+(\w+)\s+in\s+\((.+)\)',
                    r'(?:show|get)\s+(\w+)\s+with\s+(\w+)\s+in\s+(.+)',
                ],
                'template': 'SELECT * FROM {table} WHERE {column} IN ({values});',
                'extract': ['table', 'column', 'values']
            },

            # NOT IN
            {
                'patterns': [
                    r'(\w+)\s+where\s+(\w+)\s+not\s+in\s+(.+)',
                    r'(\w+)\s+excluding\s+(\w+)\s+in\s+(.+)',
                ],
                'template': 'SELECT * FROM {table} WHERE {column} NOT IN ({values});',
                'extract': ['table', 'column', 'values']
            },

            # EXISTS pattern
            {
                'patterns': [
                    r'(\w+)\s+(?:that|which)\s+have\s+(\w+)',
                    r'(\w+)\s+with\s+existing\s+(\w+)',
                ],
                'template': 'SELECT * FROM {table1} WHERE EXISTS (SELECT 1 FROM {table2} WHERE {table2}.{table1_singular}_id = {table1}.id);',
                'extract': ['table1', 'table2']
            },

            # ========== ADVANCED AGGREGATION PATTERNS ==========
            # Multiple aggregates
            {
                'patterns': [
                    r'(?:sum|total),?\s+(?:average|avg),?\s+and\s+count\s+(?:of\s+)?(\w+)\s+from\s+(\w+)',
                    r'statistics\s+(?:of|for)\s+(\w+)\s+in\s+(\w+)',
                ],
                'template': 'SELECT COUNT(*) as count, SUM({column}) as total, AVG({column}) as average, MIN({column}) as minimum, MAX({column}) as maximum FROM {table};',
                'extract': ['column', 'table']
            },

            # GROUP BY with multiple aggregates
            {
                'patterns': [
                    r'(?:sum|total)\s+and\s+(?:count|number)\s+(?:of\s+)?(\w+)\s+(?:per|by|for\s+each)\s+(\w+)\s+in\s+(\w+)',
                ],
                'template': 'SELECT {group_by}, SUM({column}) as total, COUNT(*) as count FROM {table} GROUP BY {group_by};',
                'extract': ['column', 'group_by', 'table']
            },

            # GROUP BY with AVG
            {
                'patterns': [
                    r'average\s+(\w+)\s+(?:per|by|for\s+each)\s+(\w+)\s+in\s+(\w+)',
                ],
                'template': 'SELECT {group_by}, AVG({column}) as average FROM {table} GROUP BY {group_by};',
                'extract': ['column', 'group_by', 'table']
            },

            # ========== HAVING CLAUSE PATTERNS ==========
            {
                'patterns': [
                    r'(?:count|number\s+of)\s+(\w+)\s+per\s+(\w+)\s+(?:having|with)\s+(?:count|total)\s*([><=]+)\s*(\d+)',
                    r'(\w+)\s+per\s+(\w+)\s+where\s+count\s*([><=]+)\s*(\d+)',
                ],
                'template': 'SELECT {group_by}, COUNT(*) as count FROM {table} GROUP BY {group_by} HAVING COUNT(*) {operator} {value};',
                'extract': ['table', 'group_by', 'operator', 'value']
            },

            # HAVING with SUM
            {
                'patterns': [
                    r'(?:total|sum)\s+(\w+)\s+per\s+(\w+)\s+(?:having|with)\s+(?:total|sum)\s*([><=]+)\s*(\d+)\s+in\s+(\w+)',
                ],
                'template': 'SELECT {group_by}, SUM({column}) as total FROM {table} GROUP BY {group_by} HAVING SUM({column}) {operator} {value};',
                'extract': ['column', 'group_by', 'operator', 'value', 'table']
            },

            # ========== ADVANCED WHERE CLAUSES ==========
            # BETWEEN
            {
                'patterns': [
                    r'(\w+)\s+(?:where|with)\s+(\w+)\s+between\s+(\d+)\s+and\s+(\d+)',
                    r'(\w+)\s+from\s+(\d+)\s+to\s+(\d+)\s+in\s+(\w+)',
                ],
                'template': 'SELECT * FROM {table} WHERE {column} BETWEEN {value1} AND {value2};',
                'extract': ['table', 'column', 'value1', 'value2']
            },

            # IN with explicit list
            {
                'patterns': [
                    r'(\w+)\s+where\s+(\w+)\s+(?:is|=)\s+(?:one\s+of\s+)?(["\'\w\s,]+)',
                    r'(\w+)\s+in\s+categories?\s+(["\'\w\s,]+)',
                ],
                'template': 'SELECT * FROM {table} WHERE {column} IN ({values});',
                'extract': ['table', 'column', 'values']
            },

            # Multiple AND conditions
            {
                'patterns': [
                    r'(\w+)\s+where\s+(\w+)\s*([><=!]+)\s*(\w+)\s+and\s+(\w+)\s*([><=!]+)\s*(\w+)',
                ],
                'template': 'SELECT * FROM {table} WHERE {col1} {op1} {val1} AND {col2} {op2} {val2};',
                'extract': ['table', 'col1', 'op1', 'val1', 'col2', 'op2', 'val2']
            },

            # Multiple OR conditions
            {
                'patterns': [
                    r'(\w+)\s+where\s+(\w+)\s*([><=!]+)\s*(\w+)\s+or\s+(\w+)\s*([><=!]+)\s*(\w+)',
                ],
                'template': 'SELECT * FROM {table} WHERE {col1} {op1} {val1} OR {col2} {op2} {val2};',
                'extract': ['table', 'col1', 'op1', 'val1', 'col2', 'op2', 'val2']
            },

            # NOT condition
            {
                'patterns': [
                    r'(\w+)\s+where\s+(\w+)\s+(?:is\s+)?not\s+(.+)',
                    r'(\w+)\s+excluding\s+(\w+)\s+=\s+(.+)',
                ],
                'template': 'SELECT * FROM {table} WHERE {column} != {value};',
                'extract': ['table', 'column', 'value']
            },

            # LIKE pattern
            {
                'patterns': [
                    r'(\w+)\s+(?:where|with)\s+(\w+)\s+(?:contains|containing|like)\s+["\'](.+)["\']',
                    r'(\w+)\s+matching\s+["\'](.+)["\']',
                ],
                'template': 'SELECT * FROM {table} WHERE {column} LIKE \'%{pattern}%\';',
                'extract': ['table', 'column', 'pattern']
            },

            # Starts with
            {
                'patterns': [
                    r'(\w+)\s+(?:where|with)\s+(\w+)\s+starts\s+with\s+["\'](.+)["\']',
                ],
                'template': 'SELECT * FROM {table} WHERE {column} LIKE \'{pattern}%\';',
                'extract': ['table', 'column', 'pattern']
            },

            # Ends with
            {
                'patterns': [
                    r'(\w+)\s+(?:where|with)\s+(\w+)\s+ends\s+with\s+["\'](.+)["\']',
                ],
                'template': 'SELECT * FROM {table} WHERE {column} LIKE \'%{pattern}\';',
                'extract': ['table', 'column', 'pattern']
            },

            # ========== DISTINCT PATTERNS ==========
            # COUNT DISTINCT
            {
                'patterns': [
                    r'(?:how\s+many|count)\s+(?:unique|distinct)\s+(\w+)\s+in\s+(\w+)',
                    r'number\s+of\s+(?:unique|distinct)\s+(\w+)\s+from\s+(\w+)',
                ],
                'template': 'SELECT COUNT(DISTINCT {column}) as unique_count FROM {table};',
                'extract': ['column', 'table']
            },

            # ========== NULL HANDLING ==========
            # IS NULL
            {
                'patterns': [
                    r'(\w+)\s+(?:where|with)\s+(?:null|empty|missing)\s+(\w+)',
                    r'(\w+)\s+without\s+(\w+)',
                ],
                'template': 'SELECT * FROM {table} WHERE {column} IS NULL;',
                'extract': ['table', 'column']
            },

            # IS NOT NULL
            {
                'patterns': [
                    r'(\w+)\s+(?:where|with)\s+(\w+)\s+(?:is\s+)?not\s+null',
                    r'(\w+)\s+(?:having|with)\s+(\w+)',
                ],
                'template': 'SELECT * FROM {table} WHERE {column} IS NOT NULL;',
                'extract': ['table', 'column']
            },

            # ========== CASE STATEMENT PATTERNS ==========
            {
                'patterns': [
                    r'categorize\s+(\w+)\s+by\s+(\w+)\s+in\s+(\w+)',
                    r'(?:classify|categorize)\s+(\w+)\s+based\s+on\s+(\w+)',
                ],
                'template': 'SELECT *, CASE WHEN {column} > 100 THEN \'High\' WHEN {column} > 50 THEN \'Medium\' ELSE \'Low\' END as category FROM {table};',
                'extract': ['table', 'column']
            },

            # ========== COMPLEX COMBINED PATTERNS ==========
            # GROUP BY with ORDER BY
            {
                'patterns': [
                    r'(?:count|number)\s+of\s+(\w+)\s+per\s+(\w+)\s+ordered\s+by\s+count',
                    r'(\w+)\s+per\s+(\w+)\s+sorted\s+by\s+(?:total|count)',
                ],
                'template': 'SELECT {group_by}, COUNT(*) as count FROM {table} GROUP BY {group_by} ORDER BY count DESC;',
                'extract': ['table', 'group_by']
            },

            # Aggregate with WHERE and GROUP BY
            {
                'patterns': [
                    r'(?:sum|total)\s+(\w+)\s+per\s+(\w+)\s+where\s+(\w+)\s*([><=!]+)\s*(\w+)\s+in\s+(\w+)',
                ],
                'template': 'SELECT {group_by}, SUM({column}) as total FROM {table} WHERE {where_col} {operator} {value} GROUP BY {group_by};',
                'extract': ['column', 'group_by', 'where_col', 'operator', 'value', 'table']
            },

            # JOIN with aggregation
            {
                'patterns': [
                    r'(?:total|sum|count)\s+(\w+)\s+per\s+(\w+)\s+with\s+their\s+(\w+)',
                ],
                'template': 'SELECT {table1}.{group_by}, COUNT({table2}.id) as count FROM {table1} JOIN {table2} ON {table1}.id = {table2}.{table1_singular}_id GROUP BY {table1}.{group_by};',
                'extract': ['column', 'group_by', 'table2']
            },

            # TOP N with GROUP BY
            {
                'patterns': [
                    r'top\s+(\d+)\s+(\w+)\s+by\s+(?:count|number)\s+of\s+(\w+)',
                ],
                'template': 'SELECT {group_by}, COUNT(*) as count FROM {table} GROUP BY {group_by} ORDER BY count DESC LIMIT {limit};',
                'extract': ['limit', 'group_by', 'table']
            },
        ]

    def _analyze_relationships(self, schema_info: Dict[str, Any]) -> Dict[str, List[Dict]]:
        """
        Intelligently analyze database relationships from schema

        Returns: Dict mapping table pairs to their relationship info
            {
                ('users', 'orders'): {
                    'foreign_key': 'user_id',
                    'primary_key': 'id',
                    'confidence': 'high'  # high/medium/low
                }
            }
        """
        relationships = {}

        if not schema_info:
            return relationships

        # Filter out special keys like '__db_type__'
        tables = [k for k in schema_info.keys() if not k.startswith('__')]

        # Analyze each pair of tables
        for table1 in tables:
            # Handle both list and dict formats
            if isinstance(schema_info[table1], list):
                table1_columns = [col['name'] if isinstance(col, dict) else col for col in schema_info[table1]]
            else:
                table1_columns = schema_info[table1].get('columns', [])

            for table2 in tables:
                if table1 == table2:
                    continue

                # Handle both list and dict formats
                if isinstance(schema_info[table2], list):
                    table2_columns = [col['name'] if isinstance(col, dict) else col for col in schema_info[table2]]
                else:
                    table2_columns = schema_info[table2].get('columns', [])

                # Look for foreign key patterns in table2 that reference table1
                singular_table1 = self._singularize(table1)

                for col in table2_columns:
                    col_lower = col.lower()

                    # Pattern 1: Exact match - "user_id" for table "users"
                    if col_lower == f"{singular_table1}_id":
                        relationships[(table1, table2)] = {
                            'foreign_key': col,
                            'primary_key': 'id',
                            'confidence': 'high'
                        }
                        print(f"[SCHEMA] Found relationship: {table1}.id -> {table2}.{col} (high confidence)")

                    # Pattern 2: Plural match - "user_id" exists, table is "user" (less common)
                    elif col_lower.endswith('_id'):
                        ref_table = col_lower[:-3]  # Remove "_id"
                        if ref_table == singular_table1 or ref_table == table1.lower():
                            relationships[(table1, table2)] = {
                                'foreign_key': col,
                                'primary_key': 'id',
                                'confidence': 'medium'
                            }
                            print(f"[SCHEMA] Found relationship: {table1}.id -> {table2}.{col} (medium confidence)")

        return relationships

    def _find_join_condition(self, table1: str, table2: str, schema_info: Dict[str, Any] = None) -> Optional[Tuple[str, str]]:
        """
        Intelligently find the JOIN condition between two tables

        Returns: (foreign_key_column, primary_key_column) or None
        """
        if not schema_info:
            # Fallback to pattern-based
            singular_table1 = self._singularize(table1)
            return (f"{singular_table1}_id", "id")

        # Check if we've cached relationships
        cache_key = f"{table1}_{table2}"
        if cache_key not in self.relationships_cache:
            self.relationships_cache = self._analyze_relationships(schema_info)

        # Look for direct relationship
        if (table1, table2) in self.relationships_cache:
            rel = self.relationships_cache[(table1, table2)]
            print(f"[SCHEMA] Using detected relationship: {table1}.{rel['primary_key']} = {table2}.{rel['foreign_key']}")
            return (rel['foreign_key'], rel['primary_key'])

        # Try reverse relationship
        # When relationship is (table2, table1), it means: table2.pk -> table1.fk
        # Example: (users, orders) means users.id -> orders.user_id
        # But our query structure is: FROM table1 JOIN table2
        # If table1=orders, table2=users, we need: orders.user_id = users.id
        if (table2, table1) in self.relationships_cache:
            rel = self.relationships_cache[(table2, table1)]
            # rel says: table2.primary_key -> table1.foreign_key
            # So: table1 has the FK, table2 has the PK
            print(f"[SCHEMA] Using detected relationship (reverse): {table1}.{rel['foreign_key']} = {table2}.{rel['primary_key']}")
            return (rel['foreign_key'], rel['primary_key'])

        # Fallback: Use naming convention
        singular_table1 = self._singularize(table1)
        print(f"[SCHEMA] No explicit relationship found, using convention: {table2}.{singular_table1}_id")
        return (f"{singular_table1}_id", "id")

    def _find_date_column(self, table: str, schema_info: Dict[str, Any] = None) -> Optional[str]:
        """
        Intelligently find a date/timestamp column in a table

        Returns: The actual date column name or None if not found
        """
        if not schema_info or table not in schema_info:
            # Fallback to common default
            return "created_at"

        # Get columns list (schema_info[table] might be a list or dict with 'columns' key)
        if isinstance(schema_info[table], list):
            columns = [col['name'] if isinstance(col, dict) else col for col in schema_info[table]]
        else:
            columns = schema_info[table].get('columns', [])

        # Priority order for date columns (most common to least common)
        date_column_candidates = [
            'created_at',
            'date',
            'timestamp',
            'created',
            'created_date',
            'creation_date',
            'updated_at',
            'modified_at',
            'modified',
            'datetime',
            'time'
        ]

        # Check for exact matches (case-insensitive)
        columns_lower = [col.lower() for col in columns]
        for candidate in date_column_candidates:
            if candidate in columns_lower:
                # Find the actual column name with original casing
                idx = columns_lower.index(candidate)
                actual_column = columns[idx]
                print(f"[INTELLIGENCE] Found date column in {table}: {actual_column}")
                return actual_column

        # Check for columns containing date-related keywords
        for col in columns:
            col_lower = col.lower()
            if any(keyword in col_lower for keyword in ['date', 'time', 'created', 'modified', 'updated']):
                print(f"[INTELLIGENCE] Found date-like column in {table}: {col}")
                return col

        # No date column found
        print(f"[INTELLIGENCE] WARNING: No date column found in {table}, queries with date filters may fail")
        return None

    def _get_db_type(self, schema_info: Dict[str, Any] = None) -> str:
        """Get database type from schema_info, default to sqlite"""
        if schema_info and '__db_type__' in schema_info:
            return schema_info['__db_type__']
        return 'sqlite'

    def _generate_date_minus_days(self, days: int, db_type: str) -> str:
        """Generate database-specific SQL for 'days ago' date calculation"""
        if db_type == 'postgresql':
            return f"NOW() - INTERVAL '{days} days'"
        elif db_type == 'mysql':
            return f"DATE_SUB(NOW(), INTERVAL {days} DAY)"
        elif db_type == 'sqlserver':
            return f"DATEADD(day, -{days}, GETDATE())"
        else:  # sqlite (default)
            return f"datetime('now', '-{days} days')"

    def _generate_current_date(self, db_type: str) -> str:
        """Generate database-specific SQL for current date"""
        if db_type == 'postgresql':
            return "CURRENT_DATE"
        elif db_type == 'mysql':
            return "CURDATE()"
        elif db_type == 'sqlserver':
            return "CAST(GETDATE() AS DATE)"
        else:  # sqlite (default)
            return "date('now')"

    def _generate_date_function(self, column: str, db_type: str) -> str:
        """Generate database-specific SQL for extracting date from datetime column"""
        if db_type in ['postgresql', 'mysql']:
            return f"DATE({column})"
        elif db_type == 'sqlserver':
            return f"CAST({column} AS DATE)"
        else:  # sqlite (default)
            return f"DATE({column})"

    def _make_db_agnostic(self, sql: str, schema_info: Dict[str, Any] = None) -> str:
        """
        Convert SQLite-specific date functions to database-agnostic equivalents

        This post-processes generated SQL to replace hardcoded SQLite syntax
        with the correct syntax for the target database.
        """
        db_type = self._get_db_type(schema_info)

        if db_type == 'sqlite':
            # No conversion needed
            return sql

        print(f"[DB-AGNOSTIC] Converting SQL for {db_type} database")

        # Replace datetime('now', '-N days') with database-specific equivalent
        import re
        sql = re.sub(
            r"datetime\('now',\s*'-(\d+)\s+days'\)",
            lambda m: self._generate_date_minus_days(int(m.group(1)), db_type),
            sql
        )

        # Replace date('now') or DATE('now') with database-specific equivalent
        current_date = self._generate_current_date(db_type)
        sql = re.sub(r"(?:date|DATE)\('now'\)", current_date, sql)

        # Replace datetime('now', 'start of week/month/year')
        if 'start of week' in sql:
            if db_type == 'postgresql':
                sql = sql.replace("datetime('now', 'start of week')", "date_trunc('week', CURRENT_DATE)")
            elif db_type == 'mysql':
                sql = sql.replace("datetime('now', 'start of week')", "DATE_SUB(CURDATE(), INTERVAL WEEKDAY(CURDATE()) DAY)")

        if 'start of month' in sql:
            if db_type == 'postgresql':
                sql = sql.replace("datetime('now', 'start of month')", "date_trunc('month', CURRENT_DATE)")
            elif db_type == 'mysql':
                sql = sql.replace("datetime('now', 'start of month')", "DATE_FORMAT(CURDATE(), '%Y-%m-01')")

        if 'start of year' in sql:
            if db_type == 'postgresql':
                sql = sql.replace("datetime('now', 'start of year')", "date_trunc('year', CURRENT_DATE)")
            elif db_type == 'mysql':
                sql = sql.replace("datetime('now', 'start of year')", "DATE_FORMAT(CURDATE(), '%Y-01-01')")

        print(f"[DB-AGNOSTIC] Converted SQL: {sql}")
        return sql

    def convert(self, natural_language_query: str, schema_info: Dict[str, Any] = None) -> Optional[str]:
        """
        Convert natural language to SQL using pattern matching

        Args:
            natural_language_query: User's question in plain English
            schema_info: Database schema (optional, for table name validation)

        Returns:
            Generated SQL query or None
        """
        query = natural_language_query.lower().strip()

        import sys
        print(f"\n[FREE AI] Converting: '{natural_language_query}'", flush=True)
        sys.stdout.flush()

        # Cache schema for this query
        self.schema_cache = schema_info

        # Try to match patterns
        for pattern_group in self.patterns:
            for pattern in pattern_group['patterns']:
                match = re.search(pattern, query, re.IGNORECASE)
                if match:
                    print(f"[FREE AI] Pattern matched: {pattern}", flush=True)
                    print(f"[FREE AI] Template: {pattern_group['template']}", flush=True)
                    # Extract values from match
                    values = {}
                    defaults = pattern_group.get('default', {})

                    for i, key in enumerate(pattern_group['extract'], 1):
                        if i <= len(match.groups()):
                            value = match.group(i)

                            # Skip if None (optional capture group)
                            if value is None:
                                if key in defaults:
                                    value = defaults[key]
                                else:
                                    continue

                            # Fix table names using fuzzy matching
                            if 'table' in key:
                                value = self._fix_table_name(value, schema_info)
                                # Also create singularized version for foreign keys
                                singular_key = key + '_singular'
                                values[singular_key] = self._singularize(value)

                            # Fix column names using fuzzy matching
                            elif any(col_key in key for col_key in ['column', 'col', 'group_by', 'join_col']):
                                value = self._fix_column_name(value, schema_info)

                            values[key] = value

                    # For JOIN patterns, intelligently detect actual foreign key from schema
                    if 'table1' in values and 'table2' in values and schema_info:
                        fk_info = self._find_join_condition(values['table1'], values['table2'], schema_info)
                        if fk_info:
                            values['fk_column'] = fk_info[0]  # foreign key column in table2
                            values['pk_column'] = fk_info[1]  # primary key column in table1
                            print(f"[INTELLIGENCE] Detected JOIN: {values['table1']}.{values['pk_column']} = {values['table2']}.{values['fk_column']}")
                        else:
                            # Fallback to convention-based
                            values['fk_column'] = f"{values['table1_singular']}_id"
                            values['pk_column'] = 'id'
                            print(f"[INTELLIGENCE] Using convention: {values['table1']}.{values['pk_column']} = {values['table2']}.{values['fk_column']}")

                    # For 3-table JOINs
                    if 'table1' in values and 'table2' in values and 'table3' in values and schema_info:
                        # Detect relationship between table2 and table3
                        fk_info_2_3 = self._find_join_condition(values['table2'], values['table3'], schema_info)
                        if fk_info_2_3:
                            values['fk_column2'] = fk_info_2_3[0]  # foreign key in table3
                            values['pk_column2'] = fk_info_2_3[1]  # primary key in table2
                        else:
                            values['fk_column2'] = f"{values['table2_singular']}_id"
                            values['pk_column2'] = 'id'

                    # Detect date column for date-filtered queries
                    if 'table' in values and schema_info:
                        date_col = self._find_date_column(values['table'], schema_info)
                        if date_col:
                            values['date_column'] = date_col
                        else:
                            values['date_column'] = 'created_at'  # Fallback
                    elif 'table1' in values and schema_info:
                        # For JOIN queries, use table1's date column
                        date_col = self._find_date_column(values['table1'], schema_info)
                        if date_col:
                            values['date_column'] = date_col
                        else:
                            values['date_column'] = 'created_at'  # Fallback

                    # Apply defaults for missing values
                    for key, default_value in defaults.items():
                        if key not in values:
                            values[key] = default_value

                    # Special processing for flexible column selection
                    if pattern_group.get('process_columns') and 'columns' in values:
                        columns_str = values['columns']
                        # Clean up the column string
                        # Replace "and" with commas
                        columns_str = re.sub(r'\s+and\s+', ', ', columns_str)
                        # Split by commas and clean
                        columns = [col.strip() for col in re.split(r',\s*', columns_str)]
                        # Fix each column name with fuzzy matching
                        if schema_info:
                            columns = [self._fix_column_name(col, schema_info) for col in columns]
                        # Join back
                        values['columns'] = ', '.join(columns)

                    # Generate SQL from template
                    try:
                        sql = pattern_group['template'].format(**values)
                        sql = self._clean_sql(sql)
                        # Make SQL database-agnostic
                        sql = self._make_db_agnostic(sql, schema_info)
                        print(f"[FREE AI] Generated SQL: {sql}")
                        return sql
                    except KeyError as e:
                        print(f"[FREE AI] Template error: {e}")
                        continue

        # If no pattern matched, try simple heuristics
        sql = self._fallback_conversion(query, schema_info)
        if sql:
            sql = self._make_db_agnostic(sql, schema_info)
            print(f"[FREE AI] Generated SQL (fallback): {sql}")
            return sql

        print("[FREE AI] Could not convert query. Try rephrasing.")
        self._print_help_examples()

        return None

    def _singularize(self, word: str) -> str:
        """Simple singularization of table names"""
        # Common plurals
        if word.endswith('ies'):
            return word[:-3] + 'y'
        elif word.endswith('es'):
            return word[:-2]
        elif word.endswith('s'):
            return word[:-1]
        return word

    def _pluralize(self, word: str) -> str:
        """Simple pluralization of table names"""
        if word.endswith('y'):
            return word[:-1] + 'ies'
        elif word.endswith(('s', 'x', 'z', 'ch', 'sh')):
            return word + 'es'
        else:
            return word + 's'

    def _fix_table_name(self, table_hint: str, schema_info: Dict[str, Any] = None) -> str:
        """
        Fix table name using fuzzy matching against actual schema
        Handles singular/plural, case insensitive, and close matches
        """
        if not schema_info:
            # No schema, try singularization
            return self._singularize(table_hint)

        # Get available table names
        available_tables = list(schema_info.keys())

        # Try exact match (case insensitive)
        for table in available_tables:
            if table.lower() == table_hint.lower():
                return table

        # Try with singularization
        singular = self._singularize(table_hint)
        for table in available_tables:
            if table.lower() == singular.lower():
                return table

        # Try with pluralization
        plural = self._pluralize(table_hint)
        for table in available_tables:
            if table.lower() == plural.lower():
                return table

        # Try partial match (contains)
        for table in available_tables:
            if table_hint.lower() in table.lower() or table.lower() in table_hint.lower():
                print(f"[FREE AI] Using partial match: '{table_hint}' -> '{table}'")
                return table

        # Try fuzzy matching (difflib)
        close_matches = get_close_matches(table_hint.lower(),
                                          [t.lower() for t in available_tables],
                                          n=1,
                                          cutoff=0.6)
        if close_matches:
            # Find original case table name
            for table in available_tables:
                if table.lower() == close_matches[0]:
                    print(f"[FREE AI] Using fuzzy match: '{table_hint}' -> '{table}'")
                    return table

        # Default: use original hint (might fail, but gives clear error)
        print(f"[FREE AI] Warning: Table '{table_hint}' not found in schema")
        return table_hint

    def _fix_column_name(self, column_hint: str, schema_info: Dict[str, Any] = None) -> str:
        """
        Fix column name using fuzzy matching against schema
        """
        if not schema_info:
            return column_hint

        # Collect all column names from all tables
        all_columns = []
        for table, columns in schema_info.items():
            if isinstance(columns, list):
                for col_info in columns:
                    if isinstance(col_info, dict) and 'name' in col_info:
                        all_columns.append(col_info['name'])
                    elif isinstance(col_info, str):
                        all_columns.append(col_info)

        # Try exact match (case insensitive)
        for col in all_columns:
            if col.lower() == column_hint.lower():
                return col

        # Try fuzzy matching
        close_matches = get_close_matches(column_hint.lower(),
                                          [c.lower() for c in all_columns],
                                          n=1,
                                          cutoff=0.6)
        if close_matches:
            for col in all_columns:
                if col.lower() == close_matches[0]:
                    print(f"[FREE AI] Using fuzzy match for column: '{column_hint}' -> '{col}'")
                    return col

        # Default: return original
        return column_hint

    def _clean_sql(self, sql: str) -> str:
        """Clean up generated SQL query"""
        # Remove extra spaces
        sql = re.sub(r'\s+', ' ', sql).strip()

        # Ensure ends with semicolon
        if not sql.endswith(';'):
            sql += ';'

        # Fix common issues
        sql = sql.replace(' None ', ' ')  # Remove None values
        sql = sql.replace('  ', ' ')  # Double spaces

        return sql

    def _fallback_conversion(self, query: str, schema_info: Dict[str, Any] = None) -> Optional[str]:
        """Enhanced fallback conversion for simple queries"""

        if not schema_info:
            return None

        # Extract table name from schema using fuzzy matching
        best_table = None
        best_score = 0

        for table_name in schema_info.keys():
            # Direct match
            if table_name.lower() in query:
                best_table = table_name
                break

            # Check singular/plural variants
            singular = self._singularize(table_name)
            plural = self._pluralize(table_name)

            if singular.lower() in query or plural.lower() in query:
                best_table = table_name
                break

        if best_table:
            # Simple SELECT * for table mention
            if any(word in query for word in ['show', 'get', 'list', 'display', 'all', 'fetch', 'retrieve']):
                return f"SELECT * FROM {best_table};"

            # Simple COUNT for table mention
            if any(word in query for word in ['how many', 'count', 'total', 'number of']):
                return f"SELECT COUNT(*) as total FROM {best_table};"

        return None

    def _print_help_examples(self):
        """Print helpful examples when query cannot be converted"""
        print("\n[FREE AI] Supported query patterns:")
        print("\n  Basic Queries:")
        print("    - Show me all [table]")
        print("    - How many [table]")
        print("    - Get top 5 [table]")
        print("\n  Filtering:")
        print("    - Find [table] with [column] greater than [value]")
        print("    - Show [table] where [column] = [value]")
        print("    - Get [table] where [column] between [val1] and [val2]")
        print("    - Find [table] where [column] like 'text'")
        print("\n  Aggregates:")
        print("    - Average [column] of [table]")
        print("    - Sum [column] in [table]")
        print("    - Min/Max [column] from [table]")
        print("    - Count distinct [column] in [table]")
        print("\n  Sorting & Grouping:")
        print("    - Show [table] ordered by [column] desc")
        print("    - Count [table] per [column]")
        print("\n  Joins:")
        print("    - Show [table1] with their [table2]")
        print("    - Join [table1] and [table2] on [column]")
        print("\n  Date Queries:")
        print("    - [table] from last 7 days")
        print("    - Today's [table]")
        print("")

    def validate_sql(self, sql_query: str) -> Dict[str, Any]:
        """
        Enhanced SQL validation for safety and correctness

        Args:
            sql_query: SQL query to validate

        Returns:
            Dictionary with validation results
        """
        sql_upper = sql_query.upper().strip()

        # Check for empty query
        if not sql_query or sql_query.strip() == '':
            return {
                'valid': False,
                'reason': "Empty query provided",
                'query': sql_query
            }

        # Check for blocked operations
        blocked_ops = ['DROP', 'DELETE', 'TRUNCATE', 'ALTER', 'CREATE', 'INSERT', 'UPDATE']
        for op in blocked_ops:
            # Use word boundary to avoid false positives
            if re.search(rf'\b{op}\b', sql_upper):
                return {
                    'valid': False,
                    'reason': f"Operation '{op}' is not allowed for security reasons. Only SELECT queries are permitted.",
                    'query': sql_query,
                    'suggestion': 'Try using SELECT to query data without modifying the database.'
                }

        # Check query length
        max_length = 2000
        if len(sql_query) > max_length:
            return {
                'valid': False,
                'reason': f"Query exceeds maximum length of {max_length} characters (current: {len(sql_query)})",
                'query': sql_query
            }

        # Check that it's a SELECT query (for safety)
        if not sql_upper.startswith('SELECT'):
            return {
                'valid': False,
                'reason': "Only SELECT queries are allowed in free mode",
                'query': sql_query,
                'suggestion': 'Try rephrasing your query to retrieve data using SELECT.'
            }

        # Check for suspicious patterns (SQL injection attempts)
        suspicious_patterns = [
            r';.*DROP',
            r';.*DELETE',
            r'UNION.*SELECT.*FROM',
            r'--.*SELECT',
        ]

        for pattern in suspicious_patterns:
            if re.search(pattern, sql_upper):
                return {
                    'valid': False,
                    'reason': "Query contains suspicious patterns and was blocked for security",
                    'query': sql_query
                }

        # All checks passed
        return {
            'valid': True,
            'reason': "Query passed all security validations",
            'query': sql_query
        }


def test_free_converter():
    """Comprehensive test suite for the enhanced free text-to-SQL converter"""
    converter = FreeTextToSQLConverter()

    # Sample schema for testing
    test_schema = {
        'users': [
            {'name': 'id', 'type': 'INTEGER'},
            {'name': 'name', 'type': 'TEXT'},
            {'name': 'email', 'type': 'TEXT'},
            {'name': 'created_at', 'type': 'TIMESTAMP'},
        ],
        'products': [
            {'name': 'id', 'type': 'INTEGER'},
            {'name': 'name', 'type': 'TEXT'},
            {'name': 'price', 'type': 'REAL'},
            {'name': 'category', 'type': 'TEXT'},
            {'name': 'stock', 'type': 'INTEGER'},
        ],
        'orders': [
            {'name': 'id', 'type': 'INTEGER'},
            {'name': 'user_id', 'type': 'INTEGER'},
            {'name': 'product_name', 'type': 'TEXT'},
            {'name': 'quantity', 'type': 'INTEGER'},
            {'name': 'price', 'type': 'REAL'},
            {'name': 'order_date', 'type': 'TIMESTAMP'},
        ]
    }

    test_queries = [
        # Basic SELECT
        ("Show me all users", "Basic SELECT all"),
        ("Get all products", "Basic SELECT all"),
        ("List orders", "Basic SELECT all"),

        # COUNT
        ("How many products do we have?", "COUNT query"),
        ("Total number of users", "COUNT query"),
        ("Count distinct category in products", "COUNT DISTINCT"),

        # WHERE comparisons
        ("Find products with price greater than 100", "WHERE > comparison"),
        ("Show users where name = 'John'", "WHERE equals"),
        ("Get products where price between 50 and 200", "WHERE BETWEEN"),
        ("Find products where name like 'phone'", "WHERE LIKE"),

        # Complex WHERE
        ("Find products where price > 100 and stock < 50", "WHERE with AND"),
        ("Get users where name = 'John' or name = 'Jane'", "WHERE with OR"),

        # Aggregates
        ("Average price of products", "AVG aggregate"),
        ("Sum price in orders", "SUM aggregate"),
        ("Minimum price in products", "MIN aggregate"),
        ("Maximum price from products", "MAX aggregate"),

        # ORDER BY
        ("Show products ordered by price desc", "ORDER BY DESC"),
        ("Get users sorted by name", "ORDER BY ASC"),

        # LIMIT
        ("Top 5 products", "LIMIT query"),
        ("Show 10 users", "LIMIT query"),
        ("Get top 3 products by price desc", "LIMIT with ORDER BY"),

        # GROUP BY
        ("Count products per category", "GROUP BY COUNT"),
        ("Sum price per category in products", "GROUP BY SUM"),

        # JOINs
        ("Show users with their orders", "INNER JOIN"),
        ("Get all users and their orders", "LEFT JOIN"),

        # Date queries
        ("Orders from last 7 days", "Date filter"),
        ("Today's orders", "Date filter - today"),

        # Special
        ("Most expensive product", "Special: most expensive"),
        ("Cheapest expensive product", "Special: least expensive"),

        # DISTINCT
        ("Show distinct category from products", "SELECT DISTINCT"),

        # Fuzzy matching test (intentional typo)
        ("Show all usr", "Fuzzy table match test"),
        ("Get productz", "Fuzzy table match test"),
    ]

    print("\n" + "="*80)
    print("   ENHANCED FREE TEXT-TO-SQL CONVERTER - COMPREHENSIVE TEST SUITE")
    print("="*80 + "\n")

    passed = 0
    failed = 0

    for i, (query, test_type) in enumerate(test_queries, 1):
        print(f"\n[Test {i}/{len(test_queries)}] {test_type}")
        print(f"Query: \"{query}\"")
        print("-" * 80)

        sql = converter.convert(query, test_schema)

        if sql:
            validation = converter.validate_sql(sql)
            if validation['valid']:
                print(f"[PASS] SUCCESS")
                print(f"  Generated SQL: {sql}")
                print(f"  Validation: {validation['reason']}")
                passed += 1
            else:
                print(f"[FAIL] Validation Error")
                print(f"  Generated SQL: {sql}")
                print(f"  Validation Issue: {validation['reason']}")
                failed += 1
        else:
            print(f"[FAIL] No SQL generated")
            failed += 1

    print("\n" + "="*80)
    print(f"   TEST RESULTS: {passed} Passed | {failed} Failed | {len(test_queries)} Total")
    print(f"   Success Rate: {(passed/len(test_queries)*100):.1f}%")
    print("="*80 + "\n")


if __name__ == "__main__":
    test_free_converter()
