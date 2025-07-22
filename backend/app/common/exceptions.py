"""Custom exception classes for the application"""
from typing import Optional, Dict, Any
from fastapi import HTTPException


class BaseApplicationException(Exception):
    """Base exception class for application-specific exceptions"""
    def __init__(self, message: str, code: str, status_code: int = 400, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary for API response"""
        return {
            "error": self.code,
            "message": self.message,
            "details": self.details
        }
    
    def to_http_exception(self) -> HTTPException:
        """Convert to FastAPI HTTPException"""
        return HTTPException(
            status_code=self.status_code,
            detail=self.to_dict()
        )


class SessionNotFoundException(BaseApplicationException):
    """Exception raised when session is not found"""
    def __init__(self, session_id: str):
        super().__init__(
            message=f"Session {session_id} not found",
            code="SESSION_NOT_FOUND",
            status_code=404,
            details={"session_id": session_id}
        )


class InvalidFileException(BaseApplicationException):
    """Exception raised when uploaded file is invalid"""
    def __init__(self, file_type: str, reason: str):
        super().__init__(
            message=f"Invalid {file_type} file: {reason}",
            code="INVALID_FILE",
            status_code=400,
            details={"file_type": file_type, "reason": reason}
        )


class DocumentAnalysisException(BaseApplicationException):
    """Exception raised during document analysis"""
    def __init__(self, document_type: str, reason: str):
        super().__init__(
            message=f"Failed to analyze {document_type}: {reason}",
            code="DOCUMENT_ANALYSIS_FAILED",
            status_code=422,
            details={"document_type": document_type, "reason": reason}
        )


class FaceVerificationException(BaseApplicationException):
    """Exception raised during face verification"""
    def __init__(self, reason: str, similarity: Optional[float] = None):
        super().__init__(
            message=f"Face verification failed: {reason}",
            code="FACE_VERIFICATION_FAILED",
            status_code=400,
            details={"reason": reason, "similarity": similarity}
        )


class AWSServiceException(BaseApplicationException):
    """Exception raised when AWS service call fails"""
    def __init__(self, service: str, operation: str, reason: str):
        super().__init__(
            message=f"AWS {service} {operation} failed: {reason}",
            code="AWS_SERVICE_ERROR",
            status_code=503,
            details={"service": service, "operation": operation, "reason": reason}
        )


class LLMServiceException(BaseApplicationException):
    """Exception raised when LLM service fails"""
    def __init__(self, operation: str, reason: str):
        super().__init__(
            message=f"LLM service {operation} failed: {reason}",
            code="LLM_SERVICE_ERROR",
            status_code=503,
            details={"operation": operation, "reason": reason}
        )


class ValidationException(BaseApplicationException):
    """Exception raised for validation errors"""
    def __init__(self, field: str, value: Any, reason: str):
        super().__init__(
            message=f"Validation failed for {field}: {reason}",
            code="VALIDATION_ERROR",
            status_code=400,
            details={"field": field, "value": value, "reason": reason}
        )


class StateTransitionException(BaseApplicationException):
    """Exception raised for invalid state transitions"""
    def __init__(self, current_state: str, attempted_state: str, reason: str):
        super().__init__(
            message=f"Invalid state transition from {current_state} to {attempted_state}: {reason}",
            code="INVALID_STATE_TRANSITION",
            status_code=400,
            details={
                "current_state": current_state,
                "attempted_state": attempted_state,
                "reason": reason
            }
        )


class ConfigurationException(BaseApplicationException):
    """Exception raised for configuration errors"""
    def __init__(self, config_key: str, reason: str):
        super().__init__(
            message=f"Configuration error for {config_key}: {reason}",
            code="CONFIGURATION_ERROR",
            status_code=500,
            details={"config_key": config_key, "reason": reason}
        )


def handle_aws_exception(service: str, operation: str, exception: Exception) -> None:
    """Helper function to handle AWS exceptions uniformly"""
    error_message = str(exception)
    
    # Extract specific error messages from AWS exceptions
    if hasattr(exception, 'response'):
        error_code = exception.response.get('Error', {}).get('Code', 'Unknown')
        error_message = exception.response.get('Error', {}).get('Message', error_message)
        
        # Map specific AWS errors to appropriate exceptions
        if error_code == 'InvalidParameterException':
            raise InvalidFileException(service, error_message)
        elif error_code == 'AccessDeniedException':
            raise ConfigurationException(f"AWS_{service.upper()}_ACCESS", "Access denied")
    
    raise AWSServiceException(service, operation, error_message)