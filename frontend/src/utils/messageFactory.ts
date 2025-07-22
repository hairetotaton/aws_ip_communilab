import { Message, MessageRole } from '../types';

export const createUserMessage = (content: string): Message => ({
  role: MessageRole.USER,
  content,
  timestamp: new Date()
});

export const createAssistantMessage = (
  content: string, 
  options?: string[], 
  requiresFileUpload?: boolean,
  fileUploadType?: string
): Message => ({
  role: MessageRole.ASSISTANT,
  content,
  timestamp: new Date(),
  options,
  requiresFileUpload,
  fileUploadType
});

export const createUserUploadMessage = (
  message: string,
  imageUrl: string,
  imageAlt: string,
  uploadedFile?: File
): Message => ({
  role: MessageRole.USER,
  content: '',
  timestamp: new Date(),
  uploadedFile,
  userUpload: {
    message,
    imageUrl,
    imageAlt
  }
});

export const createErrorMessage = (error: any): Message => {
  const errorDetail = error.response?.data?.detail || error.message || '알 수 없는 오류';
  return {
    role: MessageRole.ASSISTANT,
    content: `죄송합니다. 오류가 발생했습니다: ${errorDetail}. 다시 시도해주세요.`,
    timestamp: new Date()
  };
};