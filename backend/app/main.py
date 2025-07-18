from fastapi import FastAPI, HTTPException, Request, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import Dict, Any, List, Optional
import uvicorn
import logging
import base64
import uuid
from datetime import datetime
import os
from dotenv import load_dotenv
from app.models import (
    MessageRole, ConversationState, Message, 
    ChatRequest, ChatResponse, ApplicationData, ErrorResponse
)
from app.llm_service import LLMService
from app.image_service import ImageProcessingService
from app.face_comparison_service import FaceComparisonService
from app.crew_ai_service import CrewAIService
from app.orchestrator_agent import OrchestratorAgent
from app.document_analysis_service import DocumentAnalysisService

# Load environment variables
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="TapTapO Card Application API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

sessions: Dict[str, ApplicationData] = {}
llm_service = LLMService()
image_service = ImageProcessingService()
face_comparison_service = FaceComparisonService()
crew_ai_service = CrewAIService()
orchestrator = OrchestratorAgent()
document_analysis_service = DocumentAnalysisService()

def get_next_state(current_state: ConversationState, session_data: ApplicationData = None) -> ConversationState:
    # 기본 상태 흐름
    state_flow = {
        ConversationState.INITIAL: ConversationState.ID_UPLOAD,
        ConversationState.ID_UPLOAD: ConversationState.FACE_AUTH,
        ConversationState.FACE_AUTH: ConversationState.PERSONAL_INFO,
        ConversationState.PERSONAL_INFO: ConversationState.DOCUMENT_CHOICE,
        ConversationState.DOCUMENT_CHOICE: ConversationState.BANK_DOCS,  # 기본값
        ConversationState.BANK_DOCS: ConversationState.INSURANCE_DOCS,
        ConversationState.INSURANCE_DOCS: ConversationState.COMPLETED,
    }
    
    # 동적 상태 전이 처리
    if session_data:
        # DOCUMENT_CHOICE에서 선택에 따라 다음 상태 결정
        if current_state == ConversationState.DOCUMENT_CHOICE:
            if session_data.document_choice == "bank":
                return ConversationState.BANK_DOCS
            elif session_data.document_choice == "insurance":
                return ConversationState.INSURANCE_DOCS
        
        # BANK_DOCS에서 조건 충족 여부에 따라 다음 상태 결정
        elif current_state == ConversationState.BANK_DOCS:
            if session_data.bank_meets_criteria:
                return ConversationState.COMPLETED
            else:
                return ConversationState.INSURANCE_DOCS
        
        # INSURANCE_DOCS에서 조건 충족 여부에 따라 다음 상태 결정
        elif current_state == ConversationState.INSURANCE_DOCS:
            if session_data.insurance_meets_criteria:
                return ConversationState.COMPLETED
            elif session_data.document_choice == "insurance":
                # 보험 서류를 먼저 선택했고 조건 미충족시 은행 서류로
                return ConversationState.BANK_DOCS
            else:
                # 두 서류 모두 조건 미충족시 완료
                return ConversationState.COMPLETED
    
    return state_flow.get(current_state, ConversationState.COMPLETED)

