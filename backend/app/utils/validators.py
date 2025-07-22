"""Input validation utilities"""
import re
from typing import Optional, Tuple, Dict, Any
import base64
import imghdr
from datetime import datetime
import logging
from ..common.exceptions import ValidationException

logger = logging.getLogger(__name__)


class Validators:
    """Collection of validation utilities"""
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    
    @staticmethod
    def validate_korean_name(name: str) -> bool:
        """Validate Korean name format"""
        # Korean names typically 2-4 characters
        pattern = r'^[가-힣]{2,4}$'
        return bool(re.match(pattern, name))
    
    @staticmethod
    def validate_birth_date(birth_date: str) -> Tuple[bool, Optional[str]]:
        """Validate birth date format (YYMMDD)
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not birth_date or len(birth_date) != 6:
            return False, "Birth date must be 6 digits (YYMMDD)"
        
        if not birth_date.isdigit():
            return False, "Birth date must contain only numbers"
        
        try:
            year = int(birth_date[:2])
            month = int(birth_date[2:4])
            day = int(birth_date[4:6])
            
            # Determine century
            current_year = datetime.now().year % 100
            if year <= current_year:
                full_year = 2000 + year
            else:
                full_year = 1900 + year
            
            # Validate date
            datetime(full_year, month, day)
            return True, None
            
        except ValueError:
            return False, "Invalid date"
    
    @staticmethod
    def validate_image_data(image_data: str, max_size_mb: int = 10) -> Tuple[bool, Optional[str]]:
        """Validate base64 encoded image data
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            # Decode base64
            image_bytes = base64.b64decode(image_data)
            
            # Check size
            size_mb = len(image_bytes) / (1024 * 1024)
            if size_mb > max_size_mb:
                return False, f"Image size {size_mb:.1f}MB exceeds maximum {max_size_mb}MB"
            
            # Check image format
            image_format = imghdr.what(None, h=image_bytes)
            if image_format not in ['jpeg', 'png', 'jpg']:
                return False, f"Invalid image format: {image_format}. Only JPEG and PNG are allowed"
            
            return True, None
            
        except Exception as e:
            return False, f"Invalid image data: {str(e)}"
    
    @staticmethod
    def validate_file_upload(file_data: bytes, filename: str, allowed_extensions: list = None) -> Tuple[bool, Optional[str]]:
        """Validate uploaded file
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not file_data:
            return False, "Empty file"
        
        if allowed_extensions:
            file_ext = filename.lower().split('.')[-1] if '.' in filename else ''
            if file_ext not in allowed_extensions:
                return False, f"File type .{file_ext} not allowed. Allowed types: {', '.join(allowed_extensions)}"
        
        return True, None
    
    @staticmethod
    def validate_session_id(session_id: str) -> bool:
        """Validate session ID format"""
        # UUID format validation
        uuid_pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
        return bool(re.match(uuid_pattern, session_id.lower()))
    
    @staticmethod
    def validate_language_code(language: str) -> bool:
        """Validate language code"""
        return language in ['ko', 'zh', 'en']
    
    @staticmethod
    def validate_bank_name(bank_name: str, language: str = 'ko') -> bool:
        """Validate bank name based on language"""
        valid_banks = {
            'ko': ['국민은행', '우리은행', '신한은행', '기타'],
            'zh': ['国民银行', '友利银行', '新韩银行', '其他']
        }
        return bank_name in valid_banks.get(language, valid_banks['ko'])
    
    @staticmethod
    def validate_insurance_company(company: str, language: str = 'ko') -> bool:
        """Validate insurance company based on language"""
        valid_companies = {
            'ko': ['삼성생명', '한화생명', '교보생명', '기타'],
            'zh': ['三星生命', '韩华生命', '教保生命', '其他']
        }
        return company in valid_companies.get(language, valid_companies['ko'])
    
    @staticmethod
    def validate_address_type(address: str, language: str = 'ko') -> bool:
        """Validate address type based on language"""
        valid_addresses = {
            'ko': ['자택', '직장'],
            'zh': ['家', '公司']
        }
        return address in valid_addresses.get(language, valid_addresses['ko'])
    
    @staticmethod
    def sanitize_input(text: str, max_length: int = 1000) -> str:
        """Sanitize user input"""
        if not text:
            return ""
        
        # Remove control characters
        text = ''.join(char for char in text if ord(char) >= 32 or char in '\n\r\t')
        
        # Limit length
        text = text[:max_length]
        
        # Strip whitespace
        text = text.strip()
        
        return text
    
    @staticmethod
    def validate_document_criteria(document_type: str, criteria: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """Validate document meets criteria
        
        Returns:
            Tuple of (meets_criteria, reason)
        """
        if document_type == "bank":
            salary = criteria.get('salary', 0)
            try:
                salary_amount = int(str(salary).replace(',', '').replace('원', '').replace('₩', ''))
                if salary_amount >= 3000000:
                    return True, None
                else:
                    return False, f"Salary {salary_amount:,}원 is below required 3,000,000원"
            except:
                return False, "Unable to parse salary amount"
        
        elif document_type == "insurance":
            premium = criteria.get('premium', 0)
            payment_months = criteria.get('payment_months', 0)
            
            try:
                premium_amount = int(str(premium).replace(',', '').replace('원', '').replace('₩', ''))
                months = int(payment_months)
                
                if premium_amount >= 50000 and months >= 12:
                    return True, None
                else:
                    reasons = []
                    if premium_amount < 50000:
                        reasons.append(f"Premium {premium_amount:,}원 is below required 50,000원")
                    if months < 12:
                        reasons.append(f"Payment period {months} months is below required 12 months")
                    return False, "; ".join(reasons)
            except:
                return False, "Unable to parse insurance criteria"
        
        return False, "Unknown document type"


def validate_request_data(data: Dict[str, Any], required_fields: list) -> None:
    """Validate request data has required fields
    
    Raises:
        ValidationException if validation fails
    """
    for field in required_fields:
        if field not in data or data[field] is None:
            raise ValidationException(
                field=field,
                value=None,
                reason=f"Required field '{field}' is missing"
            )


# Create singleton instance
validators = Validators()