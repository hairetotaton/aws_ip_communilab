import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import uuid
from enum import Enum
from pydantic import BaseModel
from crewai import Agent, Task, Crew, Process
from crewai.llm import LLM
from ..models import ConversationState, ApplicationData
from .crew_ai_service import CrewAIService
from .image_service import ImageProcessingService
from .face_comparison_service import FaceComparisonService
from .llm_service import LLMService
from .document_analysis_service import DocumentAnalysisService
import os
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# 에이전트 간 메시지 형식
class MessageType(str, Enum):
    REQUEST = "request"
    RESPONSE = "response"
    ERROR = "error"
    STATUS = "status"

class AgentMessage(BaseModel):
    from_agent: str
    to_agent: str
    message_type: MessageType
    payload: Dict[str, Any]
    timestamp: datetime
    correlation_id: str

class ProcessStatus(BaseModel):
    current_state: ConversationState
    completed_steps: List[str]
    pending_steps: List[str]
    errors: List[str]
    session_data: Dict[str, Any]

class OrchestratorAgent:
    """전체 신청 프로세스를 관리하고 조율하는 오케스트레이터 에이전트"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # 기존 서비스들 활용
        self.crew_ai_service = CrewAIService()
        self.image_service = ImageProcessingService()
        self.face_comparison_service = FaceComparisonService()
        self.llm_service = LLMService()
        self.document_analysis_service = DocumentAnalysisService()
        
        # 프로세스 상태 관리
        self.process_states = {}
        
        # 메시지 큐
        self.message_queue = []
        
        # Claude 4 Sonnet LLM - Initialize before creating agents
        try:
            self.llm = LLM(
                model="bedrock/arn:aws:bedrock:us-east-1:538712951629:inference-profile/us.anthropic.claude-sonnet-4-20250514-v1:0",
                aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
                aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
                aws_region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1"),
                temperature=0.3  # Lower temperature for more consistent output
            )
            self.llm_available = True
        except Exception as e:
            logger.error(f"Failed to initialize Orchestrator LLM: {e}")
            self.llm = None
            self.llm_available = False
        
        # 에이전트 등록 (기존 기능 유지하면서 확장) - Now llm is available
        if self.llm_available:
            self.agents = {
                "customer_service": self._create_customer_service_agent(),
                "id_validator": self._create_id_validator_agent(),
                "face_verifier": self._create_face_verifier_agent(),
                "info_collector": self._create_info_collector_agent(),
                "financial_analyzer": self._create_financial_analyzer_agent(),
                "qa_agent": self._create_qa_agent()
            }
        else:
            self.agents = {}
    
    def _create_customer_service_agent(self) -> Agent:
        """고객 서비스 에이전트 - 기존 nationality/conversation agent 역할 통합"""
        return Agent(
            role="고객 상담원",
            goal="친절하고 명확한 안내로 고객의 신청을 도움",
            backstory="""당신은 10년 경력의 고객 서비스 전문가입니다.
            한국어와 중국어를 모두 구사하며, 고객의 의도를 정확히 파악합니다.
            특히 '네', '예', '응', '맞아' 같은 다양한 한국어 표현을 이해하고,
            '아니오', '아니', '중국인' 같은 표현도 정확히 구분합니다.""",
            verbose=True,
            llm=self.llm
        )
    
    def _create_id_validator_agent(self) -> Agent:
        """신분증 검증 에이전트"""
        return Agent(
            role="신분증 검증 전문가",
            goal="신분증의 진위를 확인하고 정보를 정확히 추출",
            backstory="""당신은 다양한 신분증을 검증하는 전문가입니다.
            주민등록증, 운전면허증, 여권 등의 형식을 정확히 알고 있으며,
            위조 여부를 판별할 수 있습니다.""",
            verbose=True,
            llm=self.llm
        )
    
    def _create_face_verifier_agent(self) -> Agent:
        """얼굴 인증 에이전트"""
        return Agent(
            role="얼굴 인증 전문가",
            goal="신분증 사진과 셀카를 비교하여 본인 확인",
            backstory="""당신은 얼굴 인식 기술 전문가입니다.
            사진의 품질을 평가하고, 두 얼굴의 일치 여부를 정확히 판단합니다.""",
            verbose=True,
            llm=self.llm
        )
    
    def _create_info_collector_agent(self) -> Agent:
        """정보 수집 에이전트 - 기존 validation agent 역할 확장"""
        return Agent(
            role="정보 수집 담당자",
            goal="필요한 추가 정보를 정확하게 수집",
            backstory="""당신은 고객 정보를 체계적으로 수집하는 전문가입니다.
            이메일, 주소, 전화번호 등의 형식을 검증하고,
            사용자가 '다시', '변경', '돌아가기' 같은 의도를 표현할 때 정확히 파악합니다.""",
            verbose=True,
            llm=self.llm
        )
    
    def _create_financial_analyzer_agent(self) -> Agent:
        """금융 서류 분석 에이전트"""
        return Agent(
            role="금융 서류 분석가",
            goal="제출된 금융 서류를 분석하여 자격 요건 확인",
            backstory="""당신은 은행 서류와 보험 서류를 분석하는 전문가입니다.
            잔액증명서, 거래내역서, 보험납입증명서 등을 정확히 분석합니다.""",
            verbose=True,
            llm=self.llm
        )
    
    def _create_qa_agent(self) -> Agent:
        """질문 답변 에이전트"""
        return Agent(
            role="삼성카드 신청 상담원",
            goal="신용카드 신청 관련 질문에 친절하고 정확하게 답변",
            backstory="""당신은 삼성카드 신청 전문 상담원입니다.
            신용카드 신청 과정, 필요 서류, 자격 요건, 진행 상황 등에 대해 상세히 알고 있습니다.
            항상 친절하고 도움이 되는 답변을 제공하며, 고객이 신청 과정을 쉽게 이해할 수 있도록 돕습니다.""",
            verbose=True,
            llm=self.llm
        )
    
    def process_request(self, session_id: str, user_message: str, 
                       session_data: ApplicationData, current_state: ConversationState,
                       language: str = "ko") -> Dict[str, Any]:
        """메인 프로세스 처리 - 기존 기능 유지하면서 오케스트레이션 추가"""
        
        # 프로세스 상태 초기화
        if session_id not in self.process_states:
            self.process_states[session_id] = ProcessStatus(
                current_state=current_state,
                completed_steps=[],
                pending_steps=self._get_pending_steps(current_state),
                errors=[],
                session_data={}
            )
        
        # 사용자 의도 파악 (질문, 도움 요청, 재시작 등)
        user_intent = self.detect_user_intent(user_message, current_state)
        
        # 질문인 경우 특별 처리
        if user_intent == "question":
            question_response = self.handle_user_question_with_context(
                question=user_message,
                current_state=current_state,
                session_data=session_data,
                language=language
            )
            return {
                "message": question_response,
                "next_state": current_state,  # 상태 유지
                "requires_file_upload": False
            }
        
        # 도움 요청인 경우
        elif user_intent == "help":
            help_response = self.handle_help_request(current_state, language)
            return {
                "message": help_response,
                "next_state": current_state,  # 상태 유지
                "requires_file_upload": False
            }
        
        # 재시작 요청인 경우
        elif user_intent == "restart":
            return self.handle_restart_request(language)
        
        # 현재 상태에 따라 적절한 에이전트 선택 및 작업 위임
        try:
            if current_state == ConversationState.INITIAL:
                # 웰컴페이지 - 자연어 국적 판단
                return self._handle_nationality_check(session_id, user_message, session_data, language)
            
            elif current_state == ConversationState.ID_UPLOAD:
                return self._handle_id_upload(session_id, user_message, session_data, language)
            
            elif current_state == ConversationState.FACE_AUTH:
                return self._handle_face_auth(session_id, user_message, session_data, language)
            
            elif current_state == ConversationState.PERSONAL_INFO:
                # 되돌아가기 기능
                return self._handle_personal_info(session_id, user_message, session_data, language)
            
            elif current_state == ConversationState.DOCUMENT_CHOICE:
                return self._handle_document_choice(session_id, user_message, session_data, language)
            
            elif current_state == ConversationState.BANK_DOCS:
                return self._handle_bank_docs(session_id, user_message, session_data, language)
            
            elif current_state == ConversationState.INSURANCE_DOCS:
                return self._handle_insurance_docs(session_id, user_message, session_data, language)
            
            elif current_state == ConversationState.COMPLETED:
                return self._handle_completion(session_id, user_message, session_data, language)
            
        except Exception as e:
            logger.error(f"Error in orchestrator: {e}")
            # 오류 처리
            self._log_error(session_id, str(e))
            return {
                "error": True,
                "message": "처리 중 오류가 발생했습니다." if language == "ko" else "处理过程中出现错误。"
            }
    
    def _handle_nationality_check(self, session_id: str, user_message: str, 
                                 session_data: ApplicationData, language: str) -> Dict[str, Any]:
        """국적 확인 처리"""
        
        # If LLM is not available, use crew_ai_service directly
        if not self.llm_available or not self.agents:
            return self.crew_ai_service.detect_nationality(user_message)
        
        # Customer Service Agent에게 작업 위임
        task = Task(
            description=f"""
            사용자의 메시지를 분석하여 국적을 판단하세요.
            사용자 메시지: "{user_message}"
            
            한국인을 나타내는 표현: 네, 예, 응, 맞아, 한국인, 내국인, 한국, 맞습니다, yes
            중국인/외국인을 나타내는 표현: 아니오, 아니, 중국인, 외국인, 中国人, 不是, 중국, Chinese, no
            
            판단 결과를 "내국인" 또는 "Chinese"로 반환하세요.
            """,
            expected_output="'내국인' 또는 'Chinese'",
            agent=self.agents["customer_service"]
        )
        
        # 에이전트 간 메시지 생성
        message = AgentMessage(
            from_agent="orchestrator",
            to_agent="customer_service",
            message_type=MessageType.REQUEST,
            payload={
                "task": "nationality_detection",
                "user_message": user_message,
                "session_id": session_id
            },
            timestamp=datetime.now(),
            correlation_id=str(uuid.uuid4())
        )
        
        # 메시지 큐에 추가 (추적용)
        self.message_queue.append(message)
        
        # CrewAI 실행
        crew = Crew(
            agents=[self.agents["customer_service"]],
            tasks=[task],
            process=Process.sequential,
            verbose=True
        )
        
        try:
            result = crew.kickoff()
            result_text = str(result).strip()
            
            if "내국인" in result_text:
                return {
                    "nationality": "내국인",
                    "language": "ko",
                    "next_state": ConversationState.ID_UPLOAD,  # Move to ID upload
                    "message": "국적이 확인되었습니다.",
                    "requires_file_upload": True,  # Change to True to trigger file upload UI
                    "file_upload_type": "id_card"
                }
            elif "Chinese" in result_text:
                return {
                    "nationality": "Chinese",
                    "language": "zh",
                    "next_state": ConversationState.ID_UPLOAD,  # Move to ID upload
                    "message": "国籍已确认。",
                    "requires_file_upload": True,  # Change to True to trigger file upload UI
                    "file_upload_type": "id_card"
                }
            else:
                # 명확하지 않은 경우 기존 crew_ai_service의 fallback 사용
                return self.crew_ai_service.detect_nationality(user_message)
                
        except Exception as e:
            logger.error(f"Customer service agent error: {e}")
            # 기존 fallback 로직 사용
            return self.crew_ai_service._fallback_nationality_detection(user_message)
    
    def _handle_personal_info(self, session_id: str, user_message: str,
                             session_data: ApplicationData, language: str) -> Dict[str, Any]:
        """개인정보 수집 처리 - 기존 되돌아가기 기능 유지"""
        
        # First check for navigation intent
        navigation_intent = self.crew_ai_service.detect_navigation_intent(user_message, language)
        
        if navigation_intent["intent"] == "modify_info":
            if navigation_intent["target"] == "photo":
                # User wants to retake selfie photo, go back to FACE_AUTH
                session_data.selfie_image = None
                session_data.face_match_result = None
                if language == "zh":
                    message = "请上传您的面部照片进行身份验证。"
                else:
                    message = "본인 확인을 위한 사진을 제공해주세요."
                return {
                    "message": message,
                    "next_state": ConversationState.FACE_AUTH,
                    "requires_file_upload": True,
                    "file_upload_type": "selfie"
                }
            elif navigation_intent["target"] == "id_card":
                # User wants to retake ID card photo, go back to ID_UPLOAD
                session_data.id_card_image = None
                session_data.id_card_face_image = None
                session_data.name = None
                session_data.birth_date = None
                if language == "zh":
                    message = "请上传您的身份证照片。"
                else:
                    message = "신분증을 촬영하여 업로드해주세요."
                return {
                    "message": message,
                    "next_state": ConversationState.ID_UPLOAD,
                    "requires_file_upload": True,
                    "file_upload_type": "id_card"
                }
            elif navigation_intent["target"] == "email":
                # User wants to modify email, clear it and ask again
                session_data.email = None
                if language == "zh":
                    message = "请输入您的邮箱地址。"
                else:
                    message = "이메일 주소를 입력해주세요."
                return {
                    "message": message,
                    "next_state": ConversationState.PERSONAL_INFO,
                    "requires_file_upload": False
                }
            elif navigation_intent["target"] == "address":
                # User wants to modify address, clear it and ask again
                session_data.delivery_address = None
                if language == "zh":
                    message = "请选择卡片配送地址。"
                    options = ["家", "公司"]
                else:
                    message = "카드를 어디로 배송해 드릴까요?"
                    options = ["자택", "직장"]
                return {
                    "message": message,
                    "next_state": ConversationState.PERSONAL_INFO,
                    "options": options
                }
        elif navigation_intent["intent"] == "go_back":
            # User wants to go back, clear current step data
            session_data.delivery_address = None
            session_data.email = None
            if language == "zh":
                message = "请选择卡片配送地址。"
                options = ["家", "公司"]
            else:
                message = "카드를 어디로 배송해 드릴까요?"
                options = ["자택", "직장"]
            return {
                "message": message,
                "next_state": ConversationState.PERSONAL_INFO,
                "options": options
            }
        
        # Normal flow - check what info is needed
        if not session_data.delivery_address:
            # Need delivery address
            if language == "zh":
                message = "请选择卡片配送地址。"
                options = ["家", "公司"]
            else:
                message = "카드를 어디로 배송해 드릴까요?"
                options = ["자택", "직장"]
            return {
                "message": message,
                "next_state": ConversationState.PERSONAL_INFO,
                "options": options
            }
        elif not session_data.email:
            # Import validator
            from ..utils.validators import validators
            
            # Define valid address options
            address_options_ko = ["자택", "직장"]
            address_options_zh = ["家", "公司"]
            
            # Check if user message is actually an address selection that was just processed
            is_address_selection = (
                user_message and (
                    user_message.strip() in address_options_ko or 
                    user_message.strip() in address_options_zh
                )
            )
            
            # Only validate email if user message is NOT an address selection
            if user_message and user_message.strip() and not is_address_selection:
                # User provided input, validate it
                if not validators.validate_email(user_message.strip()):
                    # Invalid email format - provide helpful guidance
                    if language == "zh":
                        message = "请输入有效的邮箱地址。\n\n正确格式示例：\n• yourname@example.com\n• user123@gmail.com\n• info@company.co.kr"
                    else:
                        message = "올바른 이메일 주소 형식이 아닙니다.\n\n올바른 형식 예시:\n• yourname@example.com\n• user123@gmail.com\n• info@company.co.kr"
                    return {
                        "message": message,
                        "next_state": ConversationState.PERSONAL_INFO,
                        "requires_file_upload": False
                    }
            else:
                # First time asking for email (including after address selection)
                if language == "zh":
                    message = "请输入您的邮箱地址。"
                else:
                    message = "이메일 주소를 입력해주세요."
            return {
                "message": message,
                "next_state": ConversationState.PERSONAL_INFO,
                "requires_file_upload": False
            }
        else:
            # All info collected, proceed to document choice
            if language == "zh":
                message = "请选择您要提交的文件类型。"
                options = ["银行文件", "保险文件"]
            else:
                message = "제출하실 서류 타입을 선택해주세요."
                options = ["은행 서류", "보험 서류"]
            return {
                "message": message,
                "next_state": ConversationState.DOCUMENT_CHOICE,
                "options": options
            }
    
    def _handle_document_choice(self, session_id: str, user_message: str,
                               session_data: ApplicationData, language: str) -> Dict[str, Any]:
        """서류 선택 처리"""
        
        # 사용자가 선택한 서류 타입 확인
        if user_message in ["은행 서류", "银行文件"]:
            session_data.document_choice = "bank"
            if language == "zh":
                message = "请选择您的主要交易银行。"
                options = ["国民银行", "友利银行", "新韩银行", "其他"]
            else:
                message = "주거래 은행을 선택해주세요."
                options = ["국민은행", "우리은행", "신한은행", "기타"]
            return {
                "message": message,
                "next_state": ConversationState.BANK_DOCS,
                "options": options
            }
        elif user_message in ["보험 서류", "保险文件"]:
            session_data.document_choice = "insurance"
            if language == "zh":
                message = "请上传您的保险缴费证明。"
            else:
                message = "보험납입증명서를 업로드해주세요."
            return {
                "message": message,
                "next_state": ConversationState.INSURANCE_DOCS,
                "requires_file_upload": True,
                "file_upload_type": "insurance_doc"
            }
        else:
            # 유효하지 않은 선택인 경우
            if language == "zh":
                message = "请选择您要提交的文件类型。"
                options = ["银行文件", "保险文件"]
            else:
                message = "제출하실 서류 타입을 선택해주세요."
                options = ["은행 서류", "보험 서류"]
            return {
                "message": message,
                "next_state": ConversationState.DOCUMENT_CHOICE,
                "options": options
            }
    
    def _get_pending_steps(self, current_state: ConversationState) -> List[str]:
        """현재 상태에서 남은 단계들 반환"""
        all_steps = [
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
            current_index = all_steps.index(current_state)
            return [step.value for step in all_steps[current_index + 1:]]
        except ValueError:
            return []
    
    def _log_error(self, session_id: str, error: str):
        """에러 로깅"""
        if session_id in self.process_states:
            self.process_states[session_id].errors.append({
                "timestamp": datetime.now().isoformat(),
                "error": error
            })
    
    def get_process_status(self, session_id: str) -> Optional[ProcessStatus]:
        """프로세스 상태 조회"""
        return self.process_states.get(session_id)
    
    def _handle_id_upload(self, session_id: str, user_message: str,
                         session_data: ApplicationData, language: str) -> Dict[str, Any]:
        """신분증 업로드 처리"""
        # Check if ID card already uploaded
        if not session_data.id_card_image:
            if language == "zh":
                message = "请上传您的身份证照片。"
            else:
                message = "신분증을 촬영하여 업로드해주세요."
            return {
                "message": message,
                "next_state": ConversationState.ID_UPLOAD,
                "requires_file_upload": True,
                "file_upload_type": "id_card"
            }
        else:
            # ID card already uploaded, proceed to face auth
            if language == "zh":
                message = "请上传您的面部照片进行身份验证。"
            else:
                message = "본인 확인을 위한 사진을 제공해주세요."
            return {
                "message": message,
                "next_state": ConversationState.FACE_AUTH,
                "requires_file_upload": True,
                "file_upload_type": "selfie"
            }
    
    def _handle_face_auth(self, session_id: str, user_message: str,
                         session_data: ApplicationData, language: str) -> Dict[str, Any]:
        """얼굴 인증 처리"""
        # Check if selfie already uploaded
        if not session_data.selfie_image:
            if language == "zh":
                message = "请上传您的面部照片进行身份验证。"
            else:
                message = "본인 확인을 위한 사진을 제공해주세요."
            return {
                "message": message,
                "next_state": ConversationState.FACE_AUTH,
                "requires_file_upload": True,
                "file_upload_type": "selfie"
            }
        else:
            # Check if face match was successful
            if session_data.face_match_result:
                # Face auth completed successfully, proceed to personal info
                if language == "zh":
                    message = "请选择卡片配送地址。"
                    options = ["家", "公司"]
                else:
                    message = "카드를 어디로 배송해 드릴까요?"
                    options = ["자택", "직장"]
                return {
                    "message": message,
                    "next_state": ConversationState.PERSONAL_INFO,
                    "options": options
                }
            else:
                # Face match failed or not yet attempted, stay in face auth
                if language == "zh":
                    message = "请上传您的面部照片进行身份验证。"
                else:
                    message = "본인 확인을 위한 사진을 제공해주세요."
                return {
                    "message": message,
                    "next_state": ConversationState.FACE_AUTH,
                    "requires_file_upload": True,
                    "file_upload_type": "selfie"
                }
    
    def _handle_bank_docs(self, session_id: str, user_message: str,
                         session_data: ApplicationData, language: str) -> Dict[str, Any]:
        """은행 서류 처리"""
        logger.info(f"_handle_bank_docs - bank_name: {session_data.bank_name}, user_message: {user_message}")
        
        if not session_data.bank_name:
            # Need to select bank
            if language == "zh":
                message = "请选择您的主要交易银行。"
                options = ["国民银行", "友利银行", "新韩银行", "其他"]
            else:
                message = "주거래 은행을 선택해주세요."
                options = ["국민은행", "우리은행", "신한은행", "기타"]
            return {
                "message": message,
                "next_state": ConversationState.BANK_DOCS,
                "options": options
            }
        elif not session_data.bank_document:
            # Check if bank was just selected (user_message is one of the bank options)
            bank_options_ko = ["국민은행", "우리은행", "신한은행", "기타"]
            bank_options_zh = ["国民银行", "友利银行", "新韩银行", "其他"]
            
            if user_message in bank_options_ko or user_message in bank_options_zh:
                # User just selected a bank, save it
                session_data.bank_name = user_message
                
                # Provide specific guidance based on selected bank
                bank_guidance = {
                    "국민은행": "KB국민은행 웹사이트/모바일 앱에서 잔액증명서를 발급받아주세요.",
                    "우리은행": "우리은행 웹사이트/모바일 앱에서 잔액증명서를 발급받아주세요.",
                    "신한은행": "신한은행 웹사이트/모바일 앱에서 잔액증명서를 발급받아주세요.",
                    "기타": "해당 은행 웹사이트/모바일 앱에서 잔액증명서를 발급받아주세요.",
                    "国民银行": "KB国民银行网站/移动应用中发放余额证明。",
                    "友利银行": "友利银行网站/移动应用中发放余额证明。",
                    "新韩银行": "新韩银行网站/移动应用中发放余额证明。",
                    "其他": "该银行网站/移动应用中发放余额证明。"
                }
                
                if language == "zh":
                    message = bank_guidance.get(user_message, "请上传您的银行证明文件。")
                else:
                    message = bank_guidance.get(user_message, "은행 서류를 업로드해주세요.")
            else:
                # Bank already selected, just remind to upload document
                if language == "zh":
                    message = "请上传您的银行余额证明文件。"
                else:
                    message = "은행 잔액증명서를 업로드해주세요."
                
            return {
                "message": message,
                "next_state": ConversationState.BANK_DOCS,
                "requires_file_upload": True,
                "file_upload_type": "bank_doc"
            }
        else:
            # Bank docs complete, check if meets criteria
            if session_data.bank_meets_criteria:
                # 은행 서류가 조건을 충족하면 완료
                application_id = f"TAP{datetime.now().strftime('%Y%m%d')}{str(uuid.uuid4())[:8].upper()}"
                if language == "zh":
                    message = f"银行文件符合要求，申请已完成。申请号：{application_id}"
                else:
                    message = f"은행 서류가 조건을 충족하여 신청이 완료되었습니다. 신청번호: {application_id}"
                return {
                    "message": message,
                    "next_state": ConversationState.COMPLETED,
                    "application_id": application_id
                }
            else:
                # 은행 서류가 조건을 충족하지 않으면 보험 서류 요청
                if language == "zh":
                    message = "银行文件不符合要求。请上传您的保险缴费证明。"
                else:
                    message = "은행 서류가 조건을 충족하지 않습니다. 보험납입증명서를 업로드해주세요."
                return {
                    "message": message,
                    "next_state": ConversationState.INSURANCE_DOCS,
                    "requires_file_upload": True,
                    "file_upload_type": "insurance_doc"
                }
    
    def _handle_insurance_docs(self, session_id: str, user_message: str,
                              session_data: ApplicationData, language: str) -> Dict[str, Any]:
        """보험 서류 처리"""
        if not session_data.insurance_document:
            # Go directly to document upload
            if language == "zh":
                message = "请上传您的保险缴费证明。"
            else:
                message = "보험납입증명서를 업로드해주세요."
            return {
                "message": message,
                "next_state": ConversationState.INSURANCE_DOCS,
                "requires_file_upload": True,
                "file_upload_type": "insurance_doc"
            }
        else:
            # Insurance docs complete, check if meets criteria
            if session_data.insurance_meets_criteria:
                # 보험 서류가 조건을 충족하면 완료
                application_id = f"TAP{datetime.now().strftime('%Y%m%d')}{str(uuid.uuid4())[:8].upper()}"
                if language == "zh":
                    message = f"保险文件符合要求，申请已完成。申请号：{application_id}"
                else:
                    message = f"보험 서류가 조건을 충족하여 신청이 완료되었습니다. 신청번호: {application_id}"
                return {
                    "message": message,
                    "next_state": ConversationState.COMPLETED,
                    "application_id": application_id
                }
            else:
                # 보험 서류도 조건을 충족하지 않는 경우
                if session_data.document_choice == "insurance":
                    # 보험 서류를 먼저 선택한 경우 은행 서류 요청
                    if language == "zh":
                        message = "保险文件不符合要求。请选择您的主要交易银行以提交银行文件。"
                        options = ["国民银行", "友利银行", "新韩银行", "其他"]
                    else:
                        message = "보험 서류가 조건을 충족하지 않습니다. 은행 서류를 제출해주세요. 주거래 은행을 선택해주세요."
                        options = ["국민은행", "우리은행", "신한은행", "기타"]
                    return {
                        "message": message,
                        "next_state": ConversationState.BANK_DOCS,
                        "options": options
                    }
                else:
                    # 두 서류 모두 조건을 충족하지 않는 경우
                    application_id = f"TAP{datetime.now().strftime('%Y%m%d')}{str(uuid.uuid4())[:8].upper()}"
                    if language == "zh":
                        message = f"虽然文件不符合所有要求，但申请已完成。申请号：{application_id}"
                    else:
                        message = f"서류가 모든 조건을 충족하지는 않지만 신청이 완료되었습니다. 신청번호: {application_id}"
                    return {
                        "message": message,
                        "next_state": ConversationState.COMPLETED,
                        "application_id": application_id
                    }
    
    def _handle_completion(self, session_id: str, user_message: str,
                          session_data: ApplicationData, language: str) -> Dict[str, Any]:
        """완료 처리"""
        application_id = f"TAP{datetime.now().strftime('%Y%m%d')}{str(uuid.uuid4())[:8].upper()}"
        return {
            "next_state": ConversationState.COMPLETED,
            "application_id": application_id,
            "message": f"신청이 완료되었습니다. 신청번호: {application_id}" if language == "ko" else f"申请已完成。申请号：{application_id}"
        }
    
    def analyze_bank_document_with_agent(self, file_contents: bytes, filename: str, language: str = "ko") -> Dict[str, Any]:
        """Financial Analyzer Agent를 사용하여 은행 서류 분석"""
        if not self.llm_available or not self.agents:
            # Fallback to document analysis service
            return {"use_fallback": True}
        
        try:
            # Base64 encode the image
            import base64
            base64_image = base64.b64encode(file_contents).decode('utf-8')
            
            # 한국 시간대 설정
            import pytz
            korean_tz = pytz.timezone('Asia/Seoul')
            current_time = datetime.now(korean_tz)
            
            # Create task for Financial Analyzer Agent
            task = Task(
                description=f"""
                당신은 금융 문서 분석 전문가입니다. 
                
                현재 날짜: {current_time.strftime('%Y년 %m월 %d일')}
                
                업로드된 문서(잔액증명서 또는 거래내역서)를 정확히 분석하여 다음 정보를 추출해주세요:
                
                ## 필수 추출 정보:
                1. **현재 잔액**: 증명서에 표시된 정확한 잔액 금액 (숫자만, 쉼표 제거)
                2. **은행명**: 증명서를 발행한 은행 이름
                3. **계좌번호**: 표시된 계좌번호 (마스킹 처리되어 있을 수 있음)
                4. **예금주명**: 계좌 소유자 이름
                5. **발급일**: 증명서 발급 날짜 (YYYY-MM-DD 형식)
                6. **1금융권 여부**: 해당 은행이 1금융권인지 판단
                7. **법적 제한사항**: 질권, 압류, 지급정지, 가압류 사실 유무 (반드시 확인)
                
                ## 검증 기준:
                - 현재 잔액이 500,000원 이상인지 확인
                - 발급일이 오늘 날짜({current_time.strftime('%Y년 %m월 %d일')}) 기준으로 5일 이내인지 확인
                - 1금융권 은행인지 확인
                - 질권, 압류, 지급정지, 가압류가 없는지 확인 (이러한 제한사항이 있으면 카드 발급 불가)
                
                ## 응답 형식:
                간결하고 명확하게 다음과 같이 응답하세요:
                
                [문서 종류] 분석을 완료했습니다.
                
                은행명: [은행명]
                예금주: [예금주명]
                잔액: [금액]원
                발급일: [날짜]
                법적 제한사항: 질권 설정, 압류, 지급정지, 가압류 사실 없음 (또는 해당사항이 있는 경우 구체적으로 명시)
                
                검증 결과: 
                - 잔액 요건: [충족/미충족] (500,000원 이상)
                - 발급일 요건: [충족/미충족] (5일 이내)
                - 법적 제한사항: [없음/있음]
                - 1금융권 여부: [해당/미해당]
                
                종합 결과: [모든 요건을 충족합니다 / 일부 요건이 충족되지 않습니다]
                
                절대 별표나 굵은 글씨를 사용하지 마세요.
                중요: 잔액증명서와 거래내역서는 모두 카드 발급을 위한 유효한 서류입니다.
                
                ## 법적 제한사항 확인 방법:
                - 잔액증명서에 "질권설정", "압류", "지급정지", "가압류" 등의 문구가 있는지 확인
                - 특별한 제한사항 표시 란이 있는지 확인
                - 계좌 상태나 비고란에 제한사항이 기재되어 있는지 확인
                - 이러한 표시가 없으면 "법적 제한사항: 질권 설정, 압류, 지급정지, 가압류 사실 없음"으로 표시
                
                파일명: {filename}
                이미지 데이터: {base64_image[:100]}... (이미지 첨부됨)
                """,
                expected_output="은행 서류 분석 결과",
                agent=self.agents["financial_analyzer"]
            )
            
            # Create crew and execute
            crew = Crew(
                agents=[self.agents["financial_analyzer"]],
                tasks=[task],
                process=Process.sequential,
                verbose=True
            )
            
            result = crew.kickoff()
            analysis_text = str(result).strip()
            
            # Parse the analysis result
            analysis_result = self.document_analysis_service.parse_analysis_result(analysis_text)
            
            # Check if parsing was successful
            if not analysis_result.get('bank_name') or not analysis_result.get('account_holder'):
                logger.warning(f"Agent parsing failed, missing essential fields: {analysis_result}")
                return {"use_fallback": True}
            
            return {
                "analysis_text": analysis_text,
                "analysis_result": analysis_result,
                "use_fallback": False
            }
            
        except Exception as e:
            logger.error(f"Financial Analyzer Agent error: {e}")
            return {"use_fallback": True, "error": str(e)}
    
    def analyze_id_card_with_agent(self, file_contents: bytes, language: str = "ko") -> Dict[str, Any]:
        """ID Validator Agent를 사용하여 신분증 분석"""
        if not self.llm_available or not self.agents:
            # Fallback to image service
            return {"use_fallback": True}
        
        try:
            # Base64 encode the image
            import base64
            base64_image = base64.b64encode(file_contents).decode('utf-8')
            
            # Create task for ID Validator Agent
            task = Task(
                description=f"""
                업로드된 신분증 이미지를 분석하여 정보를 추출하세요.
                
                ## 중요 지침:
                - 신분증에 실제로 표시된 정보를 정확히 읽어주세요
                - 플레이스홀더나 대괄호를 사용하지 마세요
                - 예: "[성명]"이 아니라 "홍길동", "[YYMMDD]"가 아니라 "900315"
                
                ## 추출할 정보:
                1. 이름: 신분증에 표시된 실제 이름 (예: 홍길동, 김철수)
                2. 생년월일: 주민등록번호 앞 6자리 (예: 900315, 050217)
                3. 신분증 종류: 주민등록증/운전면허증/여권 중 하나
                
                ## 응답 예시:
                신분증 종류: 주민등록증
                이름: 홍길동
                생년월일: 900315
                주민등록번호 앞자리: 900315
                얼굴 사진: 있음
                
                이미지에서 읽은 실제 정보만 작성하세요. 대괄호나 플레이스홀더를 사용하지 마세요.
                
                이미지 데이터: {base64_image[:100]}... (이미지 첨부됨)
                """,
                expected_output="신분증 정보 추출 결과",
                agent=self.agents["id_validator"]
            )
            
            # Create crew and execute
            crew = Crew(
                agents=[self.agents["id_validator"]],
                tasks=[task],
                process=Process.sequential,
                verbose=True
            )
            
            result = crew.kickoff()
            result_text = str(result).strip()
            
            # Parse the result
            id_info = {
                "name": None,
                "birth_date": None,
                "id_type": None
            }
            
            lines = result_text.split('\n')
            for line in lines:
                if '이름:' in line:
                    name = line.split('이름:')[1].strip()
                    # Filter out placeholders
                    if name and not name.startswith('[') and name != '성명':
                        id_info['name'] = name
                elif '생년월일:' in line or '주민등록번호 앞자리:' in line:
                    if '생년월일:' in line:
                        birth_date = line.split('생년월일:')[1].strip()
                    else:
                        birth_date = line.split('주민등록번호 앞자리:')[1].strip()
                    # Extract only 6 digits
                    import re
                    match = re.search(r'(\d{6})', birth_date)
                    if match and match.group(1) != '000000':
                        id_info['birth_date'] = match.group(1)
                elif '신분증 종류:' in line:
                    id_type = line.split('신분증 종류:')[1].strip()
                    if id_type and not id_type.startswith('['):
                        id_info['id_type'] = id_type
            
            return {
                "id_info": id_info,
                "use_fallback": False
            }
            
        except Exception as e:
            logger.error(f"ID Validator Agent error: {e}")
            return {"use_fallback": True, "error": str(e)}
    
    def get_system_introduction(self, language: str = "ko") -> str:
        """시스템 소개 메시지"""
        if language == "zh":
            return """🏦 欢迎使用三星信用卡申请 AI 助手！