def generate_response(state: ConversationState, session_data: ApplicationData, user_message: str, session_id: str) -> ChatResponse:
    # Get language preference
    language = getattr(session_data, 'language', 'ko')
    
    try:
        
        # 사용자 의도 파악
        intent = orchestrator.detect_user_intent(user_message, state)
        
        # 재시작 요청 처리
        if intent == "restart":
            restart_response = orchestrator.handle_restart_request(language)
            # 세션 데이터 초기화
            session_data.__init__()
            return ChatResponse(
                message=restart_response["message"],
                next_state=restart_response["next_state"],
                requires_file_upload=False
            )
        
        # 질문 처리
        if intent == "question":
            answer = orchestrator.handle_user_question(user_message, state, language)
            # 진행 상황과 단계별 안내 추가
            progress = orchestrator.get_progress_indicator(state)
            guidance = orchestrator.get_step_guidance(state, language)
            
            enhanced_message = f"{progress}\n\n{answer}"
            if guidance:
                enhanced_message += f"\n\n{guidance}"
            
            return ChatResponse(
                message=enhanced_message,
                next_state=state,
                requires_file_upload=False
            )
        
        # 도움 요청 처리
        if intent == "help":
            help_message = orchestrator.handle_help_request(state, language)
            progress = orchestrator.get_progress_indicator(state)
            guidance = orchestrator.get_step_guidance(state, language)
            
            enhanced_message = f"{progress}\n\n{help_message}"
            if guidance:
                enhanced_message += f"\n\n{guidance}"
            
            return ChatResponse(
                message=enhanced_message,
                next_state=state,
                requires_file_upload=False
            )
        
        # For FACE_AUTH state with no selfie image, handle directly
        if state == ConversationState.FACE_AUTH and not session_data.selfie_image:
            # Use custom message for face authentication
            if language == "zh":
                face_auth_message = "请上传您的面部照片进行身份验证。"
            else:
                face_auth_message = "본인 확인을 위한 사진을 제공해주세요."
            return ChatResponse(
                message=face_auth_message,
                next_state=ConversationState.FACE_AUTH,
                requires_file_upload=True,
                file_upload_type="selfie"
            )
        
        # Update session data BEFORE calling orchestrator
        # Handle Personal Info state - address/email handling
        if state == ConversationState.PERSONAL_INFO:
            # Save delivery address if user selected one
            if not session_data.delivery_address and user_message in ["자택", "직장", "家", "公司"]:
                session_data.delivery_address = user_message
            # Save email if it's valid
            elif session_data.delivery_address and not session_data.email and '@' in user_message and '.' in user_message:
                session_data.email = user_message
        
        # Handle bank selection in BANK_DOCS state
        if state == ConversationState.BANK_DOCS and not session_data.bank_name:
            bank_options_ko = ["국민은행", "우리은행", "신한은행", "기타"]
            bank_options_zh = ["国民银行", "友利银行", "新韩银行", "其他"]
            if user_message in bank_options_ko or user_message in bank_options_zh:
                session_data.bank_name = user_message
        
        # Handle insurance selection
        if state == ConversationState.INSURANCE_DOCS and not session_data.insurance_company:
            insurance_options_ko = ["삼성생명", "한화생명", "교보생명", "기타"]
            insurance_options_zh = ["三星生命", "韩华生命", "教保生命", "其他"]
            if user_message in insurance_options_ko or user_message in insurance_options_zh:
                session_data.insurance_company = user_message
        
        # NOW call orchestrator with updated session data
        orchestrator_response = orchestrator.process_request(
            session_id=session_id,
            user_message=user_message,
            session_data=session_data,
            current_state=state,
            language=language
        )
        
        # Handle error responses from orchestrator
        if orchestrator_response.get("error"):
            return ChatResponse(
                message=orchestrator_response.get("message", "처리 중 오류가 발생했습니다."),
                next_state=state
            )
        
        # Handle nationality detection in INITIAL state
        if state == ConversationState.INITIAL and orchestrator_response.get("nationality"):
            session_data.user_type = orchestrator_response["nationality"]
            session_data.language = orchestrator_response["language"]
            language = session_data.language  # Update language for guidance
            
            # Show system introduction immediately after nationality is confirmed
            if not session_data.intro_shown:
                intro_message = orchestrator.get_system_introduction(language)
                session_data.intro_shown = True
                
                # Combine intro message with next step guidance
                progress = orchestrator.get_progress_indicator(ConversationState.ID_UPLOAD)
                guidance = orchestrator.get_step_guidance(ConversationState.ID_UPLOAD, language)
                
                combined_message = f"{intro_message}\n\n{progress}\n\n{guidance}"
                
                return ChatResponse(
                    message=combined_message,
                    next_state=ConversationState.ID_UPLOAD,
                    requires_file_upload=True,
                    file_upload_type="id_card"
                )
            
        # 진행 상황 표시
        progress = orchestrator.get_progress_indicator(orchestrator_response.get("next_state", state))
        
        # 단계별 안내
        guidance = orchestrator.get_step_guidance(orchestrator_response.get("next_state", state), language)
        
        # 응답에 추가 정보 포함
        base_message = orchestrator_response.get("message", "")
        enhanced_message = f"{progress}\n\n{base_message}"
        
        if guidance:
            enhanced_message += f"\n\n{guidance}"
        
        # Convert orchestrator response to ChatResponse
        response = ChatResponse(
            message=enhanced_message,
            next_state=orchestrator_response.get("next_state", state),
            requires_file_upload=orchestrator_response.get("requires_file_upload", False),
            file_upload_type=orchestrator_response.get("file_upload_type"),
            options=orchestrator_response.get("options", [])
        )
        
        # Generate application ID for completed state
        if state == ConversationState.COMPLETED and response.next_state == ConversationState.COMPLETED:
            if orchestrator_response.get("application_id"):
                session_data.application_id = orchestrator_response["application_id"]
        
        return response
        
    except Exception as e:
        logger.error(f"Error in generate_response: {e}")
        # Fallback response
        return ChatResponse(
            message="처리 중 오류가 발생했습니다." if language == "ko" else "处理过程中出现错误。",
            next_state=state
        )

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
async def chat(request: ChatRequest):
    try:
        if request.session_id not in sessions:
            sessions[request.session_id] = ApplicationData()
        
        session_data = sessions[request.session_id]
        current_state = request.current_state or ConversationState.INITIAL
        
        logger.info(f"Processing chat request for session {request.session_id}, state: {current_state}")
        
        # Update session memory in CrewAI service
        crew_ai_service.update_session_memory(
            request.session_id, session_data, current_state, request.message
        )
        
        response = generate_response(current_state, session_data, request.message, request.session_id)
        
        if response.next_state == ConversationState.COMPLETED and current_state == ConversationState.INSURANCE_DOCS:
            logger.info(f"Completing session {request.session_id}")
        
        return response
    except Exception as e:
        logger.error(f"Error processing chat request: {e}")
        raise HTTPException(status_code=500, detail="Failed to process chat request")

