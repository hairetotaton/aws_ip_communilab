from fastapi import FastAPI, HTTPException, Request, UploadFile, File, Form, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import Dict, Any, List, Optional
import uvicorn
import logging
import base64
from datetime import datetime
from contextlib import asynccontextmanager

# Import from organized modules
from .models import (
    MessageRole, ConversationState, Message, 
    ChatRequest, ChatResponse, ApplicationData, ErrorResponse
)
from .common import config, i18n, SessionNotFoundException, InvalidFileException
from .utils import setup_logging, get_logger, async_error_handler, async_time_it
from .services import (
    session_manager, state_manager,
    LLMService, ImageProcessingService, FaceComparisonService,
    CrewAIService, OrchestratorAgent, DocumentAnalysisService,
    FileHandlerService
)

# Setup logging
setup_logging()
logger = get_logger(__name__)

# Validate configuration
config.validate()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting TapTapO Card Application API")
    await session_manager.start_cleanup_task()
    
    yield
    
    # Shutdown
    logger.info("Shutting down TapTapO Card Application API")
    await session_manager.stop_cleanup_task()

# Create FastAPI app with configuration
app = FastAPI(
    title=config.API_TITLE,
    version=config.API_VERSION,
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=config.CORS_ALLOW_CREDENTIALS,
    allow_methods=config.CORS_ALLOW_METHODS,
    allow_headers=config.CORS_ALLOW_HEADERS,
)

# Initialize services with dependency injection
def get_llm_service() -> LLMService:
    return LLMService()

def get_image_service() -> ImageProcessingService:
    return ImageProcessingService()

def get_face_comparison_service() -> FaceComparisonService:
    return FaceComparisonService()

def get_crew_ai_service() -> CrewAIService:
    return CrewAIService()

def get_orchestrator() -> OrchestratorAgent:
    return OrchestratorAgent()

def get_document_analysis_service() -> DocumentAnalysisService:
    return DocumentAnalysisService()

# Create service instances
llm_service = get_llm_service()
image_service = get_image_service()
face_comparison_service = get_face_comparison_service()
crew_ai_service = get_crew_ai_service()
orchestrator = get_orchestrator()
document_analysis_service = get_document_analysis_service()

# Moved to state_manager service

