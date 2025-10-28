"""
Voice-Driven AI System - Main Application
Natural Language Database Interaction and Real-Time Data Visualization
"""

import sys
import os
from pathlib import Path

# Add modules to path
sys.path.insert(0, str(Path(__file__).parent))

from modules import (
    get_config,
    SpeechRecognizer,
    TextToSQLConverter,
    DatabaseHandler,
    PowerBIIntegration,
    VoiceFeedback,
    ConversationContext,
    SPEECH_AVAILABLE,
    VOICE_FEEDBACK_AVAILABLE
)


class VoiceAISystem:
    """Main application class for Voice-Driven AI System"""

    def __init__(self):
        """Initialize the Voice AI System"""
        print("=" * 60)
        print("Voice-Driven AI System")
        print("Natural Language Database Interaction")
        print("=" * 60)

        # Load configuration
        self.config = get_config()
        print(f"\n✓ Configuration loaded")

        # Initialize components
        if SPEECH_AVAILABLE:
            self.speech_recognizer = SpeechRecognizer()
            print("✓ Speech recognition available")
        else:
            self.speech_recognizer = None
            print("⚠ Speech recognition not available (text mode only)")

        if VOICE_FEEDBACK_AVAILABLE:
            self.voice_feedback = VoiceFeedback()
        else:
            self.voice_feedback = None
            print("⚠ Voice feedback not available")

        # Initialize conversation context
        self.conversation_context = ConversationContext()
        print("✓ Conversation context enabled")

        self.text_to_sql_converter = TextToSQLConverter()
        self.database_handler = DatabaseHandler()
        self.powerbi_integration = PowerBIIntegration()

        # Connect to database
        if self.database_handler.connect():
            print("✓ Database connected")

            # Create sample tables if needed
            self.setup_database()
        else:
            print("✗ Database connection failed")

        print("\nSystem ready!\n")

    def setup_database(self):
        """Setup sample database tables and data"""
        print("\nSetting up sample database...")
        self.database_handler.create_sample_tables()
        self.database_handler.insert_sample_data()

    def process_voice_query(self, use_voice: bool = True, text_query: str = None) -> dict:
        """
        Process a voice or text query through the entire pipeline

        Args:
            use_voice: Whether to use voice input (True) or text input (False)
            text_query: Text query if use_voice is False

        Returns:
            Dictionary with results and status
        """
        result = {
            'success': False,
            'query_text': None,
            'sql_query': None,
            'query_results': None,
            'visualization': None,
            'error': None
        }

        try:
            # Step 1: Get natural language query
            if use_voice:
                if not self.speech_recognizer:
                    result['error'] = "Speech recognition not available. Please use text mode."
                    return result

                print("\n[1/5] Listening for voice input...")
                if self.voice_feedback:
                    self.voice_feedback.speak_listening()

                natural_language_query = self.speech_recognizer.listen_and_transcribe()

                if not natural_language_query:
                    result['error'] = "Speech recognition failed"
                    if self.voice_feedback:
                        self.voice_feedback.speak_error("I couldn't understand that. Please try again.")
                    return result
            else:
                natural_language_query = text_query

            result['query_text'] = natural_language_query
            print(f"✓ Query: \"{natural_language_query}\"")

            # Step 2: Convert to SQL
            print("\n[2/5] Converting to SQL...")
            if self.voice_feedback:
                self.voice_feedback.speak_processing()

            # Get context-aware query
            context_aware_query = self.conversation_context.get_context_prompt(natural_language_query)

            schema_info = self.database_handler.get_schema_info()
            sql_query = self.text_to_sql_converter.convert(context_aware_query, schema_info)

            if not sql_query:
                result['error'] = "SQL conversion failed"
                if self.voice_feedback:
                    self.voice_feedback.speak_error("I couldn't generate a valid query.")
                return result

            result['sql_query'] = sql_query
            print(f"✓ Generated SQL: {sql_query}")

            # Step 3: Validate SQL
            print("\n[3/5] Validating SQL...")
            validation = self.text_to_sql_converter.validate_sql(sql_query)

            if not validation['valid']:
                result['error'] = f"SQL validation failed: {validation['reason']}"
                print(f"✗ {result['error']}")
                return result

            print(f"✓ SQL validated successfully")

            # Step 4: Confirm execution (if required)
            if self.config.get('text_to_sql.confirmation_required', True):
                print(f"\n[4/5] Confirm execution:")
                print(f"SQL Query: {sql_query}")
                confirmation = input("Execute this query? (yes/no): ").strip().lower()

                if confirmation not in ['yes', 'y']:
                    result['error'] = "Query execution cancelled by user"
                    print("✗ Query cancelled")
                    return result
            else:
                print("[4/5] Confirmation not required (auto-execute)")

            # Step 5: Execute query
            print("\n[5/5] Executing query...")
            query_results = self.database_handler.execute_query(sql_query)

            if query_results is None:
                result['error'] = "Query execution failed"
                if self.voice_feedback:
                    self.voice_feedback.speak_error("Query execution failed.")
                return result

            result['query_results'] = query_results
            print(f"✓ Query executed successfully!")

            # Provide voice feedback on results
            if self.voice_feedback:
                self.voice_feedback.speak_results_summary(query_results)

            # Add to conversation context
            self.conversation_context.add_query(natural_language_query, sql_query, query_results)

            # Step 6: Visualize results
            if query_results and len(query_results) > 0:
                print("\n[6/6] Creating visualization...")

                # Try Power BI first
                viz_result = self.powerbi_integration.visualize_query_results(query_results)

                if viz_result['success']:
                    result['visualization'] = viz_result
                    print(f"✓ Power BI visualization created")
                    if viz_result['dashboard_url']:
                        print(f"Dashboard URL: {viz_result['dashboard_url']}")
                else:
                    # Fallback to HTML table
                    html_table = self.powerbi_integration.create_simple_html_table(query_results)
                    result['visualization'] = {'html': html_table, 'type': 'html_table'}
                    print("✓ HTML table visualization created (Power BI unavailable)")

            result['success'] = True

        except Exception as e:
            result['error'] = str(e)
            print(f"✗ Error: {e}")

        return result

    def display_results(self, results: dict):
        """Display query results in a formatted way"""
        print("\n" + "=" * 60)
        print("QUERY RESULTS")
        print("=" * 60)

        if not results['query_results']:
            print("No results to display")
            return

        data = results['query_results']

        if len(data) == 0:
            print("Query returned no rows")
            return

        # Get column names from first row
        columns = list(data[0].keys())

        # Print header
        header = " | ".join(f"{col:15}" for col in columns)
        print(header)
        print("-" * len(header))

        # Print rows (limit to 10 for display)
        for i, row in enumerate(data[:10]):
            row_str = " | ".join(f"{str(row[col]):15}" for col in columns)
            print(row_str)

        if len(data) > 10:
            print(f"\n... and {len(data) - 10} more rows")

        print(f"\nTotal rows: {len(data)}")

    def interactive_mode(self):
        """Run the system in interactive mode"""
        print("\n" + "=" * 60)
        print("INTERACTIVE MODE")
        print("=" * 60)
        print("\nCommands:")
        if self.speech_recognizer:
            print("  'voice' - Use voice input")
        else:
            print("  'voice' - Use voice input (NOT AVAILABLE)")
        print("  'text' - Use text input")
        print("  'history' - Show conversation history")
        print("  'clear' - Clear conversation context")
        print("  'suggestions' - Show follow-up suggestions")
        print("  'quit' - Exit the system")
        print()

        while True:
            try:
                command = input("\nEnter command (voice/text/quit): ").strip().lower()

                if command == 'quit':
                    print("Exiting system...")
                    break

                elif command == 'voice':
                    result = self.process_voice_query(use_voice=True)

                    if result['success']:
                        self.display_results(result)
                    else:
                        print(f"\n✗ Error: {result['error']}")

                elif command == 'text':
                    text_query = input("Enter your query: ").strip()
                    result = self.process_voice_query(use_voice=False, text_query=text_query)

                    if result['success']:
                        self.display_results(result)
                    else:
                        print(f"\n✗ Error: {result['error']}")

                elif command == 'history':
                    print("\n" + "=" * 60)
                    print(self.conversation_context.get_conversation_summary())
                    print("=" * 60)

                elif command == 'clear':
                    self.conversation_context.clear_context()
                    if self.voice_feedback:
                        self.voice_feedback.speak("Conversation history cleared.")

                elif command == 'suggestions':
                    suggestions = self.conversation_context.suggest_followup_queries()
                    if suggestions:
                        print("\n📝 Suggested follow-up questions:")
                        for i, suggestion in enumerate(suggestions, 1):
                            print(f"  {i}. {suggestion}")
                    else:
                        print("\nNo suggestions available. Try asking a query first!")

                else:
                    print("Invalid command. Use 'voice', 'text', 'history', 'clear', 'suggestions', or 'quit'")

            except KeyboardInterrupt:
                print("\n\nExiting system...")
                break

            except Exception as e:
                print(f"\n✗ Error: {e}")

    def cleanup(self):
        """Cleanup resources"""
        print("\nCleaning up...")
        self.database_handler.disconnect()
        print("Goodbye!")


def main():
    """Main entry point"""
    system = VoiceAISystem()

    try:
        # Run interactive mode
        system.interactive_mode()

    except Exception as e:
        print(f"System error: {e}")

    finally:
        system.cleanup()


if __name__ == "__main__":
    main()
