import React from 'react';
import { Message, ConversationState } from '../../types';
import { BotAvatar } from '../common/BotAvatar';
import { FileUploadButton } from './FileUploadButton';
import { colors, borderRadius } from '../../styles/constants';
import { getFileUploadButtonText } from '../../utils/fileUpload';

interface BotMessageCardProps {
  message: Message;
  onOptionClick: (option: string) => void;
}

export const BotMessageCard: React.FC<BotMessageCardProps> = ({ message, onOptionClick }) => {
  // Check for Stage 1 (ID Upload) - only show for ID_UPLOAD state with system intro
  const isStage1Welcome = message.conversationState === ConversationState.ID_UPLOAD && 
                          ((message.content.includes('신분증을 촬영하여 업로드해주세요') || 
                          message.content.includes('신분증 사진을 먼저 업로드 해주세요') ||
                          message.content.includes('请上传您的身份证照片')) &&
                          (message.content.includes('안녕하세요! 삼성카드') ||
                          message.content.includes('신용카드 신청을 도와드리겠습니다') ||
                          message.content.includes('欢迎使用三星')));
  
  const isStage2FaceAuth = (message.content.includes('본인 확인을 위한 사진') || 
                            message.content.includes('셀피를') ||
                            message.content.includes('본인 확인을 위한 사진을 제공해주세요') ||
                            message.content.includes('面部照片')) &&
                           !message.content.includes('성공') &&
                           !message.content.includes('실패') &&
                           message.requiresFileUpload === true;
  
  // Temporary debug logging
  if (message.content.includes('본인 확인') || message.content.includes('사진')) {
    // console.log('🔍 Face Auth Debug:', {
    //   content: message.content,
    //   isStage2FaceAuth,
    //   requiresFileUpload: message.requiresFileUpload,
    //   fileUploadType: message.fileUploadType,
    //   shouldShowOptions: isStage2FaceAuth
    // });
  }
  
  if (isStage1Welcome) {
    return <Stage1WelcomeCard message={message} />;
  }
  
  if (isStage2FaceAuth) {
    return <Stage2FaceAuthCard message={message} onOptionClick={onOptionClick} />;
  }
  
  return <RegularBotMessage message={message} onOptionClick={onOptionClick} />;
};

