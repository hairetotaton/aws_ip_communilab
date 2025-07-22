"""State management service for conversation flow"""
from typing import Dict, Optional, List, Tuple
import logging
from ..models import ConversationState, ApplicationData
from ..common.i18n import i18n
from ..common.exceptions import StateTransitionException

logger = logging.getLogger(__name__)


class StateManager:
    """Manages conversation state transitions and validations"""
    
    def __init__(self):
        # Define valid state transitions
        self.state_transitions: Dict[ConversationState, List[ConversationState]] = {
            ConversationState.INITIAL: [ConversationState.ID_UPLOAD],
            ConversationState.ID_UPLOAD: [ConversationState.FACE_AUTH, ConversationState.ID_UPLOAD],
            ConversationState.FACE_AUTH: [ConversationState.PERSONAL_INFO, ConversationState.FACE_AUTH],
            ConversationState.PERSONAL_INFO: [ConversationState.DOCUMENT_CHOICE],
            ConversationState.DOCUMENT_CHOICE: [ConversationState.BANK_DOCS, ConversationState.INSURANCE_DOCS],
            ConversationState.BANK_DOCS: [ConversationState.INSURANCE_DOCS, ConversationState.COMPLETED],
            ConversationState.INSURANCE_DOCS: [ConversationState.BANK_DOCS, ConversationState.COMPLETED],
            ConversationState.COMPLETED: [ConversationState.INITIAL]  # Allow restart
        }
        
        # Define state dependencies
        self.state_dependencies: Dict[ConversationState, List[str]] = {
            ConversationState.FACE_AUTH: ['id_card_image'],
            ConversationState.PERSONAL_INFO: ['id_card_image', 'face_match_result'],
            ConversationState.DOCUMENT_CHOICE: ['delivery_address', 'email'],
            ConversationState.BANK_DOCS: ['document_choice'],
            ConversationState.INSURANCE_DOCS: ['document_choice'],
            ConversationState.COMPLETED: []
        }
    
    def get_next_state(self, current_state: ConversationState, session_data: ApplicationData) -> ConversationState:
        """Determine next state based on current state and session data"""
        # Default state flow
        default_flow = {
            ConversationState.INITIAL: ConversationState.ID_UPLOAD,
            ConversationState.ID_UPLOAD: ConversationState.FACE_AUTH,
            ConversationState.FACE_AUTH: ConversationState.PERSONAL_INFO,
            ConversationState.PERSONAL_INFO: ConversationState.DOCUMENT_CHOICE,
            ConversationState.DOCUMENT_CHOICE: ConversationState.BANK_DOCS,
            ConversationState.BANK_DOCS: ConversationState.INSURANCE_DOCS,
            ConversationState.INSURANCE_DOCS: ConversationState.COMPLETED,
            ConversationState.COMPLETED: ConversationState.COMPLETED
        }
        
        # Handle dynamic transitions
        if current_state == ConversationState.DOCUMENT_CHOICE:
            if session_data.document_choice == "bank":
                return ConversationState.BANK_DOCS
            elif session_data.document_choice == "insurance":
                return ConversationState.INSURANCE_DOCS
        
        elif current_state == ConversationState.BANK_DOCS:
            if session_data.bank_meets_criteria:
                return ConversationState.COMPLETED
            else:
                return ConversationState.INSURANCE_DOCS
        
        elif current_state == ConversationState.INSURANCE_DOCS:
            if session_data.insurance_meets_criteria:
                return ConversationState.COMPLETED
            elif session_data.document_choice == "insurance":
                # Insurance was chosen first, try bank docs
                return ConversationState.BANK_DOCS
            else:
                # Both documents don't meet criteria
                return ConversationState.COMPLETED
        
        return default_flow.get(current_state, ConversationState.COMPLETED)
    
    def validate_state_transition(self, current_state: ConversationState, next_state: ConversationState) -> bool:
        """Validate if state transition is allowed"""
        valid_transitions = self.state_transitions.get(current_state, [])
        return next_state in valid_transitions
    
    def validate_state_dependencies(self, state: ConversationState, session_data: ApplicationData) -> Tuple[bool, Optional[str]]:
        """Check if all dependencies for a state are met
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        dependencies = self.state_dependencies.get(state, [])
        
        for dep in dependencies:
            value = getattr(session_data, dep, None)
            if not value:
                return False, f"Missing required data: {dep}"
        
        return True, None
    
    def get_state_progress(self, state: ConversationState) -> int:
        """Get progress percentage for current state"""
        state_order = [
            ConversationState.INITIAL,
            ConversationState.ID_UPLOAD,
            ConversationState.FACE_AUTH,
            ConversationState.PERSONAL_INFO,
            ConversationState.DOCUMENT_CHOICE,
            ConversationState.BANK_DOCS,
            ConversationState.INSURANCE_DOCS,
            ConversationState.COMPLETED
        ]
        
        try:
            current_index = state_order.index(state)
            return int((current_index / (len(state_order) - 1)) * 100)
        except ValueError:
            return 0
    
    def get_state_display_info(self, state: ConversationState, language: str = 'ko') -> Dict[str, str]:
        """Get display information for a state"""
        state_key = f"progress.{state.value.lower()}"
        return {
            "name": i18n.get(state_key, language),
            "state": state.value,
            "progress": self.get_state_progress(state)
        }
    
    def get_required_fields_for_state(self, state: ConversationState) -> List[str]:
        """Get list of required fields for a state"""
        field_requirements = {
            ConversationState.ID_UPLOAD: ['id_card_image'],
            ConversationState.FACE_AUTH: ['selfie_image'],
            ConversationState.PERSONAL_INFO: ['delivery_address', 'email'],
            ConversationState.DOCUMENT_CHOICE: ['document_choice'],
            ConversationState.BANK_DOCS: ['bank_name', 'bank_document'],
            ConversationState.INSURANCE_DOCS: ['insurance_company', 'insurance_document']
        }
        return field_requirements.get(state, [])
    
    def is_state_complete(self, state: ConversationState, session_data: ApplicationData) -> bool:
        """Check if all requirements for a state are complete"""
        required_fields = self.get_required_fields_for_state(state)
        
        for field in required_fields:
            if not getattr(session_data, field, None):
                return False
        
        # Additional validation for specific states
        if state == ConversationState.FACE_AUTH:
            return getattr(session_data, 'face_match_result', False)
        
        return True
    
    def get_state_instructions(self, state: ConversationState, language: str = 'ko') -> str:
        """Get instructions for current state"""
        instruction_key = f"state.{state.value.lower()}.prompt"
        return i18n.get(instruction_key, language)
    
    def handle_state_error(self, state: ConversationState, error: Exception, language: str = 'ko') -> str:
        """Handle errors for specific states"""
        error_messages = {
            ConversationState.ID_UPLOAD: "error.id_upload_failed",
            ConversationState.FACE_AUTH: "error.face_auth_failed",
            ConversationState.BANK_DOCS: "error.bank_doc_failed",
            ConversationState.INSURANCE_DOCS: "error.insurance_doc_failed"
        }
        
        error_key = error_messages.get(state, "error.generic")
        return i18n.get(error_key, language)


# Import Tuple at the top
from typing import Dict, Optional, List, Tuple

# Create singleton instance
state_manager = StateManager()