async def generate_response(state: ConversationState, session_data: ApplicationData, user_message: str, session_id: str) -> ChatResponse:
    """Generate response based on current state and user message"""
    language = session_data.language or 'ko'
    
    try:
        # Handle session restoration - empty message means getting current state
        if not user_message and state != ConversationState.INITIAL:
            # Return appropriate message for current state
            guidance = orchestrator.get_step_guidance(state, language)
            
            # Special handling for states that require file upload
            if state == ConversationState.ID_UPLOAD and not session_data.id_card_image:
                # Include system introduction if not shown before
                if session_data.intro_shown:
                    return ChatResponse(
                        message=guidance,
                        next_state=state,
                        requires_file_upload=True,
                        file_upload_type="id_card"
                    )
                else:
                    # Show system introduction along with ID upload guidance
                    intro_message = orchestrator.get_system_introduction(language)
                    session_data.intro_shown = True
                    combined_message = f"{intro_message}\n\n{guidance}"
                    return ChatResponse(
                        message=combined_message,
                        next_state=state,
                        requires_file_upload=True,
                        file_upload_type="id_card"
                    )
            elif state == ConversationState.FACE_AUTH and not session_data.selfie_image:
                return ChatResponse(
                    message=guidance,
                    next_state=state,
                    requires_file_upload=True,
                    file_upload_type="selfie"
                )
            elif state == ConversationState.BANK_DOCS and not session_data.bank_document:
                # Check if bank is selected
                if session_data.bank_name:
                    bank_guidance = i18n.get("state.bank_docs.upload_prompt", language)
                    return ChatResponse(
                        message=bank_guidance,
                        next_state=state,
                        requires_file_upload=True,
                        file_upload_type="bank_statement"
                    )
                else:
                    # Need to select bank first
                    bank_options = ["국민은행", "우리은행", "신한은행", "기타"] if language == "ko" else ["国民银行", "友利银行", "新韩银行", "其他"]
                    return ChatResponse(
                        message=guidance,
                        next_state=state,
                        options=bank_options
                    )
            elif state == ConversationState.INSURANCE_DOCS and not session_data.insurance_document:
                # Go directly to insurance document upload
                insurance_guidance = i18n.get("state.insurance_docs.upload_prompt", language)
                return ChatResponse(
                    message=insurance_guidance,
                    next_state=state,
                    requires_file_upload=True,
                    file_upload_type="insurance_certificate"
                )
            elif state == ConversationState.PERSONAL_INFO:
                # Check what personal info is needed
                if not session_data.delivery_address:
                    address_options = ["자택", "직장"] if language == "ko" else ["家", "公司"]
                    address_prompt = i18n.get("state.personal_info.address", language)
                    return ChatResponse(
                        message=address_prompt,
                        next_state=state,
                        options=address_options
                    )
                elif not session_data.email:
                    email_prompt = i18n.get("state.personal_info.email", language)
                    return ChatResponse(
                        message=email_prompt,
                        next_state=state
                    )
                else:
                    # All personal info collected, move to document choice
                    doc_choice_prompt = i18n.get("state.document_choice.prompt", language)
                    doc_options = ["은행 서류", "보험 서류"] if language == "ko" else ["银行文件", "保险文件"]
                    return ChatResponse(
                        message=doc_choice_prompt,
                        next_state=ConversationState.DOCUMENT_CHOICE,
                        options=doc_options
                    )
            elif state == ConversationState.DOCUMENT_CHOICE:
                # Show document choice options
                doc_choice_prompt = i18n.get("state.document_choice.prompt", language)
                doc_options = ["은행 서류", "보험 서류"] if language == "ko" else ["银行文件", "保险文件"]
                return ChatResponse(
                    message=doc_choice_prompt,
                    next_state=state,
                    options=doc_options
                )
            elif state == ConversationState.ID_UPLOAD:
                # Handle ID upload state with file upload requirement
                return ChatResponse(
                    message=guidance,
                    next_state=state,
                    requires_file_upload=True,
                    file_upload_type="id_card"
                )
            elif state == ConversationState.FACE_AUTH:
                # Handle face auth state with selfie upload requirement
                return ChatResponse(
                    message=guidance,
                    next_state=state,
                    requires_file_upload=True,
                    file_upload_type="selfie"
                )
            else:
                # Return general guidance for the state
                return ChatResponse(
                    message=guidance,
                    next_state=state
                )
        
        # Detect user intent
        intent = orchestrator.detect_user_intent(user_message, state)
        
        # Handle file reupload request
        if intent == "reupload":
            if state == ConversationState.INSURANCE_DOCS:
                # Clear existing insurance document data
                session_data.insurance_document = None
                session_data.insurance_analysis = None
                session_data.insurance_meets_criteria = None
                
                message = i18n.get("state.insurance_docs.reupload", language) or \
                         ("네, 보험납입증명서를 다시 업로드해주세요." if language == "ko" else "好的，请重新上传您的保险缴费证明。")
                
                return ChatResponse(
                    message=message,
                    next_state=state,  # Stay in same state
                    requires_file_upload=True,
                    file_upload_type="insurance_certificate"
                )
            elif state == ConversationState.BANK_DOCS:
                # Clear existing bank document data
                session_data.bank_document = None
                session_data.bank_analysis = None
                session_data.bank_meets_criteria = None
                
                message = i18n.get("state.bank_docs.reupload", language) or \
                         ("네, 은행 서류를 다시 업로드해주세요." if language == "ko" else "好的，请重新上传您的银行文件。")
                
                return ChatResponse(
                    message=message,
                    next_state=state,  # Stay in same state
                    requires_file_upload=True,
                    file_upload_type="bank_statement"
                )
            elif state == ConversationState.ID_UPLOAD:
                # Clear existing ID card data
                session_data.id_card_image = None
                session_data.id_card_face_image = None
                session_data.name = None
                session_data.birth_date = None
                
                message = i18n.get("state.id_upload.reupload", language) or \
                         ("네, 신분증을 다시 업로드해주세요." if language == "ko" else "好的，请重新上传您的身份证。")
                
                return ChatResponse(
                    message=message,
                    next_state=state,  # Stay in same state
                    requires_file_upload=True,
                    file_upload_type="id_card"
                )
            elif state == ConversationState.FACE_AUTH:
                # Clear existing selfie data
                session_data.selfie_image = None
                session_data.face_match_result = None
                
                message = i18n.get("state.face_auth.reupload", language) or \
                         ("네, 셀피 사진을 다시 촬영해주세요." if language == "ko" else "好的，请重新拍摄自拍照片。")
                
                return ChatResponse(
                    message=message,
                    next_state=state,  # Stay in same state
                    requires_file_upload=True,
                    file_upload_type="selfie"
                )
        
        # Handle restart request
        if intent == "restart":
            session_manager.reset_session(session_id)
            restart_response = orchestrator.handle_restart_request(language)
            return ChatResponse(
                message=restart_response["message"],
                next_state=restart_response["next_state"],
                requires_file_upload=False
            )
        
        # Handle question intent
        if intent == "question":
            answer = orchestrator.handle_user_question(user_message, state, language)
            
            # For certain states, include file upload requirement
            requires_file_upload = False
            file_upload_type = None
            
            if state == ConversationState.ID_UPLOAD and not session_data.id_card_image:
                requires_file_upload = True
                file_upload_type = "id_card"
            elif state == ConversationState.FACE_AUTH and not session_data.selfie_image:
                requires_file_upload = True
                file_upload_type = "selfie"
            elif state == ConversationState.BANK_DOCS and not session_data.bank_document:
                requires_file_upload = True
                file_upload_type = "bank_statement"
            elif state == ConversationState.INSURANCE_DOCS and not session_data.insurance_document:
                requires_file_upload = True
                file_upload_type = "insurance_certificate"
            
            return ChatResponse(
                message=answer,
                next_state=state,
                requires_file_upload=requires_file_upload,
                file_upload_type=file_upload_type
            )
        
        # Handle help request
        if intent == "help":
            help_message = orchestrator.handle_help_request(state, language)
            guidance = orchestrator.get_step_guidance(state, language)
            
            enhanced_message = help_message
            if guidance:
                enhanced_message += f"\n\n{guidance}"
            
            return ChatResponse(
                message=enhanced_message,
                next_state=state,
                requires_file_upload=False
            )
        
        # Handle FACE_AUTH state without selfie
        if state == ConversationState.FACE_AUTH and not session_data.selfie_image:
            face_auth_message = i18n.get("state.face_auth.prompt", language)
            return ChatResponse(
                message=face_auth_message,
                next_state=ConversationState.FACE_AUTH,
                requires_file_upload=True,
                file_upload_type="selfie"
            )
        
        # Update session data based on state
        _update_session_data_from_message(state, session_data, user_message, language)
        
        # Process request with orchestrator
        orchestrator_response = orchestrator.process_request(
            session_id=session_id,
            user_message=user_message,
            session_data=session_data,
            current_state=state,
            language=language
        )
        
        # Handle error responses
        if orchestrator_response.get("error"):
            error_message = orchestrator_response.get("message", i18n.get("error.generic", language))
            return ChatResponse(
                message=error_message,
                next_state=state
            )
        
        # Handle nationality detection in INITIAL state
        if state == ConversationState.INITIAL and orchestrator_response.get("nationality"):
            session_data.user_type = orchestrator_response["nationality"]
            session_data.language = orchestrator_response["language"]
            language = session_data.language
            
            if not session_data.intro_shown:
                intro_message = orchestrator.get_system_introduction(language)
                session_data.intro_shown = True
                
                guidance = orchestrator.get_step_guidance(ConversationState.ID_UPLOAD, language)
                
                combined_message = f"{intro_message}\n\n{guidance}"
                
                return ChatResponse(
                    message=combined_message,
                    next_state=ConversationState.ID_UPLOAD,
                    requires_file_upload=True,
                    file_upload_type="id_card"
                )
            else:
                # If intro was already shown, just show the guidance
                guidance = orchestrator.get_step_guidance(ConversationState.ID_UPLOAD, language)
                
                return ChatResponse(
                    message=guidance,
                    next_state=ConversationState.ID_UPLOAD,
                    requires_file_upload=True,
                    file_upload_type="id_card"
                )
        
        # Build enhanced response
        next_state = orchestrator_response.get("next_state", state)
        base_message = orchestrator_response.get("message", "")
        
        # Don't show progress for initial nationality confirmation
        if state == ConversationState.INITIAL and next_state == ConversationState.ID_UPLOAD:
            # Just show the message without progress indicator
            enhanced_message = base_message
        else:
            # Remove progress indicator completely
            enhanced_message = base_message
            
            # Only add guidance for certain states, skip for email input
            if next_state != ConversationState.PERSONAL_INFO or not session_data.delivery_address:
                guidance = orchestrator.get_step_guidance(next_state, language)
                if guidance:
                    enhanced_message += f"\n\n{guidance}"
        
        # Create response
        response = ChatResponse(
            message=enhanced_message,
            next_state=next_state,
            requires_file_upload=orchestrator_response.get("requires_file_upload", False),
            file_upload_type=orchestrator_response.get("file_upload_type"),
            options=orchestrator_response.get("options", [])
        )
        
        # Handle application ID for completed state
        if state == ConversationState.COMPLETED and response.next_state == ConversationState.COMPLETED:
            if orchestrator_response.get("application_id"):
                session_data.application_id = orchestrator_response["application_id"]
        
        return response
        
    except Exception as e:
        logger.error(f"Error in generate_response: {e}")
        return ChatResponse(
            message=i18n.get("error.generic", language),
            next_state=state
        )