我将帮助您完成信用卡申请。整个流程包括以下步骤：
1️⃣ 身份证上传 → 2️⃣ 本人确认 → 3️⃣ 个人信息录入 → 4️⃣ 文件选择 → 5️⃣ 文件提交

随时可以向我提问或寻求帮助！

现在开始申请流程吧！"""
        else:
            return """안녕하세요! 삼성카드 신청 AI 어시스턴트입니다.

신용카드 신청을 도와드리겠습니다. 전체 과정은 다음과 같습니다:
1️⃣ 신분증 업로드 → 2️⃣ 본인 확인 → 3️⃣ 개인정보 입력 → 4️⃣ 서류 선택 → 5️⃣ 서류 제출 

궁금한 점이 있으시면 언제든지 질문해 주세요!

이제 신청 과정을 시작해보겠습니다!"""
    
    def get_step_guidance(self, current_state: ConversationState, language: str = "ko") -> str:
        """단계별 상세 안내 메시지"""
        guidance = {
            ConversationState.INITIAL: {
                "ko": """신용카드 신청을 위해 국적을 확인해야 합니다.
- 한국인이시면 '네', '예', '맞습니다' 등으로 답해주세요
- 중국인이시면 '아니오', '중국인' 등으로 답해주세요""",
                "zh": """为了申请信用卡，需要确认您的国籍。
