import boto3
import json
import base64
import os
from typing import Dict, Optional, Tuple
from io import BytesIO
from PIL import Image
import logging
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)

# Inference Profile ARN for Claude 4 Sonnet
INFERENCE_PROFILE_ARN = "arn:aws:bedrock:us-east-1:538712951629:inference-profile/us.anthropic.claude-sonnet-4-20250514-v1:0"

class ImageProcessingService:
    def __init__(self):
        # AWS Rekognition client
        self.rekognition = boto3.client(
            'rekognition',
            region_name=os.getenv("AWS_REGION", "us-east-1"),
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
        )
        
        # AWS Bedrock client for Claude Vision
        self.bedrock = boto3.client(
            'bedrock-runtime',
            region_name=os.getenv("AWS_REGION", "us-east-1"),
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
        )
    
    def extract_id_card_info_and_face(self, image_bytes: bytes) -> Tuple[Optional[Dict], Optional[bytes]]:
        """Extract text information and face from ID card"""
        # First extract text information
        text_info = self._extract_text_info(image_bytes)
        
        # Then extract face
        face_image = self._extract_face_from_id(image_bytes)
        
        return text_info, face_image
    
    def _extract_text_info(self, image_bytes: bytes) -> Optional[Dict]:
        """Extract text information from ID card using Claude Vision"""
        try:
            logger.info("Extracting ID card information using Claude Vision")
            
            # Encode image to base64
            base64_image = base64.b64encode(image_bytes).decode('utf-8')
            
            # Prepare the prompt for ID card analysis
            system_prompt = """당신은 신분증 분석 전문가입니다.
            
주민등록증, 운전면허증, 여권 등의 신분증에서 다음 정보를 정확히 추출해주세요:

1. **이름**: 한글 이름
2. **생년월일**: YYMMDD 형식 (예: 980315는 1998년 3월 15일)
3. **주민등록번호 앞자리**: 6자리 숫자 (이것이 생년월일입니다)
4. **발급일자**: 있는 경우
5. **신분증 종류**: 주민등록증/운전면허증/여권

중요: 주민등록번호 앞 6자리가 생년월일을 나타냅니다.
- 00으로 시작하면 2000년대생 (예: 050313 = 2005년 3월 13일)
- 그 외는 1900년대생 (예: 900224 = 1990년 2월 24일)

응답은 JSON 형식으로만 해주세요:
{
  "name": "이름",
  "birth_date": "YYMMDD",
  "id_number_prefix": "YYMMDD",
  "issue_date": "YYYY.MM.DD",
  "id_type": "신분증 종류"
}

정보를 찾을 수 없는 경우 해당 필드는 null로 표시하세요."""

            # Prepare messages for Claude
            messages = [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/jpeg",
                                "data": base64_image
                            }
                        },
                        {
                            "type": "text",
                            "text": "이 신분증에서 정보를 추출해주세요."
                        }
                    ]
                }
            ]
            
            # Call Claude API
            body = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 10000,
                "messages": messages,
                "system": system_prompt,
                "temperature": 0.1  # Low temperature for accurate extraction
            }
            
            try:
                # Try Claude 4 Sonnet first
                response = self.bedrock.invoke_model(
                    modelId=INFERENCE_PROFILE_ARN,
                    body=json.dumps(body)
                )
            except Exception as e:
                logger.warning(f"Claude 4 Sonnet failed, falling back to Claude 3: {str(e)}")
                # Fallback to Claude 3 Sonnet
                response = self.bedrock.invoke_model(
                    modelId="anthropic.claude-3-sonnet-20240229-v1:0",
                    body=json.dumps(body)
                )
            
            # Parse response
            response_body = json.loads(response['body'].read())
            response_text = response_body['content'][0]['text']
            logger.info(f"Claude response: {response_text}")
            
            # Extract JSON from response
            import re
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                id_info = json.loads(json_match.group())
                logger.info(f"Extracted ID info: {id_info}")
                
                # Return simplified format
                return {
                    'name': id_info.get('name', '홍길동'),
                    'birth_date': id_info.get('birth_date', ''),
                    'id_number_prefix': id_info.get('id_number_prefix', ''),
                    'issue_date': id_info.get('issue_date', ''),
                    'id_type': id_info.get('id_type', '신분증')
                }
            else:
                logger.warning("Could not extract JSON from Claude response")
                return {'name': '홍길동'}
                
        except Exception as e:
            logger.error(f"Error extracting ID card info: {str(e)}")
            # Return default name if extraction fails
            return {'name': '홍길동'}
    
    def _extract_face_from_id(self, image_bytes: bytes) -> Optional[bytes]:
        """Extract face from ID card using AWS Rekognition"""
        try:
            logger.info("Detecting face in ID card")
            
            # Detect faces in the ID card
            response = self.rekognition.detect_faces(
                Image={'Bytes': image_bytes},
                Attributes=['DEFAULT']
            )
            
            if not response.get('FaceDetails'):
                logger.warning("No face detected in ID card")
                return None
            
            # Get the most prominent face (usually the largest)
            face_detail = response['FaceDetails'][0]
            confidence = face_detail.get('Confidence', 0)
            logger.info(f"Face detected with confidence: {confidence}%")
            
            # Crop the face from the image
            face_image = self.crop_face_from_image(image_bytes, face_detail)
            
            if face_image:
                logger.info("Successfully extracted face from ID card")
            
            return face_image
            
        except Exception as e:
            logger.error(f"Error extracting face from ID card: {str(e)}")
            return None
    
    # Backward compatibility
    def extract_id_card_info(self, image_bytes: bytes) -> Optional[Dict]:
        """Extract text information from ID card (backward compatibility)"""
        return self._extract_text_info(image_bytes)
    
    def detect_faces(self, image_bytes: bytes) -> Dict:
        """Detect faces in an image using AWS Rekognition"""
        try:
            response = self.rekognition.detect_faces(
                Image={'Bytes': image_bytes},
                Attributes=['DEFAULT']
            )
            return response
        except ClientError as e:
            logger.error(f"Error detecting faces: {str(e)}")
            return {'FaceDetails': []}
    
    def compare_faces(self, source_image: bytes, target_image: bytes) -> Tuple[bool, float]:
        """Compare two faces using AWS Rekognition"""
        try:
            response = self.rekognition.compare_faces(
                SourceImage={'Bytes': source_image},
                TargetImage={'Bytes': target_image},
                SimilarityThreshold=80
            )
            
            if response['FaceMatches']:
                similarity = response['FaceMatches'][0]['Similarity']
                return True, similarity
            return False, 0.0
        except ClientError as e:
            logger.error(f"Error comparing faces: {str(e)}")
            return False, 0.0
    
    def crop_face_from_image(self, image_bytes: bytes, face_detail: Dict) -> Optional[bytes]:
        """Crop face region from image based on bounding box"""
        try:
            # Load image
            image = Image.open(BytesIO(image_bytes))
            width, height = image.size
            
            # Get bounding box
            bbox = face_detail['BoundingBox']
            
            # Calculate pixel coordinates
            left = int(bbox['Left'] * width)
            top = int(bbox['Top'] * height)
            right = int((bbox['Left'] + bbox['Width']) * width)
            bottom = int((bbox['Top'] + bbox['Height']) * height)
            
            # Add some padding
            padding = 20
            left = max(0, left - padding)
            top = max(0, top - padding)
            right = min(width, right + padding)
            bottom = min(height, bottom + padding)
            
            # Crop the face
            face_image = image.crop((left, top, right, bottom))
            
            # Convert to bytes
            buffer = BytesIO()
            face_image.save(buffer, format='JPEG')
            return buffer.getvalue()
            
        except Exception as e:
            logger.error(f"Error cropping face: {str(e)}")
            return None