def _update_session_data_from_message(state: ConversationState, session_data: ApplicationData, user_message: str, language: str):
    """Update session data based on user message and current state"""
    if state == ConversationState.PERSONAL_INFO:
        # Handle address selection
        if not session_data.delivery_address:
            address_options = ["자택", "직장"] if language == "ko" else ["家", "公司"]
            if user_message in address_options:
                session_data.delivery_address = user_message
        # Handle email input
        elif session_data.delivery_address and not session_data.email:
            from .utils.validators import validators
            if validators.validate_email(user_message.strip()):
                session_data.email = user_message.strip()
    
    elif state == ConversationState.BANK_DOCS and not session_data.bank_name:
        bank_options = ["국민은행", "우리은행", "신한은행", "기타"] if language == "ko" else ["国民银行", "友利银行", "新韩银行", "其他"]
        if user_message in bank_options:
            session_data.bank_name = user_message
    
    # Insurance company selection removed - go directly to document upload

@app.get("/")
async def root():
    return {"message": "TapTapO Card Application API"}

@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    return JSONResponse(
        status_code=400,
        content={"error": "Invalid input", "detail": str(exc)}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": "An unexpected error occurred"}
    )

@app.post("/chat", response_model=ChatResponse)
@async_error_handler()
@async_time_it("chat_endpoint")
async def chat(request: ChatRequest):
    """Process chat request"""
    # Get or create session
    if not session_manager.session_exists(request.session_id):
        session_manager.create_session(request.session_id)
    
    session_data = session_manager.get_session(request.session_id)
    
    # Use saved state from session if not provided in request
    if request.current_state:
        current_state = request.current_state
    else:
        # Get current state from session metadata
        metadata = session_manager.get_session_metadata(request.session_id)
        saved_state = metadata.get('current_state')
        if saved_state:
            if isinstance(saved_state, str):
                current_state = ConversationState(saved_state)
            else:
                current_state = saved_state
        else:
            current_state = ConversationState.INITIAL
    
    logger.info(f"Processing chat request for session {request.session_id}, state: {current_state}, request_state: {request.current_state}, saved_state: {metadata.get('current_state') if 'metadata' in locals() else 'N/A'}")
    
    # Save user message to history
    if request.message:
        user_message = {
            "role": MessageRole.USER.value,
            "content": request.message,
            "timestamp": datetime.now().isoformat(),
            "conversation_state": current_state.value
        }
        session_manager.add_message(request.session_id, user_message)
    
    # Update session state
    session_manager.update_session_state(request.session_id, current_state)
    
    # Update session memory in CrewAI service
    crew_ai_service.update_session_memory(
        request.session_id, session_data, current_state, request.message
    )
    
    # Generate response
    response = await generate_response(current_state, session_data, request.message, request.session_id)
    
    # Save assistant response to history
    assistant_message = {
        "role": MessageRole.ASSISTANT.value,
        "content": response.message,
        "timestamp": datetime.now().isoformat(),
        "conversation_state": response.next_state.value,
        "requires_file_upload": response.requires_file_upload,
        "file_upload_type": response.file_upload_type,
        "options": response.options
    }
    session_manager.add_message(request.session_id, assistant_message)
    
    # Update session state if changed
    if response.next_state != current_state:
        session_manager.update_session_state(request.session_id, response.next_state)
    
    if response.next_state == ConversationState.COMPLETED:
        logger.info(f"Completing session {request.session_id}")
    
    return response