- 如果您是韩国人，请回答'是'、'对'、'没错'等
- 如果您是中国人，请回答'不是'、'中国人'等"""
            },
            ConversationState.ID_UPLOAD: {
                "ko": """신분증을 촬영하여 업로드해주세요.

📸 촬영 가이드:
• 전체가 선명하게 나오도록 촬영해 주세요.
• 그림자나 빛 반사 없이 촬영해 주세요.
• 이름과 생년월일이 명확히 보여야 합니다.""",
                "zh": """请拍摄并上传您的身份证。

拍摄指南:
- 可使用居民身份证、驾驶证、护照
- 请确保整体清晰可见
- 避免阴影或光线反射
- 姓名和出生日期必须清晰可见"""
            },
            ConversationState.FACE_AUTH: {
                "ko": """신분증과 일치하는지 확인하기 위해 셀카를 촬영해주세요.

촬영 가이드:
- 정면을 바라보고 촬영
- 충분한 조명 확보
- 마스크나 선글라스 착용 금지
- 신분증 사진과 유사한 각도

""",
                "zh": """ 第3步：本人确认

为了确认与身份证是否一致，请拍摄自拍照。

拍摄指南:
- 正面朝向镜头拍摄
- 确保充足的光线
- 禁止佩戴口罩或墨镜
- 与身份证照片相似的角度

