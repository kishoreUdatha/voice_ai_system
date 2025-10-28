"""
Text-to-SQL Converter Module
Converts natural language queries to SQL using OpenAI Codex or T5
"""

import openai
from typing import Optional, Dict, Any
from .config_loader import get_config


class TextToSQLConverter:
    """Converts natural language to SQL queries"""

    def __init__(self):
        """Initialize the text-to-SQL converter"""
        self.config = get_config()
        self.use_codex = self.config.get('text_to_sql.use_codex', True)

        if self.use_codex:
            api_key = self.config.get_openai_key()
            if api_key:
                openai.api_key = api_key
                print("OpenAI API initialized for Codex")
            else:
                print("Warning: OpenAI API key not set!")
        else:
            print("Using T5 model for text-to-SQL conversion")
            # Could load T5 model here if not using Codex

    def get_database_schema_context(self, schema_info: Dict[str, Any] = None) -> str:
        """
        Generate context about database schema for better SQL generation

        Args:
            schema_info: Dictionary containing table names, columns, etc.

        Returns:
            Formatted schema context string
        """
        if schema_info is None:
            # Default example schema
            return """
Database Schema:
- Table: users (id, name, email, created_at)
- Table: orders (id, user_id, product_name, quantity, price, order_date)
- Table: products (id, name, category, price, stock)
"""

        context = "Database Schema:\n"
        for table_name, columns in schema_info.items():
            # Handle both old format (list of strings) and new format (list of dicts)
            if columns and isinstance(columns[0], dict):
                column_str = ", ".join([col['name'] for col in columns])
            else:
                column_str = ", ".join(columns)
            context += f"- Table: {table_name} ({column_str})\n"

        return context

    def convert_using_codex(self, natural_language_query: str, schema_info: Dict[str, Any] = None) -> Optional[str]:
        """
        Convert natural language to SQL using OpenAI Codex

        Args:
            natural_language_query: Natural language query from user
            schema_info: Database schema information

        Returns:
            Generated SQL query or None if error
        """
        try:
            schema_context = self.get_database_schema_context(schema_info)

            prompt = f"""{schema_context}

Task: Convert the following natural language query into a valid SQL statement.

Natural Language Query: "{natural_language_query}"

SQL Query:"""

            response = openai.chat.completions.create(
                model=self.config.get('openai.model', 'gpt-3.5-turbo'),
                messages=[
                    {"role": "system", "content": "You are an expert SQL developer. Convert natural language queries to SQL. Only return the SQL query without any explanation or markdown formatting."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=self.config.get('openai.max_tokens', 500),
                temperature=self.config.get('openai.temperature', 0.3)
            )

            sql_query = response.choices[0].message.content.strip()

            # Clean up the response (remove markdown code blocks if present)
            sql_query = sql_query.replace("```sql", "").replace("```", "").strip()

            return sql_query

        except Exception as e:
            print(f"Error converting to SQL using Codex: {e}")
            return None

    def convert_using_t5(self, natural_language_query: str, schema_info: Dict[str, Any] = None) -> Optional[str]:
        """
        Convert natural language to SQL using T5 model

        Args:
            natural_language_query: Natural language query from user
            schema_info: Database schema information

        Returns:
            Generated SQL query or None if error
        """
        # Placeholder for T5 implementation
        # This would require loading and using a fine-tuned T5 model
        print("T5 implementation not yet available. Using Codex instead.")
        return self.convert_using_codex(natural_language_query, schema_info)

    def convert(self, natural_language_query: str, schema_info: Dict[str, Any] = None) -> Optional[str]:
        """
        Convert natural language to SQL using configured method

        Args:
            natural_language_query: Natural language query from user
            schema_info: Database schema information

        Returns:
            Generated SQL query or None if error
        """
        print(f"\nConverting query: '{natural_language_query}'")

        if self.use_codex:
            sql_query = self.convert_using_codex(natural_language_query, schema_info)
        else:
            sql_query = self.convert_using_t5(natural_language_query, schema_info)

        if sql_query:
            print(f"Generated SQL: {sql_query}")

        return sql_query

    def validate_sql(self, sql_query: str) -> Dict[str, Any]:
        """
        Validate SQL query for safety

        Args:
            sql_query: SQL query to validate

        Returns:
            Dictionary with validation results
        """
        sql_upper = sql_query.upper()

        # Check for blocked operations
        blocked_ops = self.config.get('security.blocked_operations', ['DROP', 'DELETE', 'TRUNCATE'])
        for op in blocked_ops:
            if op in sql_upper:
                return {
                    'valid': False,
                    'reason': f"Operation '{op}' is not allowed for security reasons",
                    'query': sql_query
                }

        # Check query length
        max_length = self.config.get('security.max_query_length', 1000)
        if len(sql_query) > max_length:
            return {
                'valid': False,
                'reason': f"Query exceeds maximum length of {max_length} characters",
                'query': sql_query
            }

        return {
            'valid': True,
            'reason': "Query passed validation",
            'query': sql_query
        }


def test_text_to_sql():
    """Test the text-to-SQL converter"""
    converter = TextToSQLConverter()

    test_queries = [
        "Show me all users",
        "Get the total number of orders",
        "Find products with price greater than 100",
        "List top 5 customers by order count"
    ]

    print("\n=== Text-to-SQL Conversion Test ===\n")

    for query in test_queries:
        print(f"Natural Language: {query}")
        sql = converter.convert(query)
        if sql:
            validation = converter.validate_sql(sql)
            print(f"Valid: {validation['valid']}")
            if not validation['valid']:
                print(f"Reason: {validation['reason']}")
        print("-" * 60)


if __name__ == "__main__":
    test_text_to_sql()