const Stage1WelcomeCard: React.FC<{ message: Message }> = ({ message }) => {
  // Check if message contains system introduction or is a combined message
  const hasSystemIntro = message.content.includes('안녕하세요!') || 
                        message.content.includes('欢迎使用') ||
                        message.content.includes('신용카드 신청을 도와드리겠습니다');
  
  // Parse message parts
  let systemIntro = '';
  let idUploadMessage = '';
  
  if (hasSystemIntro) {
    // Try to split the combined message
    const content = message.content;
    
    // Look for where the ID upload instruction starts
    const uploadStart = content.indexOf('신분증을 촬영하여 업로드해주세요');
    const uploadStartZh = content.indexOf('请上传您的身份证照片');
    
    if (uploadStart !== -1) {
      // Korean message
      systemIntro = content.substring(0, uploadStart).trim();
      idUploadMessage = content.substring(uploadStart).trim();
    } else if (uploadStartZh !== -1) {
      // Chinese message
      systemIntro = content.substring(0, uploadStartZh).trim();
      idUploadMessage = content.substring(uploadStartZh).trim();
    } else {
      // Fallback: split by common patterns
      const lines = content.split('\n');
      const uploadLineIndex = lines.findIndex(line => 
        line.includes('신분증을 촬영하여') || 
        line.includes('请上传您的身份证')
      );
      
      if (uploadLineIndex !== -1) {
        systemIntro = lines.slice(0, uploadLineIndex).join('\n').trim();
        idUploadMessage = lines.slice(uploadLineIndex).join('\n').trim();
      } else {
        // Last resort: use entire content as system intro
        systemIntro = content;
      }
    }
  } else {
    // No system intro, just ID upload message
    idUploadMessage = message.content;
  }
  
  return (
    <div className="message-bubble-container ai">
      <BotAvatar />
      <div className="message-content-wrapper ai space-y-4">
        {/* System Introduction Message */}
        {hasSystemIntro && systemIntro && (
          <div 
            className="message-bubble ai"
            style={{ 
              borderColor: colors.primaryBorder,
              borderRadius: borderRadius.lg,
              animation: 'fadeIn 0.5s ease-in'
            }}
          >
            <p className="message-text">{systemIntro}</p>
          </div>
        )}
        
        {/* Card Display */}
        <div 
          className="message-bubble ai"
          style={{ 
            borderColor: colors.primaryBorder,
            borderRadius: borderRadius.lg,
            animationDelay: hasSystemIntro ? '0.5s' : '0s',
            animationFillMode: 'backwards'
          }}
        >
          <div className="message-text flex gap-4">
            <div className="w-24 h-16 bg-gradient-to-br from-purple-100 to-blue-100 rounded flex items-center justify-center">
              <span className="text-sm font-bold text-gray-700">taptap O</span>
            </div>
            <div className="flex-1">
              <h4 className="font-bold text-gray-800">taptap O 카드</h4>
              <p className="text-xs text-gray-600">데일리 할인 카드</p>
              <p className="text-xs mt-1" style={{ color: colors.primaryLighter }}>연회비 1만원</p>
            </div>
          </div>
        </div>
        
        {/* ID Upload Message */}
        <div 
          className="message-bubble ai animate-fadeIn"
          style={{
            animationDelay: hasSystemIntro ? '0.8s' : '0.3s',
            animationFillMode: 'backwards'
          }}
        >
          <p className="message-text text-sm whitespace-pre-wrap">{idUploadMessage || '신분증 사진을 먼저 업로드 해주세요'}</p>
        </div>
        
        {/* Accepted IDs */}
        <div 
          className="message-bubble ai animate-fadeIn"
          style={{ 
            borderColor: colors.primaryBorder,
            borderRadius: borderRadius.lg,
            animationDelay: hasSystemIntro ? '1.1s' : '0.6s',
            animationFillMode: 'backwards'
          }}
        >
          <p className="message-text font-semibold text-gray-800 mb-2" style={{ marginBottom: '0.5rem' }}>인정되는 신분증:</p>
          <ul className="message-text text-gray-600 space-y-1">
            <li>• 주민등록증</li>
            <li>• 운전면허증</li>
            <li>• 여권</li>
          </ul>
        </div>
        
        {/* File Upload Button */}
        {message.requiresFileUpload && (
          <div 
            className="animate-fadeIn"
            style={{
              animationDelay: hasSystemIntro ? '1.4s' : '0.9s',
              animationFillMode: 'backwards'
            }}
          >
            <FileUploadButton 
              fileType={message.fileUploadType!}
              fullWidth
              variant="primary"
            />
          </div>
        )}
      </div>
    </div>
  );
};

const Stage2FaceAuthCard: React.FC<{ message: Message; onOptionClick: (option: string) => void }> = ({ message, onOptionClick }) => (
  <div className="message-bubble-container">
    <BotAvatar />
    <div className="message-content-wrapper ai space-y-4">
      <div 
        className="message-bubble aiborder rounded-lg p-4 bg-white"
        style={{ 
          borderColor: colors.primaryBorder,
          borderRadius: borderRadius.lg 
        }}
      >
        <p className="message-text text-sm text-gray-800 whitespace-pre-wrap">{message.content}</p>
      </div>
      
      <div 
        className="border rounded-lg p-4 bg-white space-y-3"
        style={{ 
          borderColor: colors.primaryBorder,
          borderRadius: borderRadius.lg 
        }}
      >
        <p className="text-sm font-semibold text-gray-800">본인 확인 방법을 선택해주세요:</p>
        
        <div className="space-y-2">
          <button
            onClick={() => onOptionClick('webcam')}
            className="w-full px-4 py-3 border bg-white text-gray-800 text-sm hover:bg-gray-50 transition-colors flex items-center gap-3"
            style={{ 
              borderColor: colors.primaryBorder,
              borderRadius: borderRadius.lg 
            }}
          >
            <div 
              className="w-10 h-10 rounded-full flex items-center justify-center"
              style={{ backgroundColor: '#F0F0FF' }}
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" style={{ color: colors.primary }}>
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 9a2 2 0 012-2h.93a2 2 0 001.664-.89l.812-1.22A2 2 0 0110.07 4h3.86a2 2 0 011.664.89l.812 1.22A2 2 0 0018.07 7H19a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V9z" />
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 13a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
            </div>
            <div className="text-left">
              <p className="message-text">웹캠으로 촬영하기</p>
              <p className="text-xs text-gray-500">실시간으로 사진을 촬영합니다</p>
            </div>
          </button>
          
          <button
            onClick={() => (document.querySelector('input[type="file"]') as HTMLInputElement)?.click()}
            className="w-full px-4 py-3 border bg-white text-gray-800 text-sm hover:bg-gray-50 transition-colors flex items-center gap-3"
            style={{ 
              borderColor: colors.primaryBorder,
              borderRadius: borderRadius.lg 
            }}
          >
            <div 
              className="w-10 h-10 rounded-full flex items-center justify-center"
              style={{ backgroundColor: '#F0F0FF' }}
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" style={{ color: colors.primary }}>
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
              </svg>
            </div>
            <div className="text-left">
              <p className="message-text">파일 업로드하기</p>
              <p className="text-xs text-gray-500">갤러리에서 사진을 선택합니다</p>
            </div>
          </button>
        </div>
      </div>
      
      <div className="border border-[#FFE4B5] bg-[#FFF9F0] rounded-lg p-3">
        <p className="text-xs text-[#D97706]">💡 얼굴이 선명하게 나온 정면 사진을 사용해주세요.</p>
      </div>
    </div>
  </div>
);

