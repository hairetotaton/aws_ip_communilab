import boto3
from botocore.exceptions import BotoCoreError, ClientError
from dotenv import load_dotenv
import os
import logging
from PIL import Image
import io
from typing import Tuple, Optional, Dict, Any

logger = logging.getLogger("TapTapO-CardApp")
load_dotenv()


class FaceComparisonException(Exception):
    """Custom exception for face comparison errors"""
    def __init__(self, error):
        self.message = str(error)
        super().__init__(self.message)


class FaceComparisonService:
    def __init__(self, region_name=None):
        """Initialize the AWS Rekognition client"""
        self.region_name = region_name or os.getenv("AWS_REGION", "us-east-1")
        try:
            self.client = boto3.client("rekognition", region_name=self.region_name)
        except Exception as e:
            logger.error(f"Failed to initialize Rekognition client: {e}")
            raise FaceComparisonException(f"Failed to initialize Rekognition client: {e}")

    def detect_and_crop_face(self, image_bytes: bytes) -> Optional[bytes]:
        """Detect face in image and return cropped face image"""
        try:
            # Detect faces in the image
            response = self.client.detect_faces(
                Image={'Bytes': image_bytes},
                Attributes=['DEFAULT']
            )
            
            if not response.get('FaceDetails'):
                logger.warning("No face detected in the image")
                return None
            
            # Get the first (most prominent) face
            face = response['FaceDetails'][0]
            bbox = face['BoundingBox']
            
            # Crop the face from the image
            return self._crop_face_from_image(image_bytes, bbox)
            
        except (BotoCoreError, ClientError) as error:
            logger.error(f"Face detection failed: {error}")
            raise FaceComparisonException(f"Face detection failed: {error}")
    
    def _crop_face_from_image(self, image_bytes: bytes, bbox: Dict[str, float]) -> bytes:
        """Crop face region from image based on bounding box"""
        try:
            # Open image
            image = Image.open(io.BytesIO(image_bytes))
            width, height = image.size
            
            # Convert BoundingBox ratios to actual pixels
            # Add some padding around the face for better comparison
            padding = 0.1  # 10% padding
            left = max(0, int((bbox['Left'] - padding * bbox['Width']) * width))
            top = max(0, int((bbox['Top'] - padding * bbox['Height']) * height))
            right = min(width, int((bbox['Left'] + bbox['Width'] + padding * bbox['Width']) * width))
            bottom = min(height, int((bbox['Top'] + bbox['Height'] + padding * bbox['Height']) * height))
            
            # Crop the face region
            face_image = image.crop((left, top, right, bottom))
            
            # Convert back to bytes
            buffer = io.BytesIO()
            face_image.save(buffer, format='JPEG', quality=95)
            return buffer.getvalue()
            
        except Exception as e:
            logger.error(f"Image cropping failed: {e}")
            raise FaceComparisonException(f"Image cropping failed: {e}")

    def compare_faces(self, source_image: bytes, target_image: bytes, similarity_threshold: float = None) -> list:
        """Compare two face images and return matches"""
        if similarity_threshold is None:
            similarity_threshold = float(os.getenv("FACE_COMPARISON_SIMILARITY_THRESHOLD", "90"))
            
        try:
            response = self.client.compare_faces(
                SourceImage={"Bytes": source_image},
                TargetImage={"Bytes": target_image},
                SimilarityThreshold=similarity_threshold,
            )

            return response["FaceMatches"]

        except (BotoCoreError, ClientError) as error:
            logger.error(f"Face comparison failed: {error}")
            raise FaceComparisonException(f"Face comparison failed: {error}")

    def verify_face_match(self, source_image: bytes, target_image: bytes, similarity_threshold: float = None) -> Tuple[bool, str, Optional[float]]:
        """
        Verify if two faces match
        Returns: (success, message, similarity_score)
        """
        try:
            matches = self.compare_faces(source_image, target_image, similarity_threshold)
            
            if matches:
                similarity = matches[0]['Similarity']
                message = f"얼굴 인증 성공. 유사도: {similarity:.1f}%"
                logger.info(message)
                return True, message, similarity
            else:
                message = "얼굴 인증 실패. 얼굴이 일치하지 않습니다."
                logger.info(message)
                return False, message, None
                
        except FaceComparisonException as e:
            message = f"얼굴 인증 처리 중 오류가 발생했습니다: {e.message}"
            logger.error(message)
            return False, message, None