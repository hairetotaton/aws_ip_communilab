import { useState, useRef, useCallback } from 'react';
import axios from 'axios';
import { Message, MessageRole } from '../types';
import { processFileUpload } from '../utils/fileUpload';
import { createUserUploadMessage } from '../utils/messageFactory';

interface UseFileUploadProps {
  sessionId: string;
  onUploadComplete: (response: any) => void;
  onMessage: (message: Message) => void;
  onApplicationDataUpdate: (data: any) => void;
}

export const useFileUpload = ({ 
  sessionId, 
  onUploadComplete, 
  onMessage,
  onApplicationDataUpdate 
}: UseFileUploadProps) => {
  const [isUploading, setIsUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const extractApplicationData = useCallback((message: string) => {
    // Extract name from ID verification message
    if (message.includes('님의 신분증이 확인되었습니다')) {
      const nameMatch = message.match(/(.+)님의 신분증이 확인되었습니다/);
      if (nameMatch && nameMatch[1]) {
        onApplicationDataUpdate({ userName: nameMatch[1] });
      }
      
      // Extract birth date if present
      const birthMatch = message.match(/생년월일: (\d{4})년 (\d{2})월 (\d{2})일/);
      if (birthMatch) {
        const fullYear = birthMatch[1];
        const birthDate = `${fullYear}${birthMatch[2]}${birthMatch[3]}`;
        onApplicationDataUpdate({ birthDate });
      }
    }
  }, [onApplicationDataUpdate]);

  const uploadFile = useCallback(async (file: File, fileType: string) => {
    setIsUploading(true);

    try {
      const { formData, uploadMessage } = await processFileUpload(file, fileType);
      
      // Check if it's a PDF file
      const isPDF = file.name.toLowerCase().endsWith('.pdf');
      
      // Show upload message with preview (for non-PDF files)
      if (!isPDF) {
        onMessage(uploadMessage);
      }

      // Send to backend
      const response = await axios.post(
        `${process.env.REACT_APP_API_URL || 'http://localhost:8000'}/upload/${sessionId}`, 
        formData,
        {
          headers: {
            'Content-Type': 'multipart/form-data',
          },
        }
      );

      // For PDF files, create upload message with converted image from backend
      if (isPDF && response.data.converted_image) {
        const pdfUploadMessage = createUserUploadMessage(
          uploadMessage.content,
          `data:image/png;base64,${response.data.converted_image}`,
          file.name,
          file
        );
        onMessage(pdfUploadMessage);
      } else if (isPDF) {
        // If no converted image, show original message
        onMessage(uploadMessage);
      }

      // Add assistant response
      const assistantMessage: Message = {
        role: MessageRole.ASSISTANT,
        content: response.data.message,
        timestamp: new Date(),
        requiresFileUpload: response.data.requires_file_upload,
        fileUploadType: response.data.file_upload_type
      };
      
      onMessage(assistantMessage);
      extractApplicationData(response.data.message);
      onUploadComplete(response.data);

      return response.data;
    } catch (error) {
      console.error('Failed to upload file:', error);
      const errorMessage: Message = {
        role: MessageRole.ASSISTANT,
        content: '파일 업로드 중 오류가 발생했습니다. 다시 시도해주세요.',
        timestamp: new Date()
      };
      onMessage(errorMessage);
      throw error;
    } finally {
      setIsUploading(false);
      // Reset file input
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  }, [sessionId, onMessage, onUploadComplete, extractApplicationData]);

  const handleFileSelect = useCallback(async (event: React.ChangeEvent<HTMLInputElement>, fileType: string) => {
    const file = event.target.files?.[0];
    if (!file) return;

    return uploadFile(file, fileType);
  }, [uploadFile]);

  const uploadWebcamImage = useCallback(async (imageBlob: Blob) => {
    const file = new File([imageBlob], 'selfie.jpg', { type: 'image/jpeg' });
    return uploadFile(file, 'selfie');
  }, [uploadFile]);

  const triggerFileInput = useCallback(() => {
    fileInputRef.current?.click();
  }, []);

  return {
    isUploading,
    fileInputRef,
    handleFileSelect,
    uploadWebcamImage,
    triggerFileInput
  };
};