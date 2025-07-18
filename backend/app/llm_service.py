from typing import Optional, Dict, List
from langchain_aws import ChatBedrock
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
import json
import os
from app.models import ConversationState, ApplicationData


class LLMService:
    def __init__(self):
        # AWS Bedrock Claude 3.7 Sonnet configuration
        try:
            # Use Claude 3.7 Sonnet with inference profile
            self.llm = ChatBedrock(
                model_id="arn:aws:bedrock:us-east-1:538712951629:inference-profile/us.anthropic.claude-sonnet-4-20250514-v1:0",
                model_kwargs={
                    "temperature": 0.7,
                    "max_tokens": 1000,
                },
                region_name=os.getenv("AWS_REGION", "us-east-1")
            )
            self.use_llm = True
        except Exception as e:
            print(f"Warning: Could not initialize AWS Bedrock: {str(e)}")
            print("Falling back to hardcoded responses")
            self.llm = None
            self.use_llm = False
        
        self.system_prompt_ko = """당신은 TapTapO 카드 신청을 도와주는 친절한 AI 상담사입니다.
사용자가 카드 신청 프로세스를 쉽게 진행할 수 있도록 안내해주세요.

현재 단계: {current_state}
사용자 정보: {user_info}

응답 지침:
1. 친근하고 전문적인 톤으로 대화하세요
2. 각 단계에서 필요한 정보를 명확히 안내하세요
3. 사용자가 이해하기 쉽도록 간단명료하게 설명하세요
4. 필요한 경우 추가 도움을 제공하세요
"""

        self.system_prompt_zh = """您是帮助申请TapTapO卡片的友好AI顾问。
请引导用户轻松完成卡片申请流程。

当前步骤：{current_state}
用户信息：{user_info}

回复指南：
1. 使用友好专业的语气对话
2. 清楚地指导每个步骤所需的信息
3. 用简单明了的方式解释，让用户容易理解
4. 必要时提供额外帮助
"""

    def get_response(
        self, 
        user_message: str, 
        session_data: ApplicationData,
        conversation_state: ConversationState,
        language: str = "ko"
    ) -> str:
        """Get AI response based on current state and user message"""
        
        # Select appropriate system prompt
        system_prompt = self.system_prompt_zh if language == "zh" else self.system_prompt_ko
        
        # Format system prompt with current state
        formatted_system_prompt = system_prompt.format(
            current_state=conversation_state.value,
            user_info=json.dumps({
                "user_type": session_data.user_type,
                "name": session_data.name,
                "has_id_card": bool(session_data.id_card_image),
                "birth_date": session_data.birth_date,
                "has_selfie": bool(session_data.selfie_image),
                "face_matched": session_data.face_match_result,
                "delivery_address": session_data.delivery_address,
                "email": session_data.email,
                "bank_name": session_data.bank_name,
                "has_bank_doc": bool(session_data.bank_document),
                "insurance_company": session_data.insurance_company,
                "has_insurance_doc": bool(session_data.insurance_document),
            }, ensure_ascii=False)
        )
        
        # Handle empty messages
        if not user_message or user_message.strip() == "":
            user_message = "Continue" if language == "en" else "계속"
        
        # Create messages
        messages = [
            SystemMessage(content=formatted_system_prompt),
            HumanMessage(content=user_message)
        ]
        
        # Get response from LLM
        if self.use_llm:
            try:
                response = self.llm.invoke(messages)
                return response.content
            except Exception as e:
                # Fallback to hardcoded response if LLM fails
                print(f"LLM Error: {str(e)}")
                return self._get_fallback_response(conversation_state, language)
        else:
            return self._get_fallback_response(conversation_state, language)
    
    def _get_fallback_response(self, state: ConversationState, language: str) -> str:
        """Fallback responses if LLM fails"""
        fallback_responses_ko = {
            ConversationState.INITIAL: "안녕하세요! TapTapO 카드 신청을 도와드리겠습니다. 한국인이신가요, 아니면 중국인이신가요?",
            ConversationState.ID_UPLOAD: "신분증을 촬영하여 업로드해주세요.",
            ConversationState.FACE_AUTH: "얼굴 인증을 위해 셀피를 찍어주세요.",
            ConversationState.PERSONAL_INFO: "배송 주소를 선택해주세요.",
            ConversationState.BANK_DOCS: "은행을 선택해주세요.",
            ConversationState.INSURANCE_DOCS: "보험사를 선택해주세요.",
            ConversationState.COMPLETED: "카드 신청이 완료되었습니다!"
        }
        
        fallback_responses_zh = {
            ConversationState.INITIAL: "您好！我来帮助您申请TapTapO卡。您是韩国人还是中国人？",
            ConversationState.ID_UPLOAD: "请上传您的身份证照片。",
            ConversationState.FACE_AUTH: "请拍摄自拍照进行面部认证。",
            ConversationState.PERSONAL_INFO: "请选择配送地址。",
            ConversationState.BANK_DOCS: "请选择银行。",
            ConversationState.INSURANCE_DOCS: "请选择保险公司。",
            ConversationState.COMPLETED: "卡片申请已完成！"
        }
        
        fallback_responses = fallback_responses_zh if language == "zh" else fallback_responses_ko
        return fallback_responses.get(state, "처리 중 오류가 발생했습니다.")