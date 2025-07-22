"""SQLite-based session storage"""
import sqlite3
import json
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from contextlib import contextmanager
import os
from ..models import ApplicationData, ConversationState

logger = logging.getLogger(__name__)


class SQLiteSessionStore:
    """SQLite-based session storage implementation"""
    
    def __init__(self, db_path: str = "./sessions.db"):
        """Initialize SQLite session store
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self._init_database()
        logger.info(f"Initialized SQLite session store at {db_path}")
    
    @contextmanager
    def _get_connection(self):
        """Get database connection with proper cleanup"""
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def _init_database(self):
        """Initialize database schema"""
        with self._get_connection() as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    application_data TEXT NOT NULL,
                    conversation_state TEXT NOT NULL,
                    metadata TEXT NOT NULL,
                    created_at TIMESTAMP NOT NULL,
                    updated_at TIMESTAMP NOT NULL,
                    last_activity TIMESTAMP NOT NULL
                )
            ''')
            
            # Create message history table
            conn.execute('''
                CREATE TABLE IF NOT EXISTS message_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp TIMESTAMP NOT NULL,
                    conversation_state TEXT,
                    requires_file_upload BOOLEAN DEFAULT 0,
                    file_upload_type TEXT,
                    options TEXT,
                    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
                )
            ''')
            
            # Create index for cleanup queries
            conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_last_activity 
                ON sessions(last_activity)
            ''')
            
            # Create index for message history queries
            conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_message_session_id 
                ON message_history(session_id)
            ''')
            
            conn.commit()
            logger.info("Database schema initialized")
    
    def save_session(
        self, 
        session_id: str, 
        application_data: ApplicationData,
        conversation_state: ConversationState,
        metadata: Dict[str, Any]
    ) -> bool:
        """Save session to database
        
        Args:
            session_id: Session identifier
            application_data: Application data object
            conversation_state: Current conversation state
            metadata: Session metadata
            
        Returns:
            True if successful, False otherwise
        """
        try:
            current_time = datetime.utcnow()
            
            # Prepare data for storage
            app_data_json = json.dumps(application_data.dict())
            metadata_json = json.dumps(metadata, default=str)
            
            with self._get_connection() as conn:
                conn.execute('''
                    INSERT OR REPLACE INTO sessions 
                    (session_id, application_data, conversation_state, metadata, 
                     created_at, updated_at, last_activity)
                    VALUES (?, ?, ?, ?, 
                            COALESCE((SELECT created_at FROM sessions WHERE session_id = ?), ?),
                            ?, ?)
                ''', (
                    session_id,
                    app_data_json,
                    conversation_state.value,
                    metadata_json,
                    session_id,  # For the COALESCE subquery
                    current_time,
                    current_time,
                    current_time
                ))
                conn.commit()
                
            logger.debug(f"Session {session_id} saved successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error saving session {session_id}: {e}")
            return False
    
    def load_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Load session from database
        
        Args:
            session_id: Session identifier
            
        Returns:
            Dictionary containing session data or None if not found
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.execute('''
                    SELECT application_data, conversation_state, metadata, 
                           created_at, updated_at, last_activity
                    FROM sessions 
                    WHERE session_id = ?
                ''', (session_id,))
                
                row = cursor.fetchone()
                
                if row:
                    # Parse stored data
                    app_data_dict = json.loads(row['application_data'])
                    metadata = json.loads(row['metadata'])
                    
                    # Update metadata with timestamps from DB
                    metadata['created_at'] = row['created_at']
                    metadata['last_activity'] = row['last_activity']
                    
                    result = {
                        'application_data': ApplicationData(**app_data_dict),
                        'conversation_state': ConversationState(row['conversation_state']),
                        'metadata': metadata
                    }
                    
                    logger.debug(f"Session {session_id} loaded successfully")
                    return result
                else:
                    logger.debug(f"Session {session_id} not found")
                    return None
                    
        except Exception as e:
            logger.error(f"Error loading session {session_id}: {e}")
            return None
    
    def delete_session(self, session_id: str) -> bool:
        """Delete session from database
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with self._get_connection() as conn:
                conn.execute('DELETE FROM sessions WHERE session_id = ?', (session_id,))
                conn.commit()
                
            logger.debug(f"Session {session_id} deleted")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting session {session_id}: {e}")
            return False
    
    def cleanup_expired_sessions(self, timeout_minutes: int = 30) -> int:
        """Clean up expired sessions
        
        Args:
            timeout_minutes: Session timeout in minutes
            
        Returns:
            Number of sessions cleaned up
        """
        try:
            cutoff_time = datetime.utcnow() - timedelta(minutes=timeout_minutes)
            
            with self._get_connection() as conn:
                cursor = conn.execute('''
                    DELETE FROM sessions 
                    WHERE last_activity < ?
                ''', (cutoff_time,))
                
                deleted_count = cursor.rowcount
                conn.commit()
                
            if deleted_count > 0:
                logger.info(f"Cleaned up {deleted_count} expired sessions")
                
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error cleaning up sessions: {e}")
            return 0
    
    def get_active_session_count(self) -> int:
        """Get count of active sessions
        
        Returns:
            Number of active sessions
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.execute('SELECT COUNT(*) as count FROM sessions')
                row = cursor.fetchone()
                return row['count'] if row else 0
                
        except Exception as e:
            logger.error(f"Error counting sessions: {e}")
            return 0
    
    def update_last_activity(self, session_id: str) -> bool:
        """Update last activity timestamp for a session
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with self._get_connection() as conn:
                conn.execute('''
                    UPDATE sessions 
                    SET last_activity = ?, updated_at = ?
                    WHERE session_id = ?
                ''', (datetime.utcnow(), datetime.utcnow(), session_id))
                conn.commit()
                
            return True
            
        except Exception as e:
            logger.error(f"Error updating last activity for {session_id}: {e}")
            return False
    
    def save_message(self, session_id: str, message: Dict[str, Any]) -> bool:
        """Save a message to the history
        
        Args:
            session_id: Session identifier
            message: Message data
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with self._get_connection() as conn:
                options_json = json.dumps(message.get('options', [])) if message.get('options') else None
                
                conn.execute('''
                    INSERT INTO message_history 
                    (session_id, role, content, timestamp, conversation_state, 
                     requires_file_upload, file_upload_type, options)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    session_id,
                    message['role'],
                    message['content'],
                    message['timestamp'],
                    message.get('conversation_state'),
                    message.get('requires_file_upload', False),
                    message.get('file_upload_type'),
                    options_json
                ))
                conn.commit()
                
            logger.debug(f"Message saved for session {session_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving message for {session_id}: {e}")
            return False
    
    def load_message_history(self, session_id: str) -> list:
        """Load message history for a session
        
        Args:
            session_id: Session identifier
            
        Returns:
            List of messages
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.execute('''
                    SELECT role, content, timestamp, conversation_state,
                           requires_file_upload, file_upload_type, options
                    FROM message_history 
                    WHERE session_id = ?
                    ORDER BY timestamp ASC
                ''', (session_id,))
                
                messages = []
                for row in cursor:
                    message = {
                        'role': row['role'],
                        'content': row['content'],
                        'timestamp': row['timestamp'],
                        'conversation_state': row['conversation_state']
                    }
                    
                    if row['requires_file_upload']:
                        message['requires_file_upload'] = bool(row['requires_file_upload'])
                    if row['file_upload_type']:
                        message['file_upload_type'] = row['file_upload_type']
                    if row['options']:
                        message['options'] = json.loads(row['options'])
                    
                    messages.append(message)
                
                logger.debug(f"Loaded {len(messages)} messages for session {session_id}")
                return messages
                
        except Exception as e:
            logger.error(f"Error loading message history for {session_id}: {e}")
            return []