import logging
from typing import Dict, Any, Optional
from crewai import Agent, Task, Crew, Process
from crewai.llm import LLM
from app.models import ConversationState, ApplicationData
import os
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

logger = logging.getLogger(__name__)

class CrewAIService:
    def __init__(self):
        """Initialize the CrewAI service with agents for natural language understanding."""
        self.logger = logging.getLogger(__name__)
        
        # Initialize session memory for each session
        self.session_memory = {}
        
        # Initialize Claude LLM for crew agents using AWS Bedrock
        # Use Claude 4 Sonnet ARN for all CrewAI agents
        try:
            self.llm = LLM(
                model="bedrock/arn:aws:bedrock:us-east-1:538712951629:inference-profile/us.anthropic.claude-sonnet-4-20250514-v1:0",
                aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
                aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
                aws_region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1"),
                temperature=0.7
            )
            self.llm_available = True
        except Exception as e:
            logger.error(f"Failed to initialize CrewAI LLM: {e}")
            self.llm = None
            self.llm_available = False
        
        # Initialize agents only if LLM is available
        if self.llm_available:
            try:
                self.nationality_agent = self._create_nationality_agent()
                self.conversation_agent = self._create_conversation_agent()
                self.validation_agent = self._create_validation_agent()
            except Exception as e:
                logger.error(f"Failed to initialize CrewAI agents: {e}")
                self.llm_available = False
        
    def _create_nationality_agent(self) -> Agent:
        """Create agent specialized in nationality detection from Korean responses."""
        return Agent(
            role="Nationality Classification Specialist",
            goal="Determine if a user is Korean or Chinese based on their natural language response",
            backstory="""You are an expert in Korean and Chinese language patterns. 
            You can detect nationality from various informal responses including:
            - Korean affirmative: 네, 예, 응, 맞아, 한국인, 내국인, 한국, 맞습니다
            - Chinese/Foreign: 아니오, 아니, 중국인, 외국인, 中国人, 不是, 中国, Chinese
            You understand context and can handle typos and informal speech.""",
            verbose=True,
            llm=self.llm
        )
    
    def _create_conversation_agent(self) -> Agent:
        """Create agent for general conversation handling."""
        return Agent(
            role="Conversation Handler",
            goal="Generate appropriate responses for credit card application process",
            backstory="""You are a helpful assistant for TapTapO credit card applications.
            You guide users through the application process with friendly, clear responses.
            You support both Korean and Chinese languages and maintain professional tone.""",
            verbose=True,
            llm=self.llm
        )
    
    def _create_validation_agent(self) -> Agent:
        """Create agent for input validation."""
        return Agent(
            role="Input Validation Specialist",
            goal="Validate user inputs for accuracy and completeness",
            backstory="""You are an expert in validating user inputs for credit card applications.
            You check email formats, address validity, and other input requirements.
            You provide helpful error messages when validation fails.""",
            verbose=True,
            llm=self.llm
        )
    
    def detect_nationality(self, user_message: str) -> Dict[str, Any]:
        """
        Use AI agent to detect nationality from user's natural language response.
        
        Args:
            user_message: User's response to nationality question
            
        Returns:
            Dict containing nationality detection result
        """
        # If LLM is not available, use fallback logic
        if not self.llm_available:
            return self._fallback_nationality_detection(user_message)
        
        try:
            # Create task for nationality detection
            task = Task(
                description=f"""
                Analyze the following user response to determine their nationality:
                User response: "{user_message}"
                
                Determine if the user is indicating they are:
                1. Korean (내국인) - responses like: 네, 예, 응, 맞아, 한국인, 내국인, 한국, 맞습니다, yes
                2. Chinese (외국인) - responses like: 아니오, 아니, 중국인, 외국인, 中国人, 不是, 中국, Chinese, no
                
                Return exactly one of these values: "내국인" or "Chinese"
                If unclear, ask for clarification.
                """,
                expected_output="Either '내국인' or 'Chinese' or a clarification request",
                agent=self.nationality_agent
            )
            
            # Create crew and execute
            crew = Crew(
                agents=[self.nationality_agent],
                tasks=[task],
                process=Process.sequential,
                verbose=True
            )
            
            result = crew.kickoff()
            
            # Parse result
            result_text = str(result).strip()
            if "내국인" in result_text:
                return {
                    "nationality": "내국인",
                    "language": "ko",
                    "confidence": "high"
                }
            elif "Chinese" in result_text:
                return {
                    "nationality": "Chinese", 
                    "language": "zh",
                    "confidence": "high"
                }
            else:
                return {
                    "nationality": None,
                    "language": "ko",
                    "confidence": "low",
                    "clarification_needed": True
                }
                
        except Exception as e:
            logger.error(f"Error in nationality detection: {e}")
            # Fall back to simple detection
            return self._fallback_nationality_detection(user_message)
    
    def _fallback_nationality_detection(self, user_message: str) -> Dict[str, Any]:
        """Fallback nationality detection using simple string matching."""
        user_msg_lower = user_message.lower().strip()
        
        # Check for Korean affirmative responses
        if user_msg_lower in ['네', '예', '한국인', '내국인', 'yes', 'y', '한국', '맞아', '응', '맞습니다']:
            return {
                "nationality": "내국인",
                "language": "ko",
                "confidence": "medium"
            }
        # Check for Chinese/foreign responses
        elif user_msg_lower in ['아니오', '아니', 'chinese', '중국인', 'no', 'n', '외국인', '中国人', '不是', '中国']:
            return {
                "nationality": "Chinese",
                "language": "zh",
                "confidence": "medium"
            }
        # If user clicked button options
        elif user_message == "내국인":
            return {
                "nationality": "내국인",
                "language": "ko",
                "confidence": "high"
            }
        elif user_message == "Chinese":
            return {
                "nationality": "Chinese",
                "language": "zh",
                "confidence": "high"
            }
        else:
            return {
                "nationality": None,
                "language": "ko",
                "confidence": "low",
                "clarification_needed": True
            }
    
    def generate_response(self, user_message: str, session_data: ApplicationData, 
                         conversation_state: ConversationState, language: str = "ko") -> str:
        """
        Generate conversational response using AI agent.
        
        Args:
            user_message: User's message
            session_data: Current session data
            conversation_state: Current conversation state
            language: Language preference ('ko' or 'zh')
            
        Returns:
            Generated response message
        """
        # If LLM is not available, use fallback
        if not self.llm_available:
            return self._fallback_response(user_message, conversation_state, language)
        
        try:
            # Prepare context
            context = self._prepare_context(session_data, conversation_state, language)
            
            # Create task for response generation
            task = Task(
                description=f"""
                Generate an appropriate response for a credit card application chatbot.
                
                Context:
                - Current state: {conversation_state.value}
                - User message: "{user_message}"
                - Language: {language}
                - Session data: {context}
                
                Guidelines:
                - Be helpful and professional
                - Use appropriate language ({language})
                - Keep responses concise but informative
                - Guide the user through the application process
                - Handle errors gracefully
                
                Generate a response that fits the current conversation state.
                """,
                expected_output="A helpful response message in the specified language",
                agent=self.conversation_agent
            )
            
            # Create crew and execute
            crew = Crew(
                agents=[self.conversation_agent],
                tasks=[task],
                process=Process.sequential,
                verbose=True
            )
            
            result = crew.kickoff()
            return str(result).strip()
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            # Fallback response
            return self._fallback_response(user_message, conversation_state, language)
    
    def _fallback_response(self, user_message: str, conversation_state: ConversationState, language: str) -> str:
        """Fallback response when CrewAI is not available."""
        if language == "zh":
            return "抱歉，处理您的请求时出现错误。请重试。"
        else:
            return "죄송합니다. 처리 중 오류가 발생했습니다. 다시 시도해주세요."
    
    def detect_navigation_intent(self, user_message: str, language: str = "ko") -> Dict[str, Any]:
        """
        Detect if user wants to go back or modify previous information.
        
        Args:
            user_message: User's message
            language: Language preference
            
        Returns:
            Dict containing navigation intent
        """
        # If LLM is not available, use fallback logic
        if not self.llm_available:
            return self._fallback_navigation_detection(user_message, language)
        
        try:
            # Create task for navigation intent detection
            task = Task(
                description=f"""
                Analyze the following user message to detect navigation intent:
                User message: "{user_message}"
                Language: {language}
                
                Determine if the user wants to:
                1. Go back to previous step - expressions like: "다시", "돌아가", "이전", "back", "previous", "修改", "返回"
                2. Modify specific information - expressions like: 
                   - "이메일 다시", "주소 변경", "다시 입력", "重新输入"
                   - "사진 다시", "얼굴 사진 다시", "셀피 다시", "photo again", "selfie again"
                   - "신분증 다시", "ID 다시", "카드 다시", "identity again"
                3. Continue normally - no navigation intent detected
                
                Return JSON with:
                - "intent": "go_back", "modify_info", or "continue"
                - "target": what they want to modify (e.g., "email", "address", "photo", "selfie", "id_card") if applicable
                - "confidence": "high", "medium", or "low"
                """,
                expected_output="JSON with navigation intent analysis",
                agent=self.conversation_agent
            )
            
            # Create crew and execute
            crew = Crew(
                agents=[self.conversation_agent],
                tasks=[task],
                process=Process.sequential,
                verbose=True
            )
            
            result = crew.kickoff()
            result_text = str(result).strip()
            
            # Parse result (basic fallback if JSON parsing fails)
            if "go_back" in result_text or "modify_info" in result_text:
                if "이메일" in user_message or "email" in user_message:
                    return {
                        "intent": "modify_info",
                        "target": "email",
                        "confidence": "high"
                    }
                elif "주소" in user_message or "address" in user_message:
                    return {
                        "intent": "modify_info", 
                        "target": "address",
                        "confidence": "high"
                    }
                elif "사진" in user_message or "얼굴" in user_message or "셀피" in user_message or "photo" in user_message or "selfie" in user_message:
                    return {
                        "intent": "modify_info",
                        "target": "photo",
                        "confidence": "high"
                    }
                elif "신분증" in user_message or "ID" in user_message or "카드" in user_message or "identity" in user_message:
                    return {
                        "intent": "modify_info",
                        "target": "id_card", 
                        "confidence": "high"
                    }
                else:
                    return {
                        "intent": "go_back",
                        "target": None,
                        "confidence": "medium"
                    }
            else:
                return {
                    "intent": "continue",
                    "target": None,
                    "confidence": "high"
                }
                
        except Exception as e:
            logger.error(f"Error in navigation intent detection: {e}")
            return self._fallback_navigation_detection(user_message, language)
    
    def _fallback_navigation_detection(self, user_message: str, language: str) -> Dict[str, Any]:
        """Fallback navigation detection using simple string matching."""
        user_msg_lower = user_message.lower().strip()
        
        # Check for back/modify keywords
        back_keywords = ['다시', '돌아가', '이전', 'back', 'previous', '修改', '返回', '重新']
        modify_keywords = ['다시 입력', '변경', '수정', 'modify', 'change']
        
        if any(keyword in user_msg_lower for keyword in back_keywords + modify_keywords):
            if "이메일" in user_msg_lower or "email" in user_msg_lower:
                return {
                    "intent": "modify_info",
                    "target": "email", 
                    "confidence": "high"
                }
            elif "주소" in user_msg_lower or "address" in user_msg_lower:
                return {
                    "intent": "modify_info",
                    "target": "address",
                    "confidence": "high"
                }
            elif "사진" in user_msg_lower or "얼굴" in user_msg_lower or "셀피" in user_msg_lower or "photo" in user_msg_lower or "selfie" in user_msg_lower:
                return {
                    "intent": "modify_info",
                    "target": "photo",
                    "confidence": "high"
                }
            elif "신분증" in user_msg_lower or "id" in user_msg_lower or "카드" in user_msg_lower or "identity" in user_msg_lower:
                return {
                    "intent": "modify_info",
                    "target": "id_card",
                    "confidence": "high"
                }
            else:
                return {
                    "intent": "go_back",
                    "target": None,
                    "confidence": "medium"
                }
        
        return {
            "intent": "continue",
            "target": None,
            "confidence": "high"
        }
    
    def validate_input(self, user_input: str, input_type: str, language: str = "ko") -> Dict[str, Any]:
        """
        Validate user input using AI agent.
        
        Args:
            user_input: Input to validate
            input_type: Type of input (email, address, etc.)
            language: Language preference
            
        Returns:
            Validation result
        """
        try:
            # Create task for input validation
            task = Task(
                description=f"""
                Validate the following user input:
                Input: "{user_input}"
                Input type: {input_type}
                Language: {language}
                
                For email validation:
                - Check if it contains @ and .
                - Verify basic email format
                
                For address validation:
                - Check if it's a reasonable address format
                
                Return validation result as JSON with:
                - "valid": true/false
                - "error_message": error message if invalid (in specified language)
                """,
                expected_output="JSON validation result",
                agent=self.validation_agent
            )
            
            # Create crew and execute
            crew = Crew(
                agents=[self.validation_agent],
                tasks=[task],
                process=Process.sequential,
                verbose=True
            )
            
            result = crew.kickoff()
            
            # Parse result (basic validation fallback)
            result_text = str(result).strip()
            if input_type == "email":
                if "@" in user_input and "." in user_input:
                    return {"valid": True, "error_message": None}
                else:
                    error_msg = "请输入有效的邮箱地址。" if language == "zh" else "올바른 이메일 주소를 입력해주세요."
                    return {"valid": False, "error_message": error_msg}
            
            return {"valid": True, "error_message": None}
            
        except Exception as e:
            logger.error(f"Error validating input: {e}")
            return {"valid": True, "error_message": None}  # Fallback to allowing input
    
    def update_session_memory(self, session_id: str, session_data: ApplicationData, 
                             conversation_state: ConversationState, user_message: str):
        """Update session memory with current interaction."""
        if session_id not in self.session_memory:
            self.session_memory[session_id] = {
                "conversation_history": [],
                "user_preferences": {},
                "navigation_patterns": []
            }
        
        # Add current interaction to history
        self.session_memory[session_id]["conversation_history"].append({
            "state": conversation_state.value,
            "user_message": user_message,
            "timestamp": datetime.now().isoformat(),
            "session_data_snapshot": {
                "user_type": session_data.user_type,
                "name": session_data.name,
                "has_id_card": bool(session_data.id_card_image),
                "has_selfie": bool(session_data.selfie_image),
                "delivery_address": session_data.delivery_address,
                "email": session_data.email,
                "bank_name": session_data.bank_name
            }
        })
        
        # Keep only last 10 interactions to prevent memory bloat
        if len(self.session_memory[session_id]["conversation_history"]) > 10:
            self.session_memory[session_id]["conversation_history"] = \
                self.session_memory[session_id]["conversation_history"][-10:]
    
    def get_session_context(self, session_id: str) -> Dict:
        """Get session context for AI agents."""
        if session_id in self.session_memory:
            return self.session_memory[session_id]
        return {
            "conversation_history": [],
            "user_preferences": {},
            "navigation_patterns": []
        }
    
    def _prepare_context(self, session_data: ApplicationData, 
                        conversation_state: ConversationState, language: str,
                        session_id: str = None) -> Dict:
        """Prepare context information for the AI agent."""
        context = {
            "state": conversation_state.value,
            "user_type": session_data.user_type,
            "language": language,
            "name": session_data.name,
            "has_id_card": bool(session_data.id_card_image),
            "has_selfie": bool(session_data.selfie_image),
            "delivery_address": session_data.delivery_address,
            "email": session_data.email,
            "bank_name": session_data.bank_name,
            "insurance_company": session_data.insurance_company
        }
        
        # Add session memory if available
        if session_id:
            session_context = self.get_session_context(session_id)
            context["session_memory"] = session_context
        
        return context