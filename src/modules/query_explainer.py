"""
Query Explainer Module
Explains SQL queries in plain English for educational purposes
"""

import openai
from typing import Dict, Any, Optional
from .config_loader import get_config


class QueryExplainer:
    """Explains SQL queries in simple, educational terms"""

    def __init__(self):
        """Initialize the query explainer"""
        self.config = get_config()
        api_key = self.config.get_openai_key()

        if api_key:
            openai.api_key = api_key
            self.enabled = True
            print("✓ Query explainer initialized")
        else:
            self.enabled = False
            print("⚠ Query explainer unavailable (no OpenAI API key)")

    def explain_query(self, sql_query: str, query_text: str = None) -> Dict[str, Any]:
        """
        Explain SQL query in plain English

        Args:
            sql_query: SQL query to explain
            query_text: Original natural language query (optional)

        Returns:
            Dictionary with explanation details
        """
        if not self.enabled:
            return {
                'success': False,
                'error': 'Query explainer not available'
            }

        try:
            # Build prompt for explanation
            prompt = f"""Explain this SQL query in simple terms for a beginner learning SQL:

SQL Query:
{sql_query}"""

            if query_text:
                prompt += f"\n\nOriginal question: {query_text}"

            prompt += """

Provide:
1. **What it does**: A one-sentence summary
2. **How it works**: Break down each part (SELECT, FROM, WHERE, etc.)
3. **Key concepts**: SQL concepts used (joins, aggregations, etc.)
4. **Learning tips**: One tip for understanding this type of query better

Keep explanations simple and educational."""

            response = openai.chat.completions.create(
                model=self.config.get('openai.model', 'gpt-3.5-turbo'),
                messages=[
                    {"role": "system", "content": "You are a SQL teacher who explains queries clearly and simply."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.7
            )

            explanation = response.choices[0].message.content.strip()

            return {
                'success': True,
                'sql_query': sql_query,
                'explanation': explanation,
                'complexity': self._assess_complexity(sql_query)
            }

        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def _assess_complexity(self, sql_query: str) -> str:
        """
        Assess query complexity level

        Args:
            sql_query: SQL query

        Returns:
            Complexity level (Beginner, Intermediate, Advanced)
        """
        sql_upper = sql_query.upper()

        advanced_features = ['JOIN', 'UNION', 'SUBQUERY', 'CASE WHEN', 'WINDOW']
        intermediate_features = ['GROUP BY', 'HAVING', 'ORDER BY', 'DISTINCT']

        advanced_count = sum(1 for feat in advanced_features if feat in sql_upper)
        intermediate_count = sum(1 for feat in intermediate_features if feat in sql_upper)

        if advanced_count >= 2:
            return "Advanced"
        elif advanced_count >= 1 or intermediate_count >= 2:
            return "Intermediate"
        else:
            return "Beginner"

    def suggest_alternatives(self, sql_query: str) -> Dict[str, Any]:
        """
        Suggest alternative ways to write the query

        Args:
            sql_query: Original SQL query

        Returns:
            Dictionary with alternative queries
        """
        if not self.enabled:
            return {
                'success': False,
                'error': 'Query explainer not available'
            }

        try:
            prompt = f"""For this SQL query:

{sql_query}

Suggest 2-3 alternative ways to write this query (if applicable):
1. A more efficient version
2. A more readable version
3. An alternative approach using different SQL features

For each alternative, briefly explain why it might be better or when to use it.
If no good alternatives exist, explain why this is already optimal."""

            response = openai.chat.completions.create(
                model=self.config.get('openai.model', 'gpt-3.5-turbo'),
                messages=[
                    {"role": "system", "content": "You are a SQL optimization expert."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=600,
                temperature=0.7
            )

            alternatives = response.choices[0].message.content.strip()

            return {
                'success': True,
                'alternatives': alternatives
            }

        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def explain_error(self, sql_query: str, error_message: str) -> str:
        """
        Explain SQL error in simple terms

        Args:
            sql_query: SQL query that failed
            error_message: Error message from database

        Returns:
            Plain English explanation of the error
        """
        if not self.enabled:
            return "Error explanation unavailable."

        try:
            prompt = f"""A beginner wrote this SQL query:

{sql_query}

They got this error:
{error_message}

Explain:
1. What the error means in simple terms
2. Why it happened
3. How to fix it

Keep it simple and encouraging."""

            response = openai.chat.completions.create(
                model=self.config.get('openai.model', 'gpt-3.5-turbo'),
                messages=[
                    {"role": "system", "content": "You are a helpful SQL teacher."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=400,
                temperature=0.7
            )

            return response.choices[0].message.content.strip()

        except Exception as e:
            return f"Could not explain error: {e}"

    def interactive_learning(self, sql_query: str) -> Dict[str, Any]:
        """
        Generate interactive learning questions about the query

        Args:
            sql_query: SQL query

        Returns:
            Dictionary with quiz questions
        """
        if not self.enabled:
            return {
                'success': False,
                'error': 'Query explainer not available'
            }

        try:
            prompt = f"""For this SQL query:

{sql_query}

Create 3 multiple-choice questions to test understanding:
1. A beginner-level question about what it does
2. An intermediate question about a specific clause
3. An advanced question about optimization or alternatives

Format each as:
Q: [Question]
A) [Option]
B) [Option]
C) [Option]
Correct: [A/B/C]
Explanation: [Why this is correct]"""

            response = openai.chat.completions.create(
                model=self.config.get('openai.model', 'gpt-3.5-turbo'),
                messages=[
                    {"role": "system", "content": "You are a SQL teacher creating quiz questions."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=700,
                temperature=0.7
            )

            quiz = response.choices[0].message.content.strip()

            return {
                'success': True,
                'quiz': quiz
            }

        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }


def test_query_explainer():
    """Test the query explainer module"""
    print("\n=== Query Explainer Test ===\n")

    explainer = QueryExplainer()

    if not explainer.enabled:
        print("Query explainer not available (no API key)")
        return

    # Test explanation
    test_query = "SELECT name, COUNT(*) as order_count FROM users JOIN orders ON users.id = orders.user_id GROUP BY name ORDER BY order_count DESC LIMIT 5"

    print("Explaining query...")
    result = explainer.explain_query(test_query, "Show me the top 5 customers by order count")

    if result['success']:
        print(f"\nComplexity: {result['complexity']}")
        print(f"\nExplanation:\n{result['explanation']}")
    else:
        print(f"Error: {result['error']}")


if __name__ == "__main__":
    test_query_explainer()
