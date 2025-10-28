"""
Voice AI System Modules Package
"""

from .config_loader import ConfigLoader, get_config
from .text_to_sql import TextToSQLConverter
from .database_handler import DatabaseHandler
from .powerbi_integration import PowerBIIntegration
from .conversation_context import ConversationContext
from .query_explainer import QueryExplainer

# Optional: Speech recognition (requires whisper)
try:
    from .speech_recognition import SpeechRecognizer
    SPEECH_AVAILABLE = True
except ImportError:
    SpeechRecognizer = None
    SPEECH_AVAILABLE = False

# Optional: Voice feedback (requires pyttsx3)
try:
    from .voice_feedback import VoiceFeedback
    VOICE_FEEDBACK_AVAILABLE = True
except ImportError:
    VoiceFeedback = None
    VOICE_FEEDBACK_AVAILABLE = False

__all__ = [
    'ConfigLoader',
    'get_config',
    'SpeechRecognizer',
    'TextToSQLConverter',
    'DatabaseHandler',
    'PowerBIIntegration',
    'VoiceFeedback',
    'ConversationContext',
    'QueryExplainer',
    'SPEECH_AVAILABLE',
    'VOICE_FEEDBACK_AVAILABLE'
]
