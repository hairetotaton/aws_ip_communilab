"""Session management service"""
from typing import Dict, Optional, Any, List
import uuid
from datetime import datetime, timedelta
import logging
import asyncio
from ..models import ApplicationData, ConversationState
from ..common.config import config
from ..common.exceptions import SessionNotFoundException
from .session_store import SQLiteSessionStore

logger = logging.getLogger(__name__)


class SessionManager:
    """Manages user sessions and session data"""
    
    def __init__(self):
        self.sessions: Dict[str, ApplicationData] = {}
        self.session_metadata: Dict[str, Dict[str, Any]] = {}
        self.message_history: Dict[str, List[Dict[str, Any]]] = {}  # Store message history
        self.cleanup_task: Optional[asyncio.Task] = None
        self.session_timeout_minutes = config.SESSION_TIMEOUT_MINUTES
        self.session_store = SQLiteSessionStore()
    
    async def start_cleanup_task(self):
        """Start background task for session cleanup"""
        if not self.cleanup_task:
            self.cleanup_task = asyncio.create_task(self._cleanup_expired_sessions())
            logger.info("Started session cleanup task")
    
    async def stop_cleanup_task(self):
        """Stop background cleanup task"""
        if self.cleanup_task:
            self.cleanup_task.cancel()
            try:
                await self.cleanup_task
            except asyncio.CancelledError:
                pass
            logger.info("Stopped session cleanup task")
    
    async def _cleanup_expired_sessions(self):
        """Background task to clean up expired sessions"""
        while True:
            try:
                await asyncio.sleep(300)  # Check every 5 minutes
                
                current_time = datetime.utcnow()
                expired_sessions = []
                
                for session_id, metadata in self.session_metadata.items():
                    last_activity = metadata.get('last_activity', current_time)
                    if current_time - last_activity > timedelta(minutes=self.session_timeout_minutes):
                        expired_sessions.append(session_id)
                
                for session_id in expired_sessions:
                    self.remove_session(session_id)
                    logger.info(f"Cleaned up expired session: {session_id}")
                
                # Also cleanup from SQLite
                self.session_store.cleanup_expired_sessions(self.session_timeout_minutes)
                
                if expired_sessions:
                    logger.info(f"Cleaned up {len(expired_sessions)} expired sessions")
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in session cleanup: {e}")
    
    def create_session(self, session_id: Optional[str] = None) -> str:
        """Create a new session
        
        Args:
            session_id: Optional session ID, will generate if not provided
            
        Returns:
            Session ID
        """
        if not session_id:
            session_id = str(uuid.uuid4())
        
        # Check if session exists in SQLite first
        stored_session = self.session_store.load_session(session_id)
        
        if stored_session:
            # Restore from SQLite
            self.sessions[session_id] = stored_session['application_data']
            self.session_metadata[session_id] = stored_session['metadata']
            
            # Load message history from SQLite
            messages = self.session_store.load_message_history(session_id)
            if messages:
                self.message_history[session_id] = messages
            
            logger.info(f"Restored existing session: {session_id} with {len(messages)} messages")
        else:
            # Create new session
            self.sessions[session_id] = ApplicationData()
            self.session_metadata[session_id] = {
                'created_at': datetime.utcnow(),
                'last_activity': datetime.utcnow(),
                'state_history': [ConversationState.INITIAL]
            }
            
            # Save to SQLite
            self.session_store.save_session(
                session_id,
                self.sessions[session_id],
                ConversationState.INITIAL,
                self.session_metadata[session_id]
            )
            logger.info(f"Created new session: {session_id}")
        
        return session_id
    
    def get_session(self, session_id: str) -> ApplicationData:
        """Get session data
        
        Args:
            session_id: Session ID
            
        Returns:
            Session data
            
        Raises:
            SessionNotFoundException if session not found
        """
        if session_id not in self.sessions:
            # Try to load from SQLite
            stored_session = self.session_store.load_session(session_id)
            if stored_session:
                self.sessions[session_id] = stored_session['application_data']
                self.session_metadata[session_id] = stored_session['metadata']
                logger.info(f"Loaded session {session_id} from storage")
            else:
                raise SessionNotFoundException(session_id)
        
        # Update last activity
        if session_id in self.session_metadata:
            self.session_metadata[session_id]['last_activity'] = datetime.utcnow()
            self.session_store.update_last_activity(session_id)
        
        return self.sessions[session_id]
    
    def update_session(self, session_id: str, data: Dict[str, Any]) -> None:
        """Update session data
        
        Args:
            session_id: Session ID
            data: Data to update
            
        Raises:
            SessionNotFoundException if session not found
        """
        session_data = self.get_session(session_id)
        
        for key, value in data.items():
            if hasattr(session_data, key):
                setattr(session_data, key, value)
                logger.info(f"Updated session {session_id} field {key} = {value}")
            else:
                logger.warning(f"Attempted to set unknown attribute {key} on session {session_id}")
        
        # Update last activity
        self.session_metadata[session_id]['last_activity'] = datetime.utcnow()
        
        # Get current state from metadata
        current_state = self.session_metadata[session_id].get('current_state', ConversationState.INITIAL)
        
        # Save to SQLite
        self.session_store.save_session(
            session_id,
            self.sessions[session_id],
            current_state,
            self.session_metadata[session_id]
        )
        
        logger.info(f"Session {session_id} saved to SQLite with name={session_data.name}, birth_date={session_data.birth_date}")
    
    def update_session_state(self, session_id: str, new_state: ConversationState) -> None:
        """Update session state and track history
        
        Args:
            session_id: Session ID
            new_state: New conversation state
        """
        if session_id not in self.session_metadata:
            raise SessionNotFoundException(session_id)
        
        # Add to state history
        state_history = self.session_metadata[session_id].get('state_history', [])
        if not state_history or state_history[-1] != new_state:
            state_history.append(new_state)
            self.session_metadata[session_id]['state_history'] = state_history
        
        # Update last activity and current state
        self.session_metadata[session_id]['last_activity'] = datetime.utcnow()
        self.session_metadata[session_id]['current_state'] = new_state
        
        # Save to SQLite
        self.session_store.save_session(
            session_id,
            self.sessions[session_id],
            new_state,
            self.session_metadata[session_id]
        )
        
        logger.info(f"Updated session {session_id} state to {new_state.value}")
    
    def get_session_metadata(self, session_id: str) -> Dict[str, Any]:
        """Get session metadata
        
        Args:
            session_id: Session ID
            
        Returns:
            Session metadata
            
        Raises:
            SessionNotFoundException if session not found
        """
        if session_id not in self.session_metadata:
            raise SessionNotFoundException(session_id)
        
        return self.session_metadata[session_id].copy()
    
    def remove_session(self, session_id: str) -> None:
        """Remove a session
        
        Args:
            session_id: Session ID
        """
        if session_id in self.sessions:
            del self.sessions[session_id]
        if session_id in self.session_metadata:
            del self.session_metadata[session_id]
        
        logger.info(f"Removed session: {session_id}")
    
    def session_exists(self, session_id: str) -> bool:
        """Check if session exists
        
        Args:
            session_id: Session ID
            
        Returns:
            True if session exists
        """
        return session_id in self.sessions
    
    def get_active_sessions_count(self) -> int:
        """Get count of active sessions"""
        return len(self.sessions)
    
    def get_session_info(self, session_id: str) -> Dict[str, Any]:
        """Get comprehensive session information
        
        Args:
            session_id: Session ID
            
        Returns:
            Session information including data and metadata
        """
        session_data = self.get_session(session_id)
        metadata = self.get_session_metadata(session_id)
        
        return {
            'session_id': session_id,
            'created_at': metadata.get('created_at'),
            'last_activity': metadata.get('last_activity'),
            'state_history': metadata.get('state_history', []),
            'current_state': metadata.get('state_history', [ConversationState.INITIAL])[-1],
            'user_type': session_data.user_type,
            'language': session_data.language,
            'has_id_card': bool(session_data.id_card_image),
            'has_selfie': bool(session_data.selfie_image),
            'face_verified': session_data.face_match_result,
            'has_bank_doc': bool(session_data.bank_document),
            'has_insurance_doc': bool(session_data.insurance_document),
            'application_id': session_data.application_id
        }
    
    def reset_session(self, session_id: str) -> None:
        """Reset session data while keeping the session
        
        Args:
            session_id: Session ID
        """
        if session_id not in self.sessions:
            raise SessionNotFoundException(session_id)
        
        # Create new application data
        self.sessions[session_id] = ApplicationData()
        
        # Reset metadata but keep creation time
        created_at = self.session_metadata[session_id].get('created_at', datetime.utcnow())
        self.session_metadata[session_id] = {
            'created_at': created_at,
            'last_activity': datetime.utcnow(),
            'state_history': [ConversationState.INITIAL],
            'reset_count': self.session_metadata[session_id].get('reset_count', 0) + 1
        }
        
        # Clear message history
        if session_id in self.message_history:
            self.message_history[session_id] = []
        
        logger.info(f"Reset session: {session_id}")
    
    def add_message(self, session_id: str, message: Dict[str, Any]) -> None:
        """Add a message to session history
        
        Args:
            session_id: Session ID
            message: Message data to store
        """
        # Save to memory cache
        if session_id not in self.message_history:
            self.message_history[session_id] = []
        
        # Add image reference if this is a file upload message
        if message.get('file_upload_type') and session_id in self.sessions:
            session_data = self.sessions[session_id]
            message['image_reference'] = self._get_image_reference(session_data, message['file_upload_type'])
            
        self.message_history[session_id].append(message)
        
        # Save to SQLite
        self.session_store.save_message(session_id, message)
        
        # Update last activity
        if session_id in self.session_metadata:
            self.session_metadata[session_id]['last_activity'] = datetime.utcnow()
    
    def _get_image_reference(self, session_data: ApplicationData, file_type: str) -> Optional[Dict[str, Any]]:
        """Get image reference for message storage
        
        Args:
            session_data: Application data containing images
            file_type: Type of file uploaded
            
        Returns:
            Dictionary with image metadata or None
        """
        image_map = {
            'id_card': session_data.id_card_image,
            'selfie': session_data.selfie_image,
            'bank_doc': session_data.bank_document,
            'insurance_doc': session_data.insurance_document
        }
        
        image_data = image_map.get(file_type)
        if image_data:
            # Calculate size in KB for better readability
            size_bytes = len(image_data) if image_data else 0
            size_kb = round(size_bytes / 1024, 2)
            
            # Return reference with type info (not full data for performance)
            return {
                'type': file_type,
                'has_data': True,
                'size_bytes': size_bytes,
                'size_kb': size_kb,
                'timestamp': datetime.utcnow().isoformat()
            }
        return None
    
    def get_message_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Get message history for a session
        
        Args:
            session_id: Session ID
            
        Returns:
            List of messages
        """
        # Check memory cache first
        if session_id in self.message_history:
            return self.message_history[session_id]
        
        # Load from SQLite
        messages = self.session_store.load_message_history(session_id)
        
        # Cache in memory
        if messages:
            self.message_history[session_id] = messages
        
        return messages


# Create singleton instance
session_manager = SessionManager()