# Create file handler service instance
file_handler = FileHandlerService(
    image_service=image_service,
    face_comparison_service=face_comparison_service,
    document_analysis_service=document_analysis_service,
    orchestrator=orchestrator
)

@app.post("/upload/{session_id}")
@async_error_handler()
@async_time_it("upload_endpoint")
async def upload_file(
    session_id: str,
    file_type: str = Form(...),
    file: UploadFile = File(...)
):
    """Handle file upload"""
    # Validate session
    if not session_manager.session_exists(session_id):
        raise SessionNotFoundException(session_id)
    
    session_data = session_manager.get_session(session_id)
    metadata = session_manager.get_session_metadata(session_id)
    current_state = metadata.get('current_state', ConversationState.INITIAL)
    
    # Convert string to enum if necessary
    if isinstance(current_state, str):
        current_state = ConversationState(current_state)
    
    logger.info(f"Processing file upload for session {session_id} with file_type: '{file_type}'")
    
    # Process file upload
    result = await file_handler.process_file_upload(
        session_id=session_id,
        file_type=file_type,
        file=file,
        session_data=session_data
    )
    
    # Update session state if changed
    if "next_state" in result:
        new_state = ConversationState(result["next_state"])
        session_manager.update_session_state(session_id, new_state)
    
    # Add upload message to history with image reference
    if result.get("message"):
        # Create user upload message
        user_upload_message = {
            "role": MessageRole.USER.value,
            "content": _get_upload_message_text(file_type, session_data.language or 'ko'),
            "timestamp": datetime.now().isoformat(),
            "conversation_state": current_state.value,
            "file_upload_type": file_type,
            "file_name": file.filename
        }
        session_manager.add_message(session_id, user_upload_message)
        
        # Create assistant response message
        assistant_message = {
            "role": MessageRole.ASSISTANT.value,
            "content": result["message"],
            "timestamp": datetime.now().isoformat(),
            "conversation_state": result["next_state"],
            "requires_file_upload": result.get("requires_file_upload", False),
            "file_upload_type": result.get("file_upload_type")
        }
        session_manager.add_message(session_id, assistant_message)
    
    return result

