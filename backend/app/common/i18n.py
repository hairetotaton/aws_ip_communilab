"""Internationalization (i18n) module for multi-language support"""
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


class I18nManager:
    """Manages internationalization for the application"""
    
    def __init__(self):
        self.translations: Dict[str, Dict[str, str]] = {
            "ko": {
                # Common messages
                "error.generic": "처리 중 오류가 발생했습니다.",
                "error.session_not_found": "세션을 찾을 수 없습니다.",
                "error.invalid_file": "유효하지 않은 파일입니다.",
                "error.upload_failed": "파일 업로드에 실패했습니다.",
                "error.no_id_face": "신분증에서 얼굴을 추출할 수 없었습니다. 다시 시도해주세요.",
                "error.document_analysis_failed": "서류 분석 중 오류가 발생했습니다. 다시 시도해주세요.",
                
                # State messages
                "state.initial.greeting": "안녕하세요! 저는 탭탭오 카드 신청을 도와드리는 AI 상담사입니다.",
                "state.id_upload.prompt": "신분증을 업로드해주세요.",
                "state.face_auth.prompt": "본인 확인을 위한 사진을 제공해주세요.",
                "state.personal_info.address": "카드 배송 주소를 선택해주세요.",
                "state.personal_info.email": "이메일 주소를 입력해주세요.",
                "state.document_choice.prompt": "제출하실 서류를 선택해주세요.",
                "state.bank_docs.prompt": "은행 서류를 업로드해주세요.",
                "state.bank_docs.upload_prompt": "이제 선택하신 은행의 거래내역서를 업로드해주세요.",
                "state.insurance_docs.prompt": "보험 서류를 업로드해주세요.",
                "state.insurance_docs.upload_prompt": "보험사의 납입증명서를 업로드해주세요.",
                "state.completed.message": "신청이 완료되었습니다.",
                "state.completed.partial": "서류가 모든 조건을 충족하지는 않지만 신청이 완료되었습니다.",
                
                # Validation messages
                "validation.id_confirmed": "{}님의 신분증이 확인되었습니다.",
                "validation.face_match_success": "얼굴 인증이 성공적으로 완료되었습니다. (유사도: {}%)",
                "validation.face_match_failed": "얼굴 인증에 실패했습니다. 다시 시도해주세요.",
                "validation.document_meets_criteria": "서류가 모든 조건을 충족합니다.",
                "validation.document_not_meets_criteria": "서류가 조건을 충족하지 않습니다.",
                
                # Options
                "option.home": "자택",
                "option.office": "직장",
                "option.bank": "은행 서류",
                "option.insurance": "보험 서류",
                "option.customer": "고객",
                
                # Progress indicators
                "progress.step": "[단계 {}/7]",
                "progress.initial": "시작",
                "progress.id_upload": "신분증 확인",
                "progress.face_auth": "얼굴 인증",
                "progress.personal_info": "개인정보 입력",
                "progress.document_choice": "서류 선택",
                "progress.bank_docs": "은행 서류",
                "progress.insurance_docs": "보험 서류",
                "progress.completed": "완료"
            },
            "zh": {
                # Common messages
                "error.generic": "处理过程中出现错误。",
                "error.session_not_found": "找不到会话。",
                "error.invalid_file": "无效的文件。",
                "error.upload_failed": "文件上传失败。",
                "error.no_id_face": "无法从身份证中提取面部。请重试。",
                "error.document_analysis_failed": "文件分析失败，请重试。",
                
                # State messages
                "state.initial.greeting": "您好！我是帮助您申请TapTapO卡的AI顾问。",
                "state.id_upload.prompt": "请上传您的身份证。",
                "state.face_auth.prompt": "请上传您的面部照片进行身份验证。",
                "state.personal_info.address": "请选择卡片配送地址。",
                "state.personal_info.email": "请输入您的电子邮件地址。",
                "state.document_choice.prompt": "请选择要提交的文件。",
                "state.bank_docs.prompt": "请上传银行文件。",
                "state.bank_docs.upload_prompt": "现在请上传您选择的银行的交易明细。",
                "state.insurance_docs.prompt": "请上传保险文件。",
                "state.insurance_docs.upload_prompt": "现在请上传您选择的保险公司的缴费证明。",
                "state.completed.message": "申请已完成。",
                "state.completed.partial": "文件未完全符合所有条件，但申请已完成。",
                
                # Validation messages
                "validation.id_confirmed": "{}的身份证已确认。",
                "validation.face_match_success": "面部验证成功完成。(相似度：{}%)",
                "validation.face_match_failed": "面部验证失败。请重试。",
                "validation.document_meets_criteria": "文件符合所有条件。",
                "validation.document_not_meets_criteria": "文件不符合条件。",
                
                # Options
                "option.home": "家",
                "option.office": "公司",
                "option.bank": "银行文件",
                "option.insurance": "保险文件",
                "option.customer": "客户",
                
                # Progress indicators
                "progress.step": "[步骤 {}/7]",
                "progress.initial": "开始",
                "progress.id_upload": "身份证确认",
                "progress.face_auth": "面部验证",
                "progress.personal_info": "个人信息输入",
                "progress.document_choice": "文件选择",
                "progress.bank_docs": "银行文件",
                "progress.insurance_docs": "保险文件",
                "progress.completed": "完成"
            }
        }
        
        self.default_language = "ko"
    
    def get(self, key: str, language: str = "ko", **kwargs) -> str:
        """Get translated message with optional formatting"""
        language = language or self.default_language
        
        # Fallback to Korean if language not supported
        if language not in self.translations:
            language = "ko"
        
        # Get message from translations
        message = self.translations[language].get(key)
        
        if not message:
            # Fallback to Korean message
            message = self.translations["ko"].get(key)
            
        if not message:
            # Return key if no translation found
            logger.warning(f"Translation not found for key: {key}")
            return key
        
        # Format message with kwargs if provided
        if kwargs:
            try:
                return message.format(**kwargs)
            except Exception as e:
                logger.error(f"Error formatting message {key}: {e}")
                return message
        
        return message
    
    def get_language_from_nationality(self, nationality: str) -> str:
        """Get language code from nationality"""
        if nationality in ["chinese", "中国人", "중국인"]:
            return "zh"
        return "ko"
    
    def get_all_translations(self, key: str) -> Dict[str, str]:
        """Get translations for all languages"""
        result = {}
        for lang, translations in self.translations.items():
            if key in translations:
                result[lang] = translations[key]
        return result
    
    def add_translation(self, key: str, language: str, message: str) -> None:
        """Add or update a translation"""
        if language not in self.translations:
            self.translations[language] = {}
        self.translations[language][key] = message
        logger.info(f"Added translation: {language}.{key}")


# Create singleton instance
i18n = I18nManager()