"""
            },
            ConversationState.PERSONAL_INFO: {
                "ko": """카드 발급 및 배송을 위한 정보를 입력해주세요.

필요한 정보:
- 카드 배송지 (자택 또는 직장)
- 이메일 주소 (카드 발급 알림용)""",
                "zh": """请输入卡片发行和配送所需的信息。

所需信息:
- 卡片配送地址（家庭或公司）
- 邮箱地址（用于卡片发行通知）"""
            },
            ConversationState.DOCUMENT_CHOICE: {
                "ko": """선택 가능한 서류:
- 은행 서류: 잔액증명서 또는 거래내역서
- 보험 서류: 보험납입증명서

두 서류 중 하나를 선택하여 제출하시면 됩니다.

""",
                "zh": """ 第5步：文件选择

请选择要提交的文件以满足卡片发行条件。

可选文件:
- 银行文件：余额证明或交易明细
- 保险文件：保险缴费证明

您可以选择提交其中一种文件。

"""
            },
            ConversationState.BANK_DOCS: {
                "ko": """필요한 서류:
- 잔액증명서 또는 거래내역서
- 발급일이 5일 이내인 최신 서류
- 잔액 500,000원 이상
- 1금융권 은행 발급 서류

발급 방법: 해당 은행 모바일 앱 또는 인터넷뱅킹""",
                "zh": """请提交用于信用评估的银行资料。