def _get_upload_message_text(file_type: str, language: str) -> str:
    """Get upload message text based on file type and language"""
    messages = {
        'ko': {
            'id_card': '신분증을 업로드했습니다.',
            'selfie': '셀피 사진을 업로드했습니다.',
            'bank_doc': '은행 서류를 업로드했습니다.',
            'insurance_doc': '보험 서류를 업로드했습니다.'
        },
        'zh': {
            'id_card': '已上传身份证。',
            'selfie': '已上传自拍照片。',
            'bank_doc': '已上传银行文件。',
            'insurance_doc': '已上传保险文件。'
        }
    }
    
    lang_messages = messages.get(language, messages['ko'])
    return lang_messages.get(file_type, f'{file_type} 파일을 업로드했습니다.')

def _convert_birthdate_to_8digit(birth_date: str) -> str:
    """Convert YYMMDD to YYYYMMDD format for frontend compatibility"""
    if not birth_date or len(birth_date) != 6:
        return birth_date or ""
    
    try:
        yy = int(birth_date[:2])
        # Determine century: 00-25 -> 20XX, 26-99 -> 19XX
        # This assumes people are born between 1926 and 2025
        if yy <= 25:
            return f"20{birth_date}"
        else:
            return f"19{birth_date}"
    except ValueError:
        return birth_date

