"""
Voice Feedback Module
Provides text-to-speech feedback for query results and system messages
"""

import pyttsx3
from typing import Optional, Dict, Any, List
from .config_loader import get_config


class VoiceFeedback:
    """Handles text-to-speech conversion for voice feedback"""

    def __init__(self):
        """Initialize the voice feedback system"""
        self.config = get_config()
        self.enabled = self.config.get('voice_feedback.enabled', True)

        try:
            self.engine = pyttsx3.init()

            # Configure voice properties
            rate = self.config.get('voice_feedback.rate', 175)
            volume = self.config.get('voice_feedback.volume', 0.9)

            self.engine.setProperty('rate', rate)
            self.engine.setProperty('volume', volume)

            # Try to set a pleasant voice (prefer female voices for assistants)
            voices = self.engine.getProperty('voices')
            if len(voices) > 1:
                self.engine.setProperty('voice', voices[1].id)

            print("✓ Voice feedback system initialized")

        except Exception as e:
            print(f"⚠ Voice feedback unavailable: {e}")
            self.enabled = False
            self.engine = None

    def speak(self, text: str, wait: bool = True):
        """
        Speak the given text

        Args:
            text: Text to speak
            wait: Whether to wait for speech to complete
        """
        if not self.enabled or not self.engine:
            return

        try:
            self.engine.say(text)
            if wait:
                self.engine.runAndWait()
        except Exception as e:
            print(f"Error speaking: {e}")

    def speak_query_confirmation(self, sql_query: str) -> bool:
        """
        Ask for voice confirmation to execute query

        Args:
            sql_query: The SQL query to confirm

        Returns:
            Boolean indicating if user confirmed
        """
        self.speak("I generated an S Q L query. Would you like me to execute it?", wait=True)

        # Get user input
        response = input("Execute query? (yes/no): ").strip().lower()

        if response in ['yes', 'y']:
            self.speak("Executing query now.")
            return True
        else:
            self.speak("Query cancelled.")
            return False

    def speak_results_summary(self, results: List[Dict], query_type: str = "general"):
        """
        Provide voice summary of query results

        Args:
            results: Query results
            query_type: Type of query (count, sum, list, etc.)
        """
        if not results:
            self.speak("The query returned no results.")
            return

        num_results = len(results)

        # Determine query type and create appropriate message
        if query_type == "count" or (num_results == 1 and len(results[0]) == 1):
            # Single value result
            value = list(results[0].values())[0]
            self.speak(f"The result is {value}.")

        elif num_results == 1:
            # Single row result
            self.speak(f"I found one record with {len(results[0])} fields.")

        elif num_results <= 5:
            # Small result set
            self.speak(f"I found {num_results} records.")

        elif num_results <= 50:
            # Medium result set
            self.speak(f"I found {num_results} records. Displaying the results now.")

        else:
            # Large result set
            self.speak(f"I found {num_results} records. That's quite a lot. Displaying the first few.")

    def speak_error(self, error_message: str):
        """
        Speak an error message

        Args:
            error_message: The error to announce
        """
        self.speak(f"I encountered an error: {error_message}")

    def speak_welcome(self):
        """Speak a welcome message"""
        self.speak("Voice A I system ready. I'm listening for your database query.")

    def speak_listening(self):
        """Announce that system is listening"""
        self.speak("I'm listening. Please speak your query now.")

    def speak_processing(self):
        """Announce that query is being processed"""
        self.speak("Processing your query.")

    def speak_analyzing_results(self):
        """Announce analysis of results"""
        self.speak("Analyzing the results.")

    def analyze_and_speak_insights(self, results: List[Dict], query_text: str):
        """
        Analyze results and provide intelligent insights

        Args:
            results: Query results
            query_text: Original query text
        """
        if not results or len(results) == 0:
            return

        insights = []

        # Check for numeric columns and provide statistics
        numeric_cols = []
        for col_name, value in results[0].items():
            if isinstance(value, (int, float)):
                numeric_cols.append(col_name)

        if numeric_cols and len(results) > 1:
            for col in numeric_cols[:2]:  # Max 2 numeric columns
                values = [row[col] for row in results if row[col] is not None]
                if values:
                    avg_val = sum(values) / len(values)
                    max_val = max(values)
                    min_val = min(values)

                    insights.append(f"For {col}, the average is {avg_val:.2f}, "
                                  f"with a maximum of {max_val} and minimum of {min_val}.")

        # Speak insights
        if insights:
            self.speak("Here are some insights. " + " ".join(insights[:2]))

    def offer_next_action(self):
        """
        Offer suggestions for next actions
        """
        self.speak("Would you like to ask another question?")

    def speak_goodbye(self):
        """Speak goodbye message"""
        self.speak("Goodbye! Thanks for using Voice A I.")

    def set_enabled(self, enabled: bool):
        """
        Enable or disable voice feedback

        Args:
            enabled: Whether to enable voice feedback
        """
        self.enabled = enabled and self.engine is not None
        status = "enabled" if self.enabled else "disabled"
        print(f"Voice feedback {status}")


def test_voice_feedback():
    """Test the voice feedback module"""
    print("\n=== Voice Feedback Test ===\n")

    feedback = VoiceFeedback()

    if not feedback.enabled:
        print("Voice feedback not available")
        return

    # Test welcome
    feedback.speak_welcome()

    # Test result summary
    test_results = [
        {'id': 1, 'name': 'John', 'sales': 1000},
        {'id': 2, 'name': 'Jane', 'sales': 1500},
        {'id': 3, 'name': 'Bob', 'sales': 800}
    ]

    feedback.speak_results_summary(test_results)
    feedback.analyze_and_speak_insights(test_results, "Show me sales")

    # Test goodbye
    feedback.speak_goodbye()


if __name__ == "__main__":
    test_voice_feedback()