所需资料:
- 余额证明书或交易明细
- 发行日期在5天以内的最新资料
- 余额50万韩元以上
- 第一金融圈银行发行资料

发行方法: 相关银行手机应用或网上银行

"""
            },
            ConversationState.INSURANCE_DOCS: {
                "ko": """보험 서류

카드 발급 충족 평가를 위해 보험납입증명서를 제출해주세요.

필요한 서류:
- 보험납입증명서 (최근 3개월 이내)
- 보험사 앱이나 홈페이지에서 발급 가능
- 명확한 사진으로 업로드

""",
                "zh": """ 第5步：保险资料

最后一步！请提交保险缴费证明。

所需资料:
- 保险缴费证明（最近3个月内）
- 可在保险公司应用或官网发行
- 请上传清晰的照片

"""
            },
            ConversationState.COMPLETED: {
                "ko": """ 신청 완료!

신용카드 신청이 성공적으로 완료되었습니다.

다음 단계:
- 심사 진행 (1-3일 소요)
- 카드 발급 및 배송 (5-7일 소요)

문의사항이 있으시면 언제든지 말씀해 주세요!""",
                "zh": """申请完成!

信用卡申请已成功完成。

续步骤:
- 进行审核（需要1-3天）
- 卡片发行和配送（需要5-7天）