@app.get("/session/{session_id}/status")
@async_error_handler()
async def get_session_status(session_id: str):
    """Get session status for restoring frontend state"""
    try:
        if not session_manager.session_exists(session_id):
            # Check if session exists in SQLite
            stored_session = session_manager.session_store.load_session(session_id)
            if stored_session:
                # Restore session from SQLite
                session_manager.create_session(session_id)
            else:
                return JSONResponse(
                    status_code=404,
                    content={"error": "Session not found", "session_exists": False}
                )
        
        # Get session info
        session_info = session_manager.get_session_info(session_id)
        session_data = session_manager.get_session(session_id)
        
        # Get current state from metadata
        metadata = session_manager.get_session_metadata(session_id)
        current_state = metadata.get('current_state', ConversationState.INITIAL)
        
        # Convert string to enum if necessary
        if isinstance(current_state, str):
            try:
                current_state = ConversationState(current_state)
            except ValueError:
                current_state = ConversationState.INITIAL
        
        # Check if chat has started (user_type is set)
        chat_started = bool(session_data.user_type)
        
        # Generate guidance message for current state
        guidance_message = None
        requires_file_upload = False
        file_upload_type = None
        
        if chat_started and current_state != ConversationState.INITIAL:
            language = session_data.language or 'ko'
            
            if current_state == ConversationState.ID_UPLOAD:
                # Include system introduction with ID upload guidance
                system_intro = orchestrator.get_system_introduction(language)
                guidance = orchestrator.get_step_guidance(current_state, language)
                guidance_message = f"{system_intro}\n\n{guidance}"
                requires_file_upload = True
                file_upload_type = "id_card"
            elif current_state == ConversationState.FACE_AUTH:
                guidance = orchestrator.get_step_guidance(current_state, language)
                guidance_message = guidance
                requires_file_upload = True
                file_upload_type = "selfie"
            else:
                guidance = orchestrator.get_step_guidance(current_state, language)
                guidance_message = guidance
        
        # Get message history with image data
        message_history = session_manager.get_message_history(session_id)
        
        # Enrich messages with image data for frontend
        enriched_messages = []
        for msg in message_history:
            enriched_msg = msg.copy()
            
            # If message has image reference, add actual image data
            if msg.get('image_reference') and msg['image_reference'].get('has_data'):
                file_type = msg['image_reference']['type']
                
                # Get image data based on type
                image_data = None
                if file_type == 'id_card':
                    image_data = session_data.id_card_image
                elif file_type == 'selfie':
                    image_data = session_data.selfie_image
                elif file_type == 'bank_doc':
                    # Use converted image if available (for PDFs), otherwise use original
                    image_data = session_data.bank_document_image or session_data.bank_document
                elif file_type == 'insurance_doc':
                    # Use converted image if available (for PDFs), otherwise use original
                    image_data = session_data.insurance_document_image or session_data.insurance_document
                
                if image_data:
                    enriched_msg['image_data'] = image_data
                    
            enriched_messages.append(enriched_msg)
        
        return {
            "session_exists": True,
            "chat_started": chat_started,
            "current_state": current_state.value,
            "guidance_message": guidance_message,
            "requires_file_upload": requires_file_upload,
            "file_upload_type": file_upload_type,
            "user_type": session_data.user_type,
            "language": session_data.language,
            "message_history": enriched_messages,
            "application_data": {
                "cardName": "taptap O",  # Fixed card name
                "userName": session_data.name,  # Map name to userName for frontend
                "userType": session_data.user_type,  # Map user_type to userType
                "birthDate": _convert_birthdate_to_8digit(session_data.birth_date),  # Convert YYMMDD to YYYYMMDD
                "email": session_data.email,
                "applicationId": session_data.application_id,  # Map application_id to applicationId
                "language": session_data.language,
                "has_id_card": bool(session_data.id_card_image),
                "has_selfie": bool(session_data.selfie_image),
                "face_verified": session_data.face_match_result,
                "delivery_address": session_data.delivery_address,
                "bank_name": session_data.bank_name,
                "insurance_company": session_data.insurance_company,
                "has_bank_document": bool(session_data.bank_document),
                "has_insurance_document": bool(session_data.insurance_document),
                "bank_document_image": session_data.bank_document_image,
                "insurance_document_image": session_data.insurance_document_image
            }
        }
    except Exception as e:
        logger.error(f"Error getting session status: {e}")
        return JSONResponse(
            status_code=500,
            content={"error": "Failed to get session status"}
        )

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=config.HOST,
        port=config.PORT,
        reload=True,
        log_config=config.get_logging_config()
    )