@app.post("/upload/{session_id}")
async def upload_file(
    session_id: str,
    file_type: str = Form(...),
    file: UploadFile = File(...)
):
    try:
        if session_id not in sessions:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session_data = sessions[session_id]
        
        # Read file content
        content = await file.read()
        file_data = base64.b64encode(content).decode('utf-8')
        
        # Debug logging
        logger.info(f"Processing file upload for session {session_id} with file_type: '{file_type}'")
        
        # Process based on file type
        if file_type == "id_card":
            session_data.id_card_image = file_data
            
            # Get language preference
            language = getattr(session_data, 'language', 'ko')
            
            # Use orchestrator's ID Validator Agent
            logger.info("Attempting to analyze ID card using ID Validator Agent")
            agent_result = orchestrator.analyze_id_card_with_agent(content, language)
            
            if agent_result.get("use_fallback"):
                # Fallback to direct image service
                logger.info("Falling back to direct image service")
                id_info, face_image = image_service.extract_id_card_info_and_face(content)
                logger.info(f"ID extraction result: {id_info}")
                
                if id_info and id_info.get('name'):
                    session_data.name = id_info.get('name', '홍길동')
                    session_data.birth_date = id_info.get('birth_date', '')
                    logger.info(f"Extracted name: {session_data.name}, birth date: {session_data.birth_date}")
                else:
                    session_data.name = '홍길동'
                    logger.warning("Could not extract name from ID card, using default")
                
                # Save extracted face image
                if face_image:
                    session_data.id_card_face_image = base64.b64encode(face_image).decode('utf-8')
                    logger.info("Successfully extracted and saved face from ID card")
                else:
                    logger.warning("Could not extract face from ID card")
            else:
                # Use agent result
                id_info = agent_result.get("id_info", {})
                # Check if agent actually extracted a real name (not placeholder like "[성명]")
                agent_name = id_info.get('name', '')
                # Filter out invalid names and failure messages
                invalid_names = ['확인 불가', '성명', '[성명]', '없음', '불가', 'None', 'null', '']
                if agent_name and not agent_name.startswith('[') and agent_name not in invalid_names:
                    session_data.name = agent_name
                    session_data.birth_date = id_info.get('birth_date', '')
                    logger.info(f"Agent extracted name: {session_data.name}, birth date: {session_data.birth_date}")
                else:
                    # If agent failed to extract real name, try direct image service
                    logger.warning(f"Agent returned placeholder or invalid name: '{agent_name}', trying direct image service")
                    direct_id_info, _ = image_service.extract_id_card_info_and_face(content)
                    if direct_id_info and direct_id_info.get('name'):
                        session_data.name = direct_id_info.get('name', '홍길동')
                        session_data.birth_date = direct_id_info.get('birth_date', '')
                        logger.info(f"Direct service extracted name: {session_data.name}, birth date: {session_data.birth_date}")
                    else:
                        session_data.name = '홍길동'
                        logger.warning("Could not extract name from ID card, using default")
                
                # Still need to extract face image separately
                _, face_image = image_service.extract_id_card_info_and_face(content)
                if face_image:
                    session_data.id_card_face_image = base64.b64encode(face_image).decode('utf-8')
                    logger.info("Successfully extracted and saved face from ID card")
            
            # Create message with birth date if available
            # Ensure name is not None or empty
            display_name = session_data.name if session_data.name else "고객"
            
            if session_data.birth_date:
                birth_year_short = session_data.birth_date[:2]
                birth_month = session_data.birth_date[2:4]
                birth_day = session_data.birth_date[4:6]
                
                # Determine full year (00-99 -> 2000-2099, others -> 1900-1999)
                if birth_year_short.startswith('0'):
                    birth_year_full = f"20{birth_year_short}"
                else:
                    birth_year_full = f"19{birth_year_short}"
                
                message = f"{display_name}님의 신분증이 확인되었습니다.\n생년월일: {birth_year_full}년 {birth_month}월 {birth_day}일"
            else:
                message = f"{display_name}님의 신분증이 확인되었습니다."
            
            return {
                "message": message,
                "next_state": ConversationState.FACE_AUTH.value,
                "requires_file_upload": False,
                "file_upload_type": None
            }
        
        elif file_type == "selfie":
            session_data.selfie_image = file_data
            
            # Compare faces between ID card and selfie
            if session_data.id_card_face_image:
                # Decode base64 images
                id_face_bytes = base64.b64decode(session_data.id_card_face_image)
                
                # Use FaceComparisonService to compare faces
                success, message, similarity = face_comparison_service.verify_face_match(
                    source_image=id_face_bytes,
                    target_image=content,
                    similarity_threshold=90  # 90% threshold
                )
                
                session_data.face_match_result = success
                
                if success:
                    return {
                        "message": message,  # Already includes similarity percentage
                        "next_state": ConversationState.PERSONAL_INFO.value
                    }
                else:
                    # Clear selfie image on failure so user can retry
                    session_data.selfie_image = None
                    return {
                        "message": message,  # Error message from service
                        "next_state": ConversationState.FACE_AUTH.value,
                        "requires_file_upload": True,
                        "file_upload_type": "selfie"
                    }
            else:
                # No face was extracted from ID card
                return {
                    "message": "신분증에서 얼굴을 추출할 수 없었습니다. 다시 시도해주세요.",
                    "next_state": ConversationState.ID_UPLOAD.value,
                    "requires_file_upload": True,
                    "file_upload_type": "id_card"
                }
        
        elif file_type == "bank_doc":
            session_data.bank_document = file_data
            
            # Get language preference
            language = getattr(session_data, 'language', 'ko')
            
            try:
                # Use direct document analysis service (원래 방식)
                logger.info("Analyzing bank document using direct document analysis service")
                
                # Create async generator for document analysis
                analysis_generator = document_analysis_service.analyze_document(
                    file_contents=content,
                    filename=file.filename
                )
                
                # Collect full analysis result
                analysis_text = ""
                async for chunk in analysis_generator:
                    analysis_text += chunk
                
                # Log the analysis text for debugging
                logger.info(f"Bank document analysis result:\n{analysis_text}")
                
                # Parse analysis result
                analysis_result = document_analysis_service.parse_analysis_result(analysis_text)
                logger.info(f"Parsed analysis result: {analysis_result}")
                
                # Validate the document
                is_valid, validation_message = document_analysis_service.validate_bank_document(analysis_result)
                
                # Store analysis result and validation status in session
                session_data.bank_analysis = analysis_result
                session_data.bank_meets_criteria = is_valid
                
                # Get next state based on validation result
                if is_valid:
                    next_state = ConversationState.COMPLETED.value
                    message = f"{analysis_text}\n\n은행 서류가 모든 조건을 충족하여 신청이 완료되었습니다."
                else:
                    next_state = ConversationState.INSURANCE_DOCS.value
                    message = f"{analysis_text}\n\n은행 서류가 조건을 충족하지 않습니다. 보험 서류를 제출해주세요."
                
                # Always show the full analysis result to user
                return {
                    "message": message,
                    "next_state": next_state,
                    "requires_file_upload": False,
                    "file_upload_type": None
                }
                    
            except Exception as e:
                logger.error(f"Error analyzing bank document: {e}")
                error_message = "银行文件分析失败，请重试。" if language == "zh" else "은행 서류 분석 중 오류가 발생했습니다. 다시 시도해주세요."
                return {
                    "message": error_message,
                    "next_state": ConversationState.BANK_DOCS.value,
                    "requires_file_upload": True,
                    "file_upload_type": "bank_doc"
                }
        
        elif file_type == "insurance_doc":
            session_data.insurance_document = file_data
            
            # Get language preference
            language = getattr(session_data, 'language', 'ko')
            
            try:
                # Use document analysis service for insurance documents
                logger.info("Analyzing insurance document using document analysis service")
                
                # Create async generator for insurance document analysis
                analysis_generator = document_analysis_service.analyze_insurance_document(
                    file_contents=content,
                    filename=file.filename
                )
                
                # Collect full analysis result
                analysis_text = ""
                async for chunk in analysis_generator:
                    analysis_text += chunk
                
                # Log the analysis text for debugging
                logger.info(f"Insurance document analysis result:\n{analysis_text}")
                
                # Parse analysis result
                analysis_result = document_analysis_service.parse_insurance_analysis_result(analysis_text)
                logger.info(f"Parsed insurance analysis result: {analysis_result}")
                
                # Store analysis result and validation status in session
                session_data.insurance_analysis = analysis_result
                session_data.insurance_meets_criteria = analysis_result.get('meets_criteria', False)
                
                # Get next state based on validation result and document flow
                if session_data.insurance_meets_criteria:
                    next_state = ConversationState.COMPLETED.value
                    message = f"{analysis_text}\n\n보험 서류가 조건을 충족하여 신청이 완료되었습니다."
                else:
                    # Check if this was the first document choice
                    if session_data.document_choice == "insurance":
                        # Insurance was chosen first, now request bank doc
                        next_state = ConversationState.BANK_DOCS.value
                        message = f"{analysis_text}\n\n보험 서류가 조건을 충족하지 않습니다. 은행 서류를 제출해주세요."
                    else:
                        # Both documents don't meet criteria, complete anyway
                        next_state = ConversationState.COMPLETED.value
                        message = f"{analysis_text}\n\n서류가 모든 조건을 충족하지는 않지만 신청이 완료되었습니다."
                
                return {
                    "message": message,
                    "next_state": next_state,
                    "requires_file_upload": False,
                    "file_upload_type": None
                }
                    
            except Exception as e:
                logger.error(f"Error analyzing insurance document: {e}")
                error_message = "保险文件分析失败，请重试。" if language == "zh" else "보험 서류 분석 중 오류가 발생했습니다. 다시 시도해주세요."
                return {
                    "message": error_message,
                    "next_state": ConversationState.INSURANCE_DOCS.value,
                    "requires_file_upload": True,
                    "file_upload_type": "insurance_doc"
                }
        
        else:
            raise HTTPException(status_code=400, detail="Invalid file type")
            
    except Exception as e:
        logger.error(f"Error uploading file: {e}")
        raise HTTPException(status_code=500, detail="Failed to upload file")

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)