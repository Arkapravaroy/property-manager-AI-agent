from datetime import datetime
from typing import Dict, Any, Set, List
import logging

logger = logging.getLogger(__name__)

class UserSession:
    """User session model for managing user data and conversation state"""

    def __init__(self, user_id: int):
        self.user_id = user_id
        self.state = 'initial'
        self.data: Dict[str, Any] = {}
        self.information_provided: Set[str] = set()
        self.conversation_history: List[Dict[str, Any]] = []
        self.last_activity = datetime.now()
        self.properties_searched: List[Dict[str, Any]] = []
        self.qualification_attempts = 0

    def update_last_activity(self):
        """Update the last activity timestamp"""
        self.last_activity = datetime.now()

    def add_conversation_message(self, role: str, content: str):
        """Add a message to the conversation history"""
        self.conversation_history.append({
            'role': role,
            'content': content,
            'timestamp': datetime.now()
        })

    def update_data(self, key: str, value: Any):
        """Update session data and mark field as provided"""
        if value is not None:
            old_value = self.data.get(key)
            self.data[key] = value
            self.information_provided.add(key)

            if old_value != value:
                logger.info(f"✅ UPDATED {key}: {old_value} → {value}")
            else:
                logger.info(f"✅ CONFIRMED {key}: {value}")

    def get_recent_context(self, num_messages: int = 6) -> List[str]:
        """Get recent conversation context as formatted strings"""
        recent_messages = self.conversation_history[-num_messages:]
        context_messages = []

        for msg in recent_messages:
            if isinstance(msg, dict) and 'role' in msg and 'content' in msg:
                context_messages.append(f"{msg['role']}: {msg['content']}")

        return context_messages

    def reset(self):
        """Reset the session to initial state"""
        logger.info(f"Resetting session for user {self.user_id}")
        self.state = 'initial'
        self.data = {}
        self.information_provided = set()
        self.conversation_history = []
        self.last_activity = datetime.now()
        self.properties_searched = []
        self.qualification_attempts = 0

class SessionManager:
    """Manager for handling multiple user sessions"""

    def __init__(self):
        self.sessions: Dict[int, UserSession] = {}

    def get_session(self, user_id: int) -> UserSession:
        """Get or create a user session"""
        if user_id not in self.sessions:
            self.sessions[user_id] = UserSession(user_id)

        # Update last activity
        self.sessions[user_id].update_last_activity()
        return self.sessions[user_id]

    def reset_session(self, user_id: int):
        """Reset a user's session"""
        if user_id in self.sessions:
            self.sessions[user_id].reset()
        else:
            self.sessions[user_id] = UserSession(user_id)

    def cleanup_old_sessions(self, hours: int = 24):
        """Clean up sessions older than specified hours"""
        current_time = datetime.now()
        old_sessions = []

        for user_id, session in self.sessions.items():
            time_diff = current_time - session.last_activity
            if time_diff.total_seconds() > (hours * 3600):
                old_sessions.append(user_id)

        for user_id in old_sessions:
            del self.sessions[user_id]
            logger.info(f"Cleaned up old session for user {user_id}")

        return len(old_sessions)
