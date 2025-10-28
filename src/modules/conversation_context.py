"""
Conversation Context Module
Maintains conversation history for multi-turn query interactions
"""

from typing import List, Dict, Any, Optional
from datetime import datetime


class ConversationContext:
    """Manages conversation context for multi-turn queries"""

    def __init__(self, max_history: int = 5):
        """
        Initialize conversation context

        Args:
            max_history: Maximum number of previous queries to remember
        """
        self.max_history = max_history
        self.conversation_history = []
        self.last_query_text = None
        self.last_sql_query = None
        self.last_table = None
        self.last_columns = []
        self.last_results = None

    def add_query(self, query_text: str, sql_query: str, results: List[Dict] = None):
        """
        Add a query to conversation history

        Args:
            query_text: Natural language query
            sql_query: Generated SQL query
            results: Query results (optional)
        """
        entry = {
            'timestamp': datetime.now(),
            'query_text': query_text,
            'sql_query': sql_query,
            'results': results,
            'table': self._extract_table_name(sql_query),
            'columns': self._extract_columns(sql_query)
        }

        self.conversation_history.append(entry)

        # Keep only recent history
        if len(self.conversation_history) > self.max_history:
            self.conversation_history.pop(0)

        # Update last query references
        self.last_query_text = query_text
        self.last_sql_query = sql_query
        self.last_table = entry['table']
        self.last_columns = entry['columns']
        self.last_results = results

    def get_context_prompt(self, current_query: str) -> str:
        """
        Generate context-aware prompt for SQL generation

        Args:
            current_query: Current user query

        Returns:
            Enhanced prompt with conversation context
        """
        if not self.conversation_history:
            return current_query

        # Check if query refers to previous context
        if self._is_followup_query(current_query):
            context_info = self._build_context_info()
            enhanced_prompt = f"""{context_info}

Current user query (referring to above context): "{current_query}"

Generate SQL considering the conversation history. If the user says "and", "also", "same but", or similar phrases, build upon the previous query."""

            return enhanced_prompt

        return current_query

    def _is_followup_query(self, query: str) -> bool:
        """
        Determine if query is a follow-up to previous queries

        Args:
            query: Current query text

        Returns:
            Boolean indicating if it's a follow-up
        """
        query_lower = query.lower()

        followup_phrases = [
            'and', 'also', 'what about', 'how about', 'same for', 'same but',
            'compare', 'versus', 'vs', 'break it down', 'breakdown',
            'last month', 'last week', 'this month', 'this week',
            'more', 'details', 'expand', 'drill down', 'for each'
        ]

        return any(phrase in query_lower for phrase in followup_phrases)

    def _build_context_info(self) -> str:
        """
        Build context information string from history

        Returns:
            Formatted context string
        """
        if not self.conversation_history:
            return ""

        context_parts = ["Previous conversation context:"]

        # Add last 3 queries for context
        for i, entry in enumerate(self.conversation_history[-3:], 1):
            context_parts.append(f"""
Query {i}:
- User asked: "{entry['query_text']}"
- SQL generated: {entry['sql_query']}
- Table used: {entry['table']}
""")

        return "\n".join(context_parts)

    def _extract_table_name(self, sql_query: str) -> Optional[str]:
        """
        Extract primary table name from SQL query

        Args:
            sql_query: SQL query

        Returns:
            Table name or None
        """
        sql_upper = sql_query.upper()

        # Try to find FROM clause
        if 'FROM' in sql_upper:
            parts = sql_query.split('FROM', 1)[1].strip().split()
            if parts:
                # Remove any commas or other punctuation
                table_name = parts[0].strip(',;()').strip('`"\'')
                return table_name

        return None

    def _extract_columns(self, sql_query: str) -> List[str]:
        """
        Extract column names from SQL query

        Args:
            sql_query: SQL query

        Returns:
            List of column names
        """
        columns = []

        # Simple extraction: get columns between SELECT and FROM
        if 'SELECT' in sql_query.upper() and 'FROM' in sql_query.upper():
            select_part = sql_query.split('FROM')[0]
            select_part = select_part.split('SELECT', 1)[1].strip()

            # Handle SELECT *
            if select_part.strip() == '*':
                return ['*']

            # Split by comma and clean
            col_parts = select_part.split(',')
            for col in col_parts:
                col = col.strip()
                # Remove any aliases (AS ...)
                if ' AS ' in col.upper():
                    col = col.split(' AS ')[0].strip()
                # Remove functions
                if '(' in col:
                    continue
                columns.append(col)

        return columns

    def get_conversation_summary(self) -> str:
        """
        Get a summary of the conversation

        Returns:
            Human-readable conversation summary
        """
        if not self.conversation_history:
            return "No conversation history yet."

        summary = [f"Conversation History ({len(self.conversation_history)} queries):"]

        for i, entry in enumerate(self.conversation_history, 1):
            summary.append(f"{i}. {entry['query_text']}")

        return "\n".join(summary)

    def suggest_followup_queries(self) -> List[str]:
        """
        Suggest potential follow-up queries based on history

        Returns:
            List of suggested queries
        """
        if not self.last_table or not self.conversation_history:
            return []

        suggestions = []

        # Suggest time-based comparisons
        if self.last_query_text and ('last' in self.last_query_text.lower() or
                                      'this' in self.last_query_text.lower()):
            suggestions.append("And what about the previous period?")
            suggestions.append("Compare that to this month")

        # Suggest breakdowns
        if self.last_sql_query and 'GROUP BY' not in self.last_sql_query.upper():
            suggestions.append(f"Break it down by category")
            suggestions.append(f"Show me details for each {self.last_table}")

        # Suggest filters
        if self.last_results and len(self.last_results) > 10:
            suggestions.append("Show me only the top 10")
            suggestions.append("Filter by specific criteria")

        return suggestions[:3]  # Return max 3 suggestions

    def clear_context(self):
        """Clear conversation history"""
        self.conversation_history = []
        self.last_query_text = None
        self.last_sql_query = None
        self.last_table = None
        self.last_columns = []
        self.last_results = None
        print("Conversation context cleared.")


def test_conversation_context():
    """Test the conversation context module"""
    print("\n=== Conversation Context Test ===\n")

    context = ConversationContext()

    # Simulate conversation
    queries = [
        ("Show me all sales from last month", "SELECT * FROM sales WHERE date >= '2024-12-01'"),
        ("And what about this month?", "SELECT * FROM sales WHERE date >= '2025-01-01'"),
        ("Break it down by region", "SELECT region, SUM(amount) FROM sales WHERE date >= '2025-01-01' GROUP BY region")
    ]

    for query_text, sql_query in queries:
        print(f"User: {query_text}")

        # Check if it's a follow-up
        if context._is_followup_query(query_text):
            print("  (Detected as follow-up query)")
            enhanced = context.get_context_prompt(query_text)
            print(f"  Enhanced prompt includes context")

        # Add to history
        context.add_query(query_text, sql_query)
        print(f"  SQL: {sql_query}\n")

    # Print summary
    print(context.get_conversation_summary())

    # Print suggestions
    print("\nSuggested follow-ups:")
    for suggestion in context.suggest_followup_queries():
        print(f"  - {suggestion}")


if __name__ == "__main__":
    test_conversation_context()
