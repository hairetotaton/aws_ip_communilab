"""Central configuration management module"""
import os
from typing import Optional, Dict, Any
from dotenv import load_dotenv
import logging

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)


class Config:
    """Application configuration class"""
    
    # API Configuration
    API_TITLE: str = "TapTapO Card Application API"
    API_VERSION: str = "2.0.0"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # CORS Configuration
    CORS_ORIGINS: list = [
        "http://localhost:3000",
        "http://samsungcard-ai-poc-1431108746.ap-northeast-2.elb.amazonaws.com"
    ]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: list = ["*"]
    CORS_ALLOW_HEADERS: list = ["*"]
    
    # AWS Configuration
    AWS_REGION: str = os.getenv("AWS_REGION", "ap-northeast-2")
    AWS_ACCESS_KEY_ID: Optional[str] = os.getenv("AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY: Optional[str] = os.getenv("AWS_SECRET_ACCESS_KEY")
    
    # AWS Service Configuration
    TEXTRACT_CONFIDENCE_THRESHOLD: float = float(os.getenv("TEXTRACT_CONFIDENCE_THRESHOLD", "80.0"))
    REKOGNITION_SIMILARITY_THRESHOLD: float = float(os.getenv("REKOGNITION_SIMILARITY_THRESHOLD", "90.0"))
    
    # Bedrock Configuration
    BEDROCK_MODEL_ID: str = os.getenv("BEDROCK_MODEL_ID", "arn:aws:bedrock:us-east-1:538712951629:inference-profile/us.anthropic.claude-sonnet-4-20250514-v1:0")
    BEDROCK_MAX_TOKENS: int = int(os.getenv("BEDROCK_MAX_TOKENS", "10000"))
    
    # Logging Configuration
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Application Configuration
    SESSION_TIMEOUT_MINUTES: int = int(os.getenv("SESSION_TIMEOUT_MINUTES", "30"))
    MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
    
    # Document Analysis Configuration
    BANK_SALARY_THRESHOLD: int = int(os.getenv("BANK_SALARY_THRESHOLD", "3000000"))
    INSURANCE_PREMIUM_THRESHOLD: int = int(os.getenv("INSURANCE_PREMIUM_THRESHOLD", "50000"))
    
    @classmethod
    def validate(cls) -> None:
        """Validate required configuration"""
        # No required API keys for Bedrock as it uses AWS credentials
        required_vars = []
        
        missing_vars = [var_name for var_name, var_value in required_vars if not var_value]
        
        if missing_vars:
            raise ValueError(f"Missing required environment variables: {', '.join(missing_vars)}")
        
        # Log configuration status
        logger.info("Configuration loaded successfully")
        logger.info(f"API Version: {cls.API_VERSION}")
        logger.info(f"AWS Region: {cls.AWS_REGION}")
        logger.info(f"Bedrock Model: {cls.BEDROCK_MODEL_ID}")
    
    @classmethod
    def get_aws_config(cls) -> Dict[str, Any]:
        """Get AWS configuration for boto3 clients"""
        config = {"region_name": cls.AWS_REGION}
        
        if cls.AWS_ACCESS_KEY_ID and cls.AWS_SECRET_ACCESS_KEY:
            config.update({
                "aws_access_key_id": cls.AWS_ACCESS_KEY_ID,
                "aws_secret_access_key": cls.AWS_SECRET_ACCESS_KEY
            })
        
        return config
    
    @classmethod
    def get_logging_config(cls) -> Dict[str, Any]:
        """Get logging configuration"""
        return {
            "level": getattr(logging, cls.LOG_LEVEL.upper()),
            "format": cls.LOG_FORMAT
        }


# Create singleton instance
config = Config()