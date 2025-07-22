import { createUserUploadMessage } from './messageFactory';

export const processFileUpload = async (file: File, fileType: string) => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('file_type', fileType);

  // Create preview
  const imageUrl = await fileToDataUrl(file);
  
  // Generate appropriate message based on file type
  const uploadMessage = createUserUploadMessage(
    getUploadMessage(fileType),
    imageUrl,
    file.name,
    file
  );

  return { formData, uploadMessage };
};

export const fileToDataUrl = (file: File): Promise<string> => {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onloadend = () => resolve(reader.result as string);
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
};

export const getUploadMessage = (fileType: string): string => {
  const messages: Record<string, string> = {
    'id_card': '신분증을 업로드했습니다.',
    'selfie': '웹캠으로 촬영한 사진입니다.',
    'bank_doc': '은행 서류를 업로드했습니다.',
    'insurance_doc': '보험 서류를 업로드했습니다.'
  };
  
  return messages[fileType] || `${fileType} 파일을 업로드했습니다.`;
};

export const getFileUploadButtonText = (fileType: string): string => {
  const texts: Record<string, string> = {
    'id_card': '신분증 사진 선택',
    'selfie': '셀피 사진 선택',
    'bank_doc': '은행 서류 선택',
    'insurance_doc': '보험 서류 선택'
  };
  
  return texts[fileType] || '파일 선택';
};