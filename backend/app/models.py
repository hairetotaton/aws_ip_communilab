from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"

class ConversationState(str, Enum):
    INITIAL = "initial"  # 0단계: 첫 화면
    ID_UPLOAD = "id_upload"  # 1단계: 신분증 업로드
    FACE_AUTH = "face_auth"  # 2단계: 얼굴 인증
    PERSONAL_INFO = "personal_info"  # 3단계: 개인 정보 입력
    DOCUMENT_CHOICE = "document_choice"  # 4단계: 서류 선택 (은행/보험)
    BANK_DOCS = "bank_docs"  # 5단계: 은행 서류 업로드
    INSURANCE_DOCS = "insurance_docs"  # 5단계: 보험 서류 업로드
    COMPLETED = "completed"  # 신청 완료

class Message(BaseModel):
    role: MessageRole
    content: str = Field(..., min_length=1, max_length=5000)
    timestamp: datetime = Field(default_factory=datetime.now)
    conversation_state: Optional[ConversationState] = None
    requires_file_upload: Optional[bool] = False
    file_upload_type: Optional[str] = None
    options: Optional[List[str]] = None

class ChatRequest(BaseModel):
    message: str = Field(..., max_length=1000)
    session_id: str = Field(..., pattern=r'^session_[a-zA-Z0-9_]+$')
    current_state: Optional[ConversationState] = None

    @validator('message')
    def validate_message(cls, v):
        if v and len(v.strip()) == 0:
            raise ValueError('Message cannot be empty or whitespace only')
        return v.strip()

class ChatResponse(BaseModel):
    message: str
    next_state: ConversationState
    options: Optional[List[str]] = None
    requires_file_upload: Optional[bool] = False
    file_upload_type: Optional[str] = None  # id_card, selfie, bank_doc, insurance_doc

class ApplicationData(BaseModel):
    user_type: Optional[str] = Field(None, max_length=50)  # 내국인/Chinese
    language: Optional[str] = Field(None, max_length=10)  # ko/zh
    name: Optional[str] = Field(None, max_length=100)
    birth_date: Optional[str] = Field(None, max_length=20)  # YYMMDD format
    id_card_image: Optional[str] = Field(None, max_length=5000000)  # Base64 or URL (5MB limit)
    id_card_face_image: Optional[str] = Field(None, max_length=5000000)  # 신분증에서 추출한 얼굴
    selfie_image: Optional[str] = Field(None, max_length=5000000)  # 셀피 이미지
    face_match_result: Optional[bool] = None
    delivery_address: Optional[str] = Field(None, max_length=50)  # 자택/직장
    email: Optional[str] = Field(None, max_length=200)
    document_choice: Optional[str] = Field(None, max_length=20)  # bank/insurance
    bank_name: Optional[str] = Field(None, max_length=100)
    bank_document: Optional[str] = Field(None, max_length=5000000)
    bank_document_image: Optional[str] = Field(None, max_length=5000000)  # PDF 변환 이미지
    bank_analysis: Optional[Dict] = None  # Store bank document analysis result
    bank_meets_criteria: Optional[bool] = None  # 은행 서류 조건 충족 여부
    insurance_company: Optional[str] = Field(None, max_length=100)
    insurance_document: Optional[str] = Field(None, max_length=5000000)
    insurance_document_image: Optional[str] = Field(None, max_length=5000000)  # PDF 변환 이미지
    insurance_analysis: Optional[Dict] = None  # Store insurance document analysis result
    insurance_meets_criteria: Optional[bool] = None  # 보험 서류 조건 충족 여부
    application_id: Optional[str] = Field(None, max_length=100)
    intro_shown: Optional[bool] = False  # 시스템 소개 메시지 표시 여부

    @validator('name')
    def validate_name(cls, v):
        if v and not v.strip():
            raise ValueError('Name cannot be empty')
        return v.strip() if v else v
    
    @validator('email')
    def validate_email(cls, v):
        if v and '@' not in v:
            raise ValueError('Invalid email format')
        return v

class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)