const RegularBotMessage: React.FC<{ message: Message; onOptionClick: (option: string) => void }> = ({ message, onOptionClick }) => {
  // Check if this is a selfie upload request
  const isSelfieUpload = message.requiresFileUpload && message.fileUploadType === 'selfie';
  
  return (
    <div className="message-bubble-container ai flex items-start gap-3">
      <BotAvatar />
      <div className="message-content-wrapper flex-1">
        <div 
          className="`message-bubble border rounded-lg p-4 bg-white"
          style={{ 
            borderColor: colors.primaryBorder,
            borderRadius: borderRadius.lg 
          }}
        >
          <p className="message-text whitespace-pre-wrap">{message.content}</p>
        </div>
        
        {message.requiresFileUpload && !isSelfieUpload && (
          <div className="mt-3">
            <FileUploadButton 
              fileType={message.fileUploadType!}
              variant="primary"
            />
          </div>
        )}
        
        {isSelfieUpload && (
          <div className="mt-3 space-y-2">
            <button
              onClick={() => onOptionClick('webcam')}
              className="w-full px-4 py-3 border bg-white text-gray-800 text-sm hover:bg-gray-50 transition-colors flex items-center gap-3"
              style={{ 
                borderColor: colors.primaryBorder,
                borderRadius: borderRadius.lg 
              }}
            >
              <div 
                className="w-10 h-10 rounded-full flex items-center justify-center"
                style={{ backgroundColor: '#F0F0FF' }}
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" style={{ color: colors.primary }}>
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 9a2 2 0 012-2h.93a2 2 0 001.664-.89l.812-1.22A2 2 0 0110.07 4h3.86a2 2 0 011.664.89l.812 1.22A2 2 0 0018.07 7H19a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V9z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 13a3 3 0 11-6 0 3 3 0 016 0z" />
                </svg>
              </div>
              <span className="message-text">웹캠 사진</span>
            </button>
            
            <button
              onClick={() => (document.querySelector('input[type="file"]') as HTMLInputElement)?.click()}
              className="w-full px-4 py-3 border bg-white text-gray-800 text-sm hover:bg-gray-50 transition-colors flex items-center gap-3"
              style={{ 
                borderColor: colors.primaryBorder,
                borderRadius: borderRadius.lg 
              }}
            >
              <div 
                className="w-10 h-10 rounded-full flex items-center justify-center"
                style={{ backgroundColor: '#F0F0FF' }}
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" style={{ color: colors.primary }}>
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                </svg>
              </div>
              <span className="message-text">사진 업로드</span>
            </button>
          </div>
        )}
        
        {message.options && message.options.length > 0 && (
          <div className="mt-3 flex gap-2 flex-wrap">
            {message.options.map((option, idx) => (
              <button
                key={idx}
                onClick={() => onOptionClick(option)}
                className="px-4 py-2 border bg-white message-text hover:bg-gray-50 transition-colors"
                style={{ 
                  borderColor: colors.primaryBorder,
                  borderRadius: borderRadius.lg 
                }}
              >
                {option}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};