*如有疑*，请随时咨询！"""
            }
        }
        return guidance.get(current_state, {}).get(language, "")
    
    def get_progress_indicator(self, current_state: ConversationState) -> str:
        """진행 상황 표시"""
        progress_map = {
            ConversationState.INITIAL: ("1/7", "국적 확인"),
            ConversationState.ID_UPLOAD: ("2/7", "신분증 업로드"),
            ConversationState.FACE_AUTH: ("3/7", "본인 확인"),
            ConversationState.PERSONAL_INFO: ("4/7", "개인정보 입력"),
            ConversationState.DOCUMENT_CHOICE: ("5/7", "서류 선택"),
            ConversationState.BANK_DOCS: ("6/7", "은행 서류"),
            ConversationState.INSURANCE_DOCS: ("6/7", "보험 서류"),
            ConversationState.COMPLETED: ("완료", "신청 완료")
        }
        
        step, description = progress_map.get(current_state, ("", ""))
        return f"📍 **[{step}] {description}**"
    
    def detect_user_intent(self, message: str, current_state: ConversationState) -> str:
        """사용자 의도 파악"""
        message_lower = message.lower()
        
        # 파일 재업로드 의도 - 우선순위 높음
        reupload_keywords = ["다시 올릴", "다시 업로드", "재업로드", "다시 제출", "다시 첨부", "다시 보낼", "重新上传", "再次上传"]
        if any(keyword in message_lower for keyword in reupload_keywords):
            return "reupload"
        
        # 수정/변경 의도
        modify_keywords = ["변경", "수정", "바꾸", "고치", "修改", "更改"]
        if any(keyword in message_lower for keyword in modify_keywords):
            return "modify"
        
        # 질문 의도
        question_keywords = ["뭐", "무엇", "어떻게", "왜", "언제", "어디서", "얼마", "몇", "?", "？", "什么", "怎么", "为什么", "多少"]
        if any(keyword in message_lower for keyword in question_keywords):
            return "question"
        
        # 도움 요청
        help_keywords = ["도움", "모르겠", "어려워", "힘들어", "복잡해", "도와줘", "도와주세요", "帮助", "不知道", "困难"]
        if any(keyword in message_lower for keyword in help_keywords):
            return "help"
        
        # 진행 의도
        proceed_keywords = ["다음", "진행", "계속", "넘어가", "이어서", "继续", "下一步", "进行"]
        if any(keyword in message_lower for keyword in proceed_keywords):
            return "proceed"
        
        # 재시작/처음부터 - "다시"를 단독으로 쓸 때만 재시작으로 판단
        restart_keywords = ["처음부터", "재시작", "reset", "restart", "重新开始", "重来"]
        if any(keyword in message_lower for keyword in restart_keywords) or message_lower.strip() == "다시":
            return "restart"
        
        return "normal"
    
    def handle_user_question(self, question: str, current_state: ConversationState, language: str = "ko") -> str:
        """사용자 질문 처리"""
        if not self.llm_available or not self.agents:
            return "죄송합니다. 현재 질문 답변 기능을 사용할 수 없습니다."
        
        try:
            # 현재 단계 정보
            progress = self.get_progress_indicator(current_state)
            
            task = Task(
                description=f"""
                사용자가 신용카드 신청 과정에서 다음 질문을 했습니다:
                "{question}"
                
                현재 진행 상황: {progress}
                현재 단계: {current_state.value}
                언어: {language}
                
                다음 가이드라인을 따라 답변해주세요:
                
                1. 친절하고 이해하기 쉽게 답변
                2. 현재 단계와 관련된 구체적인 도움 제공
                3. 필요시 다음 단계에 대한 안내 포함
                4. 신용카드 신청 과정, 필요 서류, 자격 요건 등에 대한 정확한 정보 제공
                5. 사용자의 불안감이나 어려움을 이해하고 격려하는 톤 사용
                
                답변은 {language} 언어로 해주세요.
                """,
                expected_output="친절하고 도움이 되는 답변",
                agent=self.agents["qa_agent"]
            )
            
            crew = Crew(
                agents=[self.agents["qa_agent"]],
                tasks=[task],
                process=Process.sequential,
                verbose=True
            )
            
            result = crew.kickoff()
            return str(result).strip()
            
        except Exception as e:
            logger.error(f"QA Agent error: {e}")
            return "죄송합니다. 답변 처리 중 오류가 발생했습니다. 다시 시도해주세요."
    
    def handle_user_question_with_context(self, question: str, current_state: ConversationState, 
                                         session_data: ApplicationData, language: str = "ko") -> str:
        """컨텍스트를 포함한 사용자 질문 처리"""
        if not self.llm_available or not self.agents:
            return "죄송합니다. 현재 질문 답변 기능을 사용할 수 없습니다."
        
        try:
            # 현재 단계 정보
            progress = self.get_progress_indicator(current_state)
            
            # 세션 데이터에서 컨텍스트 구성
            context = self._build_context_from_session(session_data)
            
            task = Task(
                description=f"""
                사용자가 신용카드 신청 과정에서 다음 질문을 했습니다:
                "{question}"
                
                현재 진행 상황: {progress}
                현재 단계: {current_state.value}
                언어: {language}
                
                이전 처리 내용 및 분석 결과:
                {context}
                
                다음 가이드라인을 따라 답변해주세요:
                
                1. 질문이 현재 단계가 아닌 이전 단계에 대한 것일 수 있으니 주의깊게 분석
                2. 제공된 컨텍스트를 활용하여 정확한 답변 제공
                3. 특히 "왜", "이유", "충족" 등의 키워드가 있으면 이전 분석 결과를 참고
                4. 친절하고 이해하기 쉽게 답변
                5. 필요시 다음 단계에 대한 안내 포함
                
                답변은 {language} 언어로 해주세요.
                """,
                expected_output="컨텍스트를 정확히 반영한 답변",
                agent=self.agents["qa_agent"]
            )
            
            crew = Crew(
                agents=[self.agents["qa_agent"]],
                tasks=[task],
                process=Process.sequential,
                verbose=True
            )
            
            result = crew.kickoff()
            return str(result).strip()
            
        except Exception as e:
            logger.error(f"QA Agent with context error: {e}")
            return "죄송합니다. 답변 처리 중 오류가 발생했습니다. 다시 시도해주세요."
    
    def _build_context_from_session(self, session_data: ApplicationData) -> str:
        """세션 데이터에서 컨텍스트 구성"""
        context_parts = []
        
        # 사용자 기본 정보
        if session_data.user_type:
            context_parts.append(f"사용자 유형: {session_data.user_type}")
        if session_data.name:
            context_parts.append(f"이름: {session_data.name}")
        
        # 은행 서류 분석 결과
        if session_data.bank_analysis:
            context_parts.append("\n[은행 서류 분석 결과]")
            analysis = session_data.bank_analysis
            if isinstance(analysis, dict):
                for key, value in analysis.items():
                    context_parts.append(f"- {key}: {value}")
            else:
                context_parts.append(str(analysis))
            
            if session_data.bank_meets_criteria is not None:
                context_parts.append(f"은행 서류 충족 여부: {'충족' if session_data.bank_meets_criteria else '미충족'}")
        
        # 보험 서류 분석 결과
        if session_data.insurance_analysis:
            context_parts.append("\n[보험 서류 분석 결과]")
            analysis = session_data.insurance_analysis
            if isinstance(analysis, dict):
                for key, value in analysis.items():
                    context_parts.append(f"- {key}: {value}")
            else:
                context_parts.append(str(analysis))
            
            if session_data.insurance_meets_criteria is not None:
                context_parts.append(f"보험 서류 충족 여부: {'충족' if session_data.insurance_meets_criteria else '미충족'}")
        
        # 서류 선택 정보
        if session_data.document_choice:
            context_parts.append(f"\n선택한 서류 유형: {session_data.document_choice}")
        
        return "\n".join(context_parts) if context_parts else "이전 처리 내용 없음"
    
    def handle_help_request(self, current_state: ConversationState, language: str = "ko") -> str:
        """도움 요청 처리"""
        help_messages = {
            ConversationState.INITIAL: {
                "ko": """🤝 **도움말 - 국적 확인**

