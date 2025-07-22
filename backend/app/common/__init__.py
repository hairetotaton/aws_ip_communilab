"""Common module exports"""
from .config import config, Config
from .aws_clients import aws_client_factory, AWSClientFactory
from .i18n import i18n, I18nManager
from .exceptions import (
    BaseApplicationException,
    SessionNotFoundException,
    InvalidFileException,
    DocumentAnalysisException,
    FaceVerificationException,
    AWSServiceException,
    LLMServiceException,
    ValidationException,
    StateTransitionException,
    ConfigurationException,
    handle_aws_exception
)

__all__ = [
    # Config
    "config",
    "Config",
    
    # AWS Clients
    "aws_client_factory",
    "AWSClientFactory",
    
    # i18n
    "i18n",
    "I18nManager",
    
    # Exceptions
    "BaseApplicationException",
    "SessionNotFoundException",
    "InvalidFileException",
    "DocumentAnalysisException",
    "FaceVerificationException",
    "AWSServiceException",
    "LLMServiceException",
    "ValidationException",
    "StateTransitionException",
    "ConfigurationException",
    "handle_aws_exception"
]