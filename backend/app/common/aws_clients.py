"""AWS client factory module for centralized client management"""
import boto3
from typing import Optional, Dict, Any
import logging
from functools import lru_cache
from .config import config

logger = logging.getLogger(__name__)


class AWSClientFactory:
    """Factory class for creating and managing AWS service clients"""
    
    def __init__(self):
        self._config = config.get_aws_config()
        self._clients: Dict[str, Any] = {}
    
    @lru_cache(maxsize=None)
    def get_textract_client(self):
        """Get or create Textract client"""
        if "textract" not in self._clients:
            self._clients["textract"] = boto3.client("textract", **self._config)
            logger.info("Created Textract client")
        return self._clients["textract"]
    
    @lru_cache(maxsize=None)
    def get_rekognition_client(self):
        """Get or create Rekognition client"""
        if "rekognition" not in self._clients:
            self._clients["rekognition"] = boto3.client("rekognition", **self._config)
            logger.info("Created Rekognition client")
        return self._clients["rekognition"]
    
    @lru_cache(maxsize=None)
    def get_translate_client(self):
        """Get or create Translate client"""
        if "translate" not in self._clients:
            self._clients["translate"] = boto3.client("translate", **self._config)
            logger.info("Created Translate client")
        return self._clients["translate"]
    
    @lru_cache(maxsize=None)
    def get_s3_client(self):
        """Get or create S3 client"""
        if "s3" not in self._clients:
            self._clients["s3"] = boto3.client("s3", **self._config)
            logger.info("Created S3 client")
        return self._clients["s3"]
    
    def get_client(self, service_name: str):
        """Generic method to get any AWS client"""
        if service_name not in self._clients:
            self._clients[service_name] = boto3.client(service_name, **self._config)
            logger.info(f"Created {service_name} client")
        return self._clients[service_name]
    
    def close_all_clients(self):
        """Close all active clients"""
        for client_name, client in self._clients.items():
            try:
                if hasattr(client, "close"):
                    client.close()
                    logger.info(f"Closed {client_name} client")
            except Exception as e:
                logger.error(f"Error closing {client_name} client: {e}")
        self._clients.clear()


# Create singleton instance
aws_client_factory = AWSClientFactory()