걱정하지 마세요! 간단한 질문입니다.

**어떻게 답하면 되나요?**
- 한국인이시면: '네', '예', '맞습니다', '한국인' 등
- 중국인이시면: '아니오', '중국인', '아니' 등

**왜 국적을 확인하나요?**
- 신용카드 발급 조건이 국적에 따라 다르기 때문입니다
- 한국인과 외국인의 신청 절차가 약간 다릅니다

천천히 답해주시면 됩니다!""",
                "zh": """帮助 - 国籍确认

不用担心！这是一个简单的问题。

**如何回答？**
- 如果您是韩国人：'是'、'对'、'没错'、'韩国人'等
- 如果您是中国人：'不是'、'中国人'、'不对'等

**为什么要确认国籍？**
- 因为信用卡发行条件根据国籍而不同
- 韩国人和外国人的申请流程略有不同

请慢慢回答就可以了！"""
            },
            ConversationState.ID_UPLOAD: {
                "ko": """도움말 - 신분증 업로드

신분증 촬영이 어려우시다면 이렇게 해보세요:

**📸 촬영 팁**:
1. 충분한 조명 확보 (자연광이 좋음)
2. 신분증을 평평한 곳에 놓기
3. 카메라와 신분증 평행하게 맞추기
4. 전체가 화면에 들어오도록 촬영
5. 흔들리지 않게 주의

