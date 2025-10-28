"""
Voice-Driven AI System - FREE VERSION (No API Costs!)
Main application with FREE AI-powered natural language to SQL conversion
"""

import sys
from pathlib import Path

# Add modules to path
sys.path.insert(0, str(Path(__file__).parent))

from modules import (
    get_config,
    DatabaseHandler,
    SPEECH_AVAILABLE
)
from modules.free_text_to_sql import FreeTextToSQLConverter


class VoiceAISystemFree:
    """Main application class using FREE AI"""

    def __init__(self):
        """Initialize the system with FREE AI"""
        print("\n" + "=" * 60)
        print(" " * 15 + "Voice-Driven AI System")
        print(" " * 10 + "FREE VERSION - No API Costs!")
        print(" " * 5 + "Natural Language Database Interaction")
        print("=" * 60 + "\n")

        # Load configuration
        self.config = get_config()
        print("[OK] Configuration loaded")

        # Initialize FREE text-to-SQL converter
        self.text_to_sql = FreeTextToSQLConverter()
        print("[OK] FREE AI initialized (No API costs!)")

        # Speech recognition status
        if SPEECH_AVAILABLE:
            from modules.speech_recognition import SpeechRecognizer
            self.speech_recognizer = SpeechRecognizer()
            print("[OK] Speech recognition available")
        else:
            self.speech_recognizer = None
            print("[WARNING] Speech recognition not available (text mode only)")

        # Initialize database handler
        self.db_handler = DatabaseHandler()
        if not self.db_handler.connect():
            print("[ERROR] Failed to connect to database!")
            sys.exit(1)
        print("[OK] Database connected")

        # Get database schema for AI context
        self.schema = self.db_handler.get_schema_info()
        print(f"[OK] Loaded schema for {len(self.schema)} tables\n")

    def display_menu(self):
        """Display command menu"""
        print("\nCommands:")
        if self.speech_recognizer:
            print("  'voice' - Use voice input")
        print("  'text'  - Use text input")
        print("  'help'  - Show example queries")
        print("  'quit'  - Exit the system")
        print()

    def show_help(self):
        """Show example queries"""
        print("\n" + "=" * 60)
        print(" " * 20 + "Example Queries")
        print("=" * 60)
        print("\nBasic Queries:")
        print("  - Show me all users")
        print("  - List all products")
        print("  - How many orders do we have?")
        print("\nFiltered Queries:")
        print("  - Find products with price greater than 100")
        print("  - Show products with price less than 50")
        print("\nSorted Queries:")
        print("  - Show products ordered by price")
        print("  - Get top 5 users")
        print("\nAggregation Queries:")
        print("  - What is the most expensive product?")
        print("  - What is the cheapest product?")
        print("  - Average price of products")
        print("  - Total of all product prices")
        print("\nAdvanced Queries:")
        print("  - Count products for each category")
        print("  - Number of orders by user")
        print("\n" + "=" * 60 + "\n")

    def process_voice_input(self):
        """Process voice input from user"""
        if not self.speech_recognizer:
            print("[ERROR] Speech recognition not available!")
            print("[INFO] Please install Whisper: pip install openai-whisper")
            return None

        print("\n[INFO] Listening... Speak your query")
        print("[INFO] Recording for 5 seconds...")
        print("[INFO] Press Enter when ready to speak, then speak your query!")
        input("[Press Enter to start recording]")

        text = self.speech_recognizer.listen_and_transcribe()

        if not text:
            print("[ERROR] Could not understand audio")
            return None

        print(f"[INFO] You said: '{text}'")
        return text

    def process_text_input(self):
        """Process text input from user"""
        print()
        query = input("Enter your query: ").strip()
        return query if query else None

    def execute_query_workflow(self, natural_language_query: str):
        """
        Complete workflow for query execution:
        1. Convert natural language to SQL using FREE AI
        2. Validate the SQL
        3. Get user confirmation
        4. Execute and display results
        """
        print(f"\n[FREE AI] Converting query: '{natural_language_query}'")

        # Convert to SQL using FREE AI
        sql_query = self.text_to_sql.convert(natural_language_query, self.schema)

        if not sql_query:
            print("[ERROR] Could not convert query to SQL")
            print("[HINT] Try rephrasing your question or check 'help' for examples")
            return

        print(f"[OK] Generated SQL: {sql_query}")

        # Validate SQL
        validation = self.text_to_sql.validate_sql(sql_query)

        if not validation['valid']:
            print(f"[ERROR] SQL validation failed: {validation['reason']}")
            return

        print("[OK] SQL validated successfully")

        # Ask for confirmation
        print()
        confirm = input("Execute this query? (yes/no): ").strip().lower()

        if confirm not in ['yes', 'y']:
            print("[INFO] Query cancelled")
            return

        # Execute query
        print("\n[INFO] Executing query...")
        results = self.db_handler.execute_query(sql_query)

        if results is None:
            print("[ERROR] Query execution failed!")
            return

        # Display results
        self.display_results(results, sql_query)

    def display_results(self, results: list, sql_query: str):
        """Display query results in a formatted table"""
        print("\n[OK] Query executed successfully!")

        if not results:
            print("\n[INFO] No results found")
            return

        print("\n" + "=" * 60)
        print(" " * 20 + "QUERY RESULTS")
        print("=" * 60)

        # Get column names from first result
        if results and isinstance(results[0], dict):
            columns = list(results[0].keys())

            # Print header
            header = " | ".join(f"{col:15}" for col in columns)
            print(header)
            print("-" * len(header))

            # Print rows
            for row in results:
                values = []
                for col in columns:
                    value = str(row[col])
                    # Truncate long values
                    if len(value) > 15:
                        value = value[:12] + "..."
                    values.append(f"{value:15}")
                print(" | ".join(values))

            print("\nTotal rows: " + str(len(results)))
        else:
            # Fallback for non-dict results
            for i, row in enumerate(results, 1):
                print(f"{i}. {row}")
            print(f"\nTotal rows: {len(results)}")

        print("=" * 60 + "\n")

    def run(self):
        """Main application loop"""
        self.display_menu()

        while True:
            try:
                print()
                command = input("Enter command (voice/text/help/quit): ").strip().lower()

                if command == 'quit':
                    print("\n[INFO] Shutting down...")
                    break

                elif command == 'help':
                    self.show_help()

                elif command == 'voice':
                    query = self.process_voice_input()
                    if query:
                        self.execute_query_workflow(query)

                elif command == 'text':
                    query = self.process_text_input()
                    if query:
                        self.execute_query_workflow(query)

                else:
                    print("[ERROR] Invalid command. Use 'voice', 'text', 'help', or 'quit'")

            except KeyboardInterrupt:
                print("\n\n[INFO] Interrupted by user")
                break

            except Exception as e:
                print(f"[ERROR] Unexpected error: {e}")
                import traceback
                traceback.print_exc()

        # Cleanup
        self.db_handler.disconnect()
        print("[OK] Database connection closed")
        print("\n" + "=" * 60)
        print(" " * 20 + "Goodbye!")
        print("=" * 60 + "\n")


def main():
    """Entry point"""
    try:
        app = VoiceAISystemFree()
        app.run()
    except Exception as e:
        print(f"\n[ERROR] Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
