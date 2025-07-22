"""File upload handler service"""
import base64
import logging
from typing import Dict, Any, Tuple, Optional
from pathlib import Path
import tempfile
from fastapi import UploadFile
from ..models import ConversationState, ApplicationData
from ..common import i18n, InvalidFileException
from ..utils import validators
from .image_service import ImageProcessingService
from .face_comparison_service import FaceComparisonService
from .document_analysis_service import DocumentAnalysisService
from .orchestrator_agent import OrchestratorAgent
from .session_manager import session_manager

logger = logging.getLogger(__name__)

# Import document processors conditionally
try:
    from .bank_processor import BankDocumentProcessor
    from .insurance_processor import InsuranceDocumentProcessor
    DOCUMENT_PROCESSORS_AVAILABLE = True
except ImportError as e:
    logger.warning(f"Document processors not available: {e}")
    DOCUMENT_PROCESSORS_AVAILABLE = False


class FileHandlerService:
    """Handles file uploads and processing"""
    
    def __init__(self, 
                 image_service: ImageProcessingService,
                 face_comparison_service: FaceComparisonService,
                 document_analysis_service: DocumentAnalysisService,
                 orchestrator: OrchestratorAgent):
        self.image_service = image_service
        self.face_comparison_service = face_comparison_service
        self.document_analysis_service = document_analysis_service
        self.orchestrator = orchestrator
    
    async def handle_id_card_upload(self, content: bytes, session_data: ApplicationData, language: str, session_id: str) -> Dict[str, Any]:
        """Handle ID card upload"""
        session_data.id_card_image = base64.b64encode(content).decode('utf-8')
        
        # Try ID validation with orchestrator agent
        logger.info("Attempting to analyze ID card using ID Validator Agent")
        agent_result = self.orchestrator.analyze_id_card_with_agent(content, language)
        
        if agent_result.get("use_fallback"):
            # Fallback to direct image service
            logger.info("Falling back to direct image service")
            id_info, face_image = self.image_service.extract_id_card_info_and_face(content)
            
            if id_info and id_info.get('name'):
                session_data.name = id_info.get('name', '홍길동')
                session_data.birth_date = id_info.get('birth_date', '')
            else:
                session_data.name = '홍길동'
                logger.warning("Could not extract name from ID card, using default")
            
            if face_image:
                session_data.id_card_face_image = base64.b64encode(face_image).decode('utf-8')
        else:
            # Use agent result
            id_info = agent_result.get("id_info", {})
            agent_name = id_info.get('name', '')
            
            # Validate extracted name
            invalid_names = ['확인 불가', '성명', '[성명]', '없음', '불가', 'None', 'null', '']
            if agent_name and not agent_name.startswith('[') and agent_name not in invalid_names:
                session_data.name = agent_name
                session_data.birth_date = id_info.get('birth_date', '')
            else:
                # Try direct service as fallback
                logger.warning(f"Agent returned invalid name: '{agent_name}', trying direct image service")
                direct_id_info, _ = self.image_service.extract_id_card_info_and_face(content)
                if direct_id_info and direct_id_info.get('name'):
                    session_data.name = direct_id_info.get('name', '홍길동')
                    session_data.birth_date = direct_id_info.get('birth_date', '')
                else:
                    session_data.name = '홍길동'
            
            # Extract face image
            _, face_image = self.image_service.extract_id_card_info_and_face(content)
            if face_image:
                session_data.id_card_face_image = base64.b64encode(face_image).decode('utf-8')
        
        # Update session to persist name and birth_date
        if session_data.name:
            logger.info(f"Updating session with name: {session_data.name}, birth_date: {session_data.birth_date}")
            session_manager.update_session(session_id, {
                'name': session_data.name,
                'birth_date': session_data.birth_date
            })
        
        # Format response message
        display_name = session_data.name or i18n.get("option.customer", language)
        
        if session_data.birth_date:
            birth_info = self._format_birth_date(session_data.birth_date)
            message = i18n.get("validation.id_confirmed", language).format(display_name) + f"\n{birth_info}"
        else:
            message = i18n.get("validation.id_confirmed", language).format(display_name)
        
        return {
            "message": message,
            "next_state": ConversationState.FACE_AUTH.value,
            "requires_file_upload": False,
            "file_upload_type": None
        }
    
    async def handle_selfie_upload(self, content: bytes, session_data: ApplicationData, language: str) -> Dict[str, Any]:
        """Handle selfie upload for face verification"""
        session_data.selfie_image = base64.b64encode(content).decode('utf-8')
        
        if not session_data.id_card_face_image:
            return {
                "message": i18n.get("error.no_id_face", language),
                "next_state": ConversationState.ID_UPLOAD.value,
                "requires_file_upload": True,
                "file_upload_type": "id_card"
            }
        
        # Decode ID face image
        id_face_bytes = base64.b64decode(session_data.id_card_face_image)
        
        # Compare faces
        success, message, similarity = self.face_comparison_service.verify_face_match(
            source_image=id_face_bytes,
            target_image=content,
            similarity_threshold=90
        )
        
        session_data.face_match_result = success
        
        if success:
            return {
                "message": message,
                "next_state": ConversationState.PERSONAL_INFO.value
            }
        else:
            # Clear selfie for retry
            session_data.selfie_image = None
            return {
                "message": message,
                "next_state": ConversationState.FACE_AUTH.value,
                "requires_file_upload": True,
                "file_upload_type": "selfie"
            }
    
    async def handle_bank_document_upload(self, content: bytes, filename: str, 
                                         session_data: ApplicationData, language: str) -> Dict[str, Any]:
        """Handle bank document upload"""
        session_data.bank_document = base64.b64encode(content).decode('utf-8')
        
        try:
            # Check if document processors are available
            if not DOCUMENT_PROCESSORS_AVAILABLE:
                # Fallback to original document analysis service
                logger.info("Analyzing bank document using fallback service")
                
                # Check if PDF and convert to image for display
                file_ext = filename.lower().split('.')[-1]
                if file_ext == 'pdf':
                    try:
                        import fitz  # PyMuPDF
                        
                        # Convert PDF to image for display
                        pdf_document = fitz.open(stream=content, filetype="pdf")
                        page = pdf_document[0]
                        mat = fitz.Matrix(2, 2)  # 2x scale for better quality
                        pix = page.get_pixmap(matrix=mat)
                        img_data = pix.tobytes("png")
                        
                        # Store as base64 image
                        session_data.bank_document_image = base64.b64encode(img_data).decode('utf-8')
                        pdf_document.close()
                        logger.info("PDF converted to image for display")
                    except Exception as e:
                        logger.error(f"Error converting PDF for display: {e}")
                else:
                    # For non-PDF files, store the original image
                    session_data.bank_document_image = base64.b64encode(content).decode('utf-8')
                
                # Analyze document
                analysis_generator = self.document_analysis_service.analyze_document(
                    file_contents=content,
                    filename=filename
                )
                
                # Collect analysis result
                analysis_text = ""
                async for chunk in analysis_generator:
                    analysis_text += chunk
                
                logger.info(f"Bank document analysis result:\n{analysis_text}")
                
                # Parse and validate
                analysis_result = self.document_analysis_service.parse_analysis_result(analysis_text)
                is_valid, validation_message = self.document_analysis_service.validate_bank_document(analysis_result)
                
                # Check account holder name matches ID card name
                account_holder = analysis_result.get('account_holder', '')
                if account_holder and session_data.name:
                    if account_holder.strip() != session_data.name.strip():
                        is_valid = False
                        validation_message = f"{validation_message}. 예금주명 불일치: {account_holder} (신분증: {session_data.name})"
                elif not account_holder:
                    validation_message = f"{validation_message}. 예금주명 정보 없음"
                elif not session_data.name:
                    validation_message = f"{validation_message}. 신분증 이름 정보 없음"
                
                session_data.bank_analysis = analysis_result
                session_data.bank_meets_criteria = is_valid
                
                # Determine next state
                if is_valid:
                    next_state = ConversationState.COMPLETED.value
                    message = f"{analysis_text}\n\n{i18n.get('validation.document_meets_criteria', language)}"
                else:
                    next_state = ConversationState.INSURANCE_DOCS.value
                    message = f"{analysis_text}\n\n{i18n.get('validation.document_not_meets_criteria', language)}"
                
                return {
                    "message": message,
                    "next_state": next_state,
                    "requires_file_upload": False,
                    "file_upload_type": None,
                    "converted_image": session_data.bank_document_image if hasattr(session_data, 'bank_document_image') else None
                }
            
            logger.info("Analyzing bank document using new processor")
            
            # Create temporary file for processing
            with tempfile.NamedTemporaryFile(suffix=Path(filename).suffix, delete=False) as tmp_file:
                tmp_file.write(content)
                tmp_path = Path(tmp_file.name)
            
            try:
                # Process using new bank processor
                bank_processor = BankDocumentProcessor()
                result = bank_processor.process_single_file(tmp_path)
                
                # Save converted image for display
                file_ext = filename.lower().split('.')[-1]
                if file_ext == 'pdf':
                    # Look for converted PNG files in the output directory
                    try:
                        converted_dir = Path("converted_images")
                        if converted_dir.exists():
                            # Find the converted PNG file
                            png_files = list(converted_dir.glob(f"{tmp_path.stem}*.png"))
                            if png_files:
                                # Use the first page image
                                with open(png_files[0], 'rb') as img_file:
                                    session_data.bank_document_image = base64.b64encode(img_file.read()).decode('utf-8')
                                logger.info(f"Loaded converted PNG image: {png_files[0]}")
                    except Exception as e:
                        logger.error(f"Error loading converted image: {e}")
                else:
                    # For non-PDF files, store the original image
                    session_data.bank_document_image = base64.b64encode(content).decode('utf-8')
                
                # Extract data from result
                if result.get("status") == "success" and result.get("extracted_data"):
                    extracted_data = result["extracted_data"]
                    
                    # Format message with extracted data
                    analysis_text = "은행 문서 분석 결과:\n\n"
                    
                    # 잔액증명서 데이터
                    if "잔액증명서" in extracted_data:
                        cert_data = extracted_data["잔액증명서"]
                        analysis_text += "**잔액증명서 정보**\n"
                        analysis_text += f"- 예금주명: {cert_data.get('예금주명', 'N/A')}\n"
                        # Format balance with thousands separator
                        balance_str = cert_data.get('예금잔액', 'N/A')
                        if balance_str != 'N/A':
                            try:
                                balance_num = int(str(balance_str).replace(',', '').replace('원', '').strip())
                                balance_formatted = f"{balance_num:,}원"
                            except:
                                balance_formatted = balance_str
                        else:
                            balance_formatted = 'N/A'
                        analysis_text += f"- 예금잔액: {balance_formatted}\n"
                        analysis_text += f"- 은행명: {cert_data.get('은행명칭', 'N/A')}\n"
                        analysis_text += f"- 발행일자: {cert_data.get('발행일자', 'N/A')}\n"
                        analysis_text += f"- 지급제한: {cert_data.get('지급제한 문구', 'N/A')}\n\n"
                    
                    # 거래내역서 데이터
                    if "거래내역서" in extracted_data:
                        trans_data = extracted_data["거래내역서"]
                        analysis_text += "**거래내역서 정보**\n"
                        analysis_text += f"- 거래기간: {trans_data.get('거래기간', 'N/A')}\n"
                        if "월말잔액" in trans_data:
                            analysis_text += "- 월말잔액:\n"
                            for month, balance in trans_data["월말잔액"].items():
                                # Format each month's balance with thousands separator
                                if balance != 'N/A':
                                    try:
                                        balance_num = int(str(balance).replace(',', '').replace('원', '').strip())
                                        balance_formatted = f"{balance_num:,}원"
                                    except:
                                        balance_formatted = balance
                                else:
                                    balance_formatted = 'N/A'
                                analysis_text += f"  {month}: {balance_formatted}\n"
                    
                    # Store extracted data in session
                    session_data.bank_analysis = extracted_data
                    
                    # Comprehensive validation - check all requirements
                    is_valid = True
                    validation_errors = []
                    from datetime import datetime, timedelta
                    
                    # Common validation data
                    primary_banks = ["국민은행", "우리은행", "신한은행", "하나은행", "기업은행", "농협은행", "SC제일은행", "한국씨티은행", "산업은행", "수협은행"]
                    balance_to_check = None
                    issue_date_str = None
                    bank_name = None
                    restrictions = None
                    
                    # Extract data based on document type
                    if "잔액증명서" in extracted_data:
                        cert_data = extracted_data["잔액증명서"]
                        balance_to_check = cert_data.get("예금잔액", "")
                        issue_date_str = cert_data.get("발행일자", "")
                        bank_name = cert_data.get("은행명칭", "")
                        restrictions = cert_data.get("지급제한 문구", "")
                    
                    elif "거래내역서" in extracted_data:
                        trans_data = extracted_data["거래내역서"]
                        # Get the most recent month's balance
                        if "월말잔액" in trans_data:
                            month_balances = trans_data["월말잔액"]
                            if month_balances:
                                # Get the latest month (assuming they are in chronological order)
                                latest_month = list(month_balances.keys())[-1]
                                balance_to_check = month_balances[latest_month]
                        
                        # For transaction history, we might need to extract bank name and issue date differently
                        # These fields might be in different locations
                        issue_date_str = trans_data.get("발급일자", trans_data.get("출력일자", ""))
                        bank_name = trans_data.get("은행명", trans_data.get("금융기관", ""))
                        restrictions = trans_data.get("제한사항", "없음")
                    
                    # 1. Check balance (500,000원 이상)
                    if balance_to_check:
                        try:
                            balance_num = int(str(balance_to_check).replace(",", "").replace("원", "").strip())
                            if balance_num < 500000:
                                is_valid = False
                                validation_errors.append(f"잔액 부족: {balance_to_check} (최소 500,000원 필요)")
                        except:
                            logger.warning(f"Could not parse balance amount: {balance_to_check}")
                            is_valid = False
                            validation_errors.append("잔액 확인 불가")
                    else:
                        is_valid = False
                        validation_errors.append("잔액 정보 없음")
                    
                    # 2. Check issue date (5일 이내)
                    if issue_date_str and issue_date_str != "N/A":
                        try:
                            # Parse various date formats
                            issue_date = None
                            for fmt in ["%Y.%m.%d", "%Y-%m-%d", "%Y년 %m월 %d일", "%Y/%m/%d"]:
                                try:
                                    issue_date = datetime.strptime(issue_date_str.strip(), fmt)
                                    break
                                except:
                                    continue
                            
                            if issue_date:
                                days_diff = (datetime.now() - issue_date).days
                                if days_diff > 5:
                                    is_valid = False
                                    validation_errors.append(f"발급일 초과: {days_diff}일 경과 (5일 이내 필요)")
                            else:
                                logger.warning(f"Could not parse issue date: {issue_date_str}")
                                validation_errors.append("발급일 확인 불가")
                        except Exception as e:
                            logger.warning(f"Error checking issue date: {e}")
                            validation_errors.append("발급일 확인 중 오류")
                    else:
                        validation_errors.append("발급일 정보 없음")
                    
                    # 3. Check bank (1금융권)
                    if bank_name and bank_name != "N/A":
                        if not any(bank in bank_name for bank in primary_banks):
                            is_valid = False
                            validation_errors.append(f"1금융권 은행이 아님: {bank_name}")
                    else:
                        validation_errors.append("은행 정보 없음")
                    
                    # 4. Check legal restrictions (질권, 압류, 지급정지, 가압류)
                    if restrictions and restrictions != "N/A" and restrictions != "없음":
                        if any(keyword in restrictions for keyword in ["질권", "압류", "지급정지", "가압류"]):
                            is_valid = False
                            validation_errors.append(f"법적 제한사항 있음: {restrictions}")
                    
                    # 5. Check account holder name matches ID card name
                    account_holder = None
                    if "잔액증명서" in extracted_data:
                        account_holder = extracted_data["잔액증명서"].get("예금주명", "")
                    elif "거래내역서" in extracted_data:
                        account_holder = extracted_data["거래내역서"].get("예금주명", extracted_data["거래내역서"].get("계좌주명", ""))
                    
                    if account_holder and session_data.name:
                        # Simple name comparison (exact match)
                        if account_holder.strip() != session_data.name.strip():
                            is_valid = False
                            validation_errors.append(f"예금주명 불일치: {account_holder} (신분증: {session_data.name})")
                    else:
                        if not account_holder:
                            validation_errors.append("예금주명 정보 없음")
                        if not session_data.name:
                            validation_errors.append("신분증 이름 정보 없음")
                    
                    session_data.bank_meets_criteria = is_valid
                    
                    # Add validation errors to message if any
                    if validation_errors:
                        analysis_text += "\n\n**검증 결과:**\n"
                        for error in validation_errors:
                            analysis_text += f"❌ {error}\n"
                    
                    # Determine next state
                    if is_valid:
                        next_state = ConversationState.COMPLETED.value
                        message = f"{analysis_text}\n{i18n.get('validation.document_meets_criteria', language)}"
                    else:
                        next_state = ConversationState.INSURANCE_DOCS.value
                        message = f"{analysis_text}\n{i18n.get('validation.document_not_meets_criteria', language)}"
                    
                else:
                    # Processing failed
                    logger.error(f"Bank document processing failed: {result.get('error', 'Unknown error')}")
                    message = i18n.get("error.document_analysis_failed", language)
                    next_state = ConversationState.BANK_DOCS.value
                    
            finally:
                # Clean up temporary file
                if tmp_path.exists():
                    tmp_path.unlink()
            
            return {
                "message": message,
                "next_state": next_state,
                "requires_file_upload": False,
                "file_upload_type": None,
                "converted_image": session_data.bank_document_image if hasattr(session_data, 'bank_document_image') else None
            }
            
        except Exception as e:
            logger.error(f"Error analyzing bank document: {e}")
            return {
                "message": i18n.get("error.document_analysis_failed", language),
                "next_state": ConversationState.BANK_DOCS.value,
                "requires_file_upload": True,
                "file_upload_type": "bank_doc"
            }
    
    async def handle_insurance_document_upload(self, content: bytes, filename: str,
                                              session_data: ApplicationData, language: str) -> Dict[str, Any]:
        """Handle insurance document upload"""
        session_data.insurance_document = base64.b64encode(content).decode('utf-8')
        
        try:
            # Check if document processors are available
            if not DOCUMENT_PROCESSORS_AVAILABLE:
                # Fallback to original document analysis service
                logger.info("Analyzing insurance document using fallback service")
                
                # Check if PDF and convert to image for display
                file_ext = filename.lower().split('.')[-1]
                if file_ext == 'pdf':
                    try:
                        import fitz  # PyMuPDF
                        
                        # Convert PDF to image for display
                        pdf_document = fitz.open(stream=content, filetype="pdf")
                        page = pdf_document[0]
                        mat = fitz.Matrix(2, 2)  # 2x scale for better quality
                        pix = page.get_pixmap(matrix=mat)
                        img_data = pix.tobytes("png")
                        
                        # Store as base64 image
                        session_data.insurance_document_image = base64.b64encode(img_data).decode('utf-8')
                        pdf_document.close()
                        logger.info("PDF converted to image for display")
                    except Exception as e:
                        logger.error(f"Error converting PDF for display: {e}")
                else:
                    # For non-PDF files, store the original image
                    session_data.insurance_document_image = base64.b64encode(content).decode('utf-8')
                
                # Analyze document
                analysis_generator = self.document_analysis_service.analyze_insurance_document(
                    file_contents=content,
                    filename=filename
                )
                
                # Collect analysis result
                analysis_text = ""
                async for chunk in analysis_generator:
                    analysis_text += chunk
                
                logger.info(f"Insurance document analysis result:\n{analysis_text}")
                
                # Parse and validate
                analysis_result = self.document_analysis_service.parse_insurance_analysis_result(analysis_text)
                
                # Check policyholder name matches ID card name
                policyholder_name = analysis_result.get('policy_holder', '')
                meets_criteria = analysis_result.get('meets_criteria', False)
                
                if policyholder_name and session_data.name:
                    if policyholder_name.strip() != session_data.name.strip():
                        meets_criteria = False
                        # Add name mismatch to analysis text
                        analysis_text += f"\n\n❌ 보험계약자명 불일치: {policyholder_name} (신분증: {session_data.name})"
                elif not policyholder_name:
                    analysis_text += "\n\n❌ 보험계약자명 정보 없음"
                elif not session_data.name:
                    analysis_text += "\n\n❌ 신분증 이름 정보 없음"
                
                session_data.insurance_analysis = analysis_result
                session_data.insurance_meets_criteria = meets_criteria
                
                # Determine next state
                if meets_criteria:
                    next_state = ConversationState.COMPLETED.value
                    message = f"{analysis_text}\n\n{i18n.get('validation.document_meets_criteria', language)}"
                else:
                    # Check document flow
                    if session_data.document_choice == "insurance":
                        next_state = ConversationState.BANK_DOCS.value
                        message = f"{analysis_text}\n\n{i18n.get('validation.document_not_meets_criteria', language)}"
                    else:
                        next_state = ConversationState.COMPLETED.value
                        message = f"{analysis_text}\n\n{i18n.get('state.completed.partial', language)}"
                
                return {
                    "message": message,
                    "next_state": next_state,
                    "requires_file_upload": False,
                    "file_upload_type": None,
                    "converted_image": session_data.insurance_document_image if hasattr(session_data, 'insurance_document_image') else None
                }
            
            logger.info("Analyzing insurance document using new processor")
            
            # Create temporary file for processing
            with tempfile.NamedTemporaryFile(suffix=Path(filename).suffix, delete=False) as tmp_file:
                tmp_file.write(content)
                tmp_path = Path(tmp_file.name)
            
            try:
                # Process using new insurance processor
                insurance_processor = InsuranceDocumentProcessor()
                result = insurance_processor.process_single_file(tmp_path)
                
                # Save converted image for display
                file_ext = filename.lower().split('.')[-1]
                if file_ext == 'pdf':
                    # Look for converted PNG files in the output directory
                    try:
                        converted_dir = Path("converted_images")
                        if converted_dir.exists():
                            # Find the converted PNG file
                            png_files = list(converted_dir.glob(f"{tmp_path.stem}*.png"))
                            if png_files:
                                # Use the first page image
                                with open(png_files[0], 'rb') as img_file:
                                    session_data.insurance_document_image = base64.b64encode(img_file.read()).decode('utf-8')
                                logger.info(f"Loaded converted PNG image: {png_files[0]}")
                    except Exception as e:
                        logger.error(f"Error loading converted image: {e}")
                else:
                    # For non-PDF files, store the original image
                    session_data.insurance_document_image = base64.b64encode(content).decode('utf-8')
                
                # Extract data from result
                if result.get("status") == "success" and result.get("extracted_data"):
                    extracted_data = result["extracted_data"]
                    
                    # Format message with extracted data
                    analysis_text = "보험 문서 분석 결과:\n\n"
                    analysis_text += "**보험료 납입증명서 정보**\n"
                    analysis_text += f"- 보험계약자명: {extracted_data.get('보험계약자명', 'N/A')}\n"
                    analysis_text += f"- 보험 계약일: {extracted_data.get('보험 계약일', 'N/A')}\n"
                    # Format premium with thousands separator
                    premium_str = extracted_data.get('총납입보험료', 'N/A')
                    if premium_str != 'N/A':
                        try:
                            premium_num = int(str(premium_str).replace(',', '').replace('원', '').strip())
                            premium_formatted = f"{premium_num:,}원"
                        except:
                            premium_formatted = premium_str
                    else:
                        premium_formatted = 'N/A'
                    analysis_text += f"- 총납입보험료: {premium_formatted}\n"
                    analysis_text += f"- 보험사명: {extracted_data.get('보험사명', 'N/A')}\n"
                    analysis_text += f"- 발행일자: {extracted_data.get('발행일자', 'N/A')}\n"
                    
                    # Store extracted data in session
                    session_data.insurance_analysis = extracted_data
                    
                    # Comprehensive validation - check all requirements
                    is_valid = True
                    validation_errors = []
                    from datetime import datetime, timedelta
                    
                    # 1. Check premium (900,000원 이상)
                    premium_str = extracted_data.get("총납입보험료", "")
                    try:
                        # Extract numeric value
                        premium_num = int(premium_str.replace(",", "").replace("원", "").strip())
                        if premium_num < 900000:
                            is_valid = False
                            validation_errors.append(f"보험료 부족: {premium_str} (누적 납입 90만원 이상 필요)")
                    except:
                        logger.warning("Could not parse premium amount")
                        is_valid = False
                        validation_errors.append("보험료 확인 불가")
                    
                    # 2. Check issue date (5일 이내)
                    issue_date_str = extracted_data.get("발행일자", "")
                    if issue_date_str and issue_date_str != "N/A":
                        try:
                            # Parse various date formats
                            issue_date = None
                            for fmt in ["%Y.%m.%d", "%Y-%m-%d", "%Y년 %m월 %d일", "%Y/%m/%d"]:
                                try:
                                    issue_date = datetime.strptime(issue_date_str.strip(), fmt)
                                    break
                                except:
                                    continue
                            
                            if issue_date:
                                days_diff = (datetime.now() - issue_date).days
                                if days_diff > 5:
                                    is_valid = False
                                    validation_errors.append(f"발급일 초과: {days_diff}일 경과 (5일 이내 필요)")
                            else:
                                logger.warning(f"Could not parse issue date: {issue_date_str}")
                                validation_errors.append("발급일 확인 불가")
                        except Exception as e:
                            logger.warning(f"Error checking issue date: {e}")
                            validation_errors.append("발급일 확인 중 오류")
                    else:
                        validation_errors.append("발급일 정보 없음")
                    
                    # 3. Check policyholder name matches ID card name
                    policyholder_name = extracted_data.get("보험계약자명", "")
                    if policyholder_name and session_data.name:
                        # Simple name comparison (exact match)
                        if policyholder_name.strip() != session_data.name.strip():
                            is_valid = False
                            validation_errors.append(f"보험계약자명 불일치: {policyholder_name} (신분증: {session_data.name})")
                    else:
                        if not policyholder_name:
                            validation_errors.append("보험계약자명 정보 없음")
                        if not session_data.name:
                            validation_errors.append("신분증 이름 정보 없음")
                    
                    # 4. Check subscription period (6 months or more)
                    subscription_date_str = extracted_data.get("보험 계약일", "")
                    if subscription_date_str and subscription_date_str != "N/A":
                        try:
                            # Parse various date formats
                            subscription_date = None
                            for fmt in ["%Y년 %m월 %d일", "%Y.%m.%d", "%Y-%m-%d", "%Y/%m/%d"]:
                                try:
                                    subscription_date = datetime.strptime(subscription_date_str.strip(), fmt)
                                    break
                                except:
                                    continue
                            
                            if subscription_date:
                                # Check if 6 months have passed
                                six_months_ago = datetime.now() - timedelta(days=180)
                                if subscription_date > six_months_ago:
                                    is_valid = False
                                    days_subscribed = (datetime.now() - subscription_date).days
                                    months_subscribed = days_subscribed // 30
                                    validation_errors.append(f"가입기간 부족: {months_subscribed}개월 경과 (6개월 이상 필요)")
                            else:
                                logger.warning(f"Could not parse subscription date: {subscription_date_str}")
                                validation_errors.append("보험 계약일 확인 불가")
                        except Exception as e:
                            logger.warning(f"Error checking subscription date: {e}")
                            validation_errors.append("보험 계약일 확인 중 오류")
                    else:
                        validation_errors.append("보험 계약일 정보 없음")
                    
                    session_data.insurance_meets_criteria = is_valid
                    
                    # Add validation errors to message if any
                    if validation_errors:
                        analysis_text += "\n\n**검증 결과:**\n"
                        for error in validation_errors:
                            analysis_text += f"❌ {error}\n"
                    
                    # Determine next state
                    if is_valid:
                        next_state = ConversationState.COMPLETED.value
                        message = f"{analysis_text}\n{i18n.get('validation.document_meets_criteria', language)}"
                    else:
                        # Check document flow
                        if session_data.document_choice == "insurance":
                            next_state = ConversationState.BANK_DOCS.value
                            message = f"{analysis_text}\n\n{i18n.get('validation.document_not_meets_criteria', language)}"
                        else:
                            next_state = ConversationState.COMPLETED.value
                            message = f"{analysis_text}\n\n{i18n.get('state.completed.partial', language)}"
                    
                else:
                    # Processing failed
                    logger.error(f"Insurance document processing failed: {result.get('error', 'Unknown error')}")
                    message = i18n.get("error.document_analysis_failed", language)
                    next_state = ConversationState.INSURANCE_DOCS.value
                    
            finally:
                # Clean up temporary file
                if tmp_path.exists():
                    tmp_path.unlink()
            
            return {
                "message": message,
                "next_state": next_state,
                "requires_file_upload": False,
                "file_upload_type": None,
                "converted_image": session_data.insurance_document_image if hasattr(session_data, 'insurance_document_image') else None
            }
            
        except Exception as e:
            logger.error(f"Error analyzing insurance document: {e}")
            return {
                "message": i18n.get("error.document_analysis_failed", language),
                "next_state": ConversationState.INSURANCE_DOCS.value,
                "requires_file_upload": True,
                "file_upload_type": "insurance_doc"
            }
    
    def _format_birth_date(self, birth_date: str) -> str:
        """Format birth date string"""
        if len(birth_date) != 6:
            return ""
        
        year = birth_date[:2]
        month = birth_date[2:4]
        day = birth_date[4:6]
        
        # Determine century
        if year.startswith('0'):
            full_year = f"20{year}"
        else:
            full_year = f"19{year}"
        
        return f"생년월일: {full_year}년 {month}월 {day}일"
    
    async def process_file_upload(self, session_id: str, file_type: str, file: UploadFile,
                                 session_data: ApplicationData) -> Dict[str, Any]:
        """Main entry point for file processing"""
        # Read file content
        content = await file.read()
        
        # Validate file
        is_valid, error_msg = validators.validate_file_upload(
            content, file.filename, 
            allowed_extensions=['jpg', 'jpeg', 'png', 'pdf']
        )
        
        if not is_valid:
            raise InvalidFileException(file_type, error_msg)
        
        language = session_data.language or 'ko'
        
        # Route to appropriate handler
        if file_type == "id_card":
            return await self.handle_id_card_upload(content, session_data, language, session_id)
        elif file_type == "selfie":
            return await self.handle_selfie_upload(content, session_data, language)
        elif file_type == "bank_doc" or file_type == "bank_statement":
            return await self.handle_bank_document_upload(content, file.filename, session_data, language)
        elif file_type == "insurance_doc" or file_type == "insurance_certificate":
            return await self.handle_insurance_document_upload(content, file.filename, session_data, language)
        else:
            raise InvalidFileException(file_type, "Unknown file type")