**🔍 확인사항**:
- 이름과 생년월일이 선명하게 보이는지 확인
- 그림자나 빛 반사가 없는지 확인

**💡 자주 묻는 질문**:
- Q: 어떤 신분증을 써야 하나요?
- A: 주민등록증, 운전면허증, 여권 모두 가능합니다

천천히 시도해보세요!""",
                "zh": """帮助 - 身份证上传

如果拍摄身份证有困难，请这样尝试：

**📸 拍摄技巧**:
1. 确保充足的光线（自然光最好）
2. 将身份证放在平坦的地方
3. 相机与身份证保持平行
4. 确保整体都在屏幕内
5. 注意不要晃动

**🔍 确认事项**:
- 确认姓名和出生日期清晰可见
- 确认没有阴影或光线反射

**💡 常见问题**:
- Q: 应该使用什么身份证？
- A: 居民身份证、驾驶证、护照都可以

请慢慢尝试!"""
            }
        }
        
        return help_messages.get(current_state, {}).get(language, "도움을 요청해주셔서 감사합니다. 구체적으로 어떤 부분이 어려우신지 알려주세요!")
    
    def handle_restart_request(self, language: str = "ko") -> Dict[str, Any]:
        """재시작 요청 처리"""
        if language == "zh":
            message = """🔄 **重新开始申请**

好的，我们重新开始申请流程。

请告诉我您是韩国人吗？"""
        else:
            message = """신청 과정 재시작
        
신청 과정을 처음부터 다시 시작하겠습니다.

한국인이신가요?"""
        
        return {
            "message": message,
            "next_state": ConversationState.INITIAL,
            "restart": True
        }
