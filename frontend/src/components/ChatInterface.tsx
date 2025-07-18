import React from 'react';
import { Message, MessageRole } from '../types';
import UserIcon from './icons/UserIcon';

interface ChatInterfaceProps {
  messages: Message[];
  isLoading: boolean;
  isUploading: boolean;
  onOptionClick: (option: string) => void;
}

// Bot Icon Component - Blue circle with AI
const BotAvatar: React.FC = () => (
  <div className="w-8 h-8 md:w-10 md:h-10 rounded-full bg-[#4446F0] flex items-center justify-center text-white text-xs font-bold">
    AI
  </div>
);

// User Icon Component  
const UserAvatar: React.FC = () => (
  <div className="w-8 h-8 md:w-10 md:h-10 rounded-full bg-[#7879F1] flex items-center justify-center text-white">
    <UserIcon />
  </div>
);

// Card-based message component for bot messages
const BotMessageCard: React.FC<{ message: Message; onOptionClick: (option: string) => void }> = ({ message, onOptionClick }) => {
  // Check if message contains stage 1 welcome content
  const isStage1Welcome = message.content.includes('신분증을 촬영하여 업로드해주세요') || 
                          message.content.includes('신분증 사진을 먼저 업로드 해주세요');
  
  // Check if this is stage 2 face auth
  const isStage2FaceAuth = message.content.includes('본인 확인을 위한 사진') || 
                           message.content.includes('셀피를');
  
  if (isStage1Welcome) {
    // Stage 1 Welcome Message with Card Info
    return (
      <div className="flex items-start gap-3">
        <BotAvatar />
        <div className="flex-1 space-y-4">
          {/* Card Info Message */}
          <div className="border border-[#E1E2FF] rounded-lg p-4 bg-white">
            <div className="flex gap-4">
              <div className="w-24 h-16 bg-gradient-to-br from-purple-100 to-blue-100 rounded flex items-center justify-center">
                <span className="text-sm font-bold text-gray-700">taptap O</span>
              </div>
              <div className="flex-1">
                <h4 className="font-bold text-gray-800">taptap O 카드</h4>
                <p className="text-sm text-gray-600">해외 결제 수수료 0%</p>
                <p className="text-xs text-[#A5A6F6] mt-1">연회비 없음</p>
              </div>
            </div>
          </div>
          
          {/* Upload Request Message */}
          <div className="text-gray-800">
            <p className="text-sm">신분증 사진을 먼저 업로드 해주세요</p>
          </div>
          
          {/* Follow-up Questions */}
          <div className="border border-[#E1E2FF] rounded-lg p-4 bg-white">
            <p className="text-sm font-semibold text-gray-800 mb-2">인정되는 신분증:</p>
            <ul className="text-sm text-gray-600 space-y-1">
              <li>• 주민등록증</li>
              <li>• 운전면허증</li>
              <li>• 여권</li>
            </ul>
          </div>
          
          {/* File Upload Button */}
          {message.requiresFileUpload && (
            <button
              className="w-full px-4 py-3 bg-[#5D5FEF] text-white rounded-[10px] text-sm font-medium hover:bg-[#4a4bc8] transition-colors flex items-center justify-center gap-2"
              onClick={() => (document.querySelector('input[type="file"]') as HTMLInputElement)?.click()}
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
              </svg>
              신분증 사진 선택
            </button>
          )}
        </div>
      </div>
    );
  }
  
  // Stage 2 Face Auth Message with Options
  if (isStage2FaceAuth && message.requiresFileUpload && message.fileUploadType === 'selfie') {
    return (
      <div className="flex items-start gap-3">
        <BotAvatar />
        <div className="flex-1 space-y-4">
          {/* Main message */}
          <div className="border border-[#E1E2FF] rounded-lg p-4 bg-white">
            <p className="text-sm text-gray-800 whitespace-pre-wrap">{message.content}</p>
          </div>
          
          {/* Face auth options */}
          <div className="border border-[#E1E2FF] rounded-lg p-4 bg-white space-y-3">
            <p className="text-sm font-semibold text-gray-800">본인 확인 방법을 선택해주세요:</p>
            
            <div className="space-y-2">
              {/* Webcam option */}
              <button
                onClick={() => onOptionClick('webcam')}
                className="w-full px-4 py-3 border border-[#E1E2FF] bg-white text-gray-800 rounded-[10px] text-sm hover:bg-gray-50 transition-colors flex items-center gap-3"
              >
                <div className="w-10 h-10 bg-[#F0F0FF] rounded-full flex items-center justify-center">
                  <svg className="w-5 h-5 text-[#5D5FEF]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 9a2 2 0 012-2h.93a2 2 0 001.664-.89l.812-1.22A2 2 0 0110.07 4h3.86a2 2 0 011.664.89l.812 1.22A2 2 0 0018.07 7H19a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V9z" />
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 13a3 3 0 11-6 0 3 3 0 016 0z" />
                  </svg>
                </div>
                <div className="text-left">
                  <p className="font-medium">웹캠으로 촬영하기</p>
                  <p className="text-xs text-gray-500">실시간으로 사진을 촬영합니다</p>
                </div>
              </button>
              
              {/* File upload option */}
              <button
                onClick={() => (document.querySelector('input[type="file"]') as HTMLInputElement)?.click()}
                className="w-full px-4 py-3 border border-[#E1E2FF] bg-white text-gray-800 rounded-[10px] text-sm hover:bg-gray-50 transition-colors flex items-center gap-3"
              >
                <div className="w-10 h-10 bg-[#F0F0FF] rounded-full flex items-center justify-center">
                  <svg className="w-5 h-5 text-[#5D5FEF]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                  </svg>
                </div>
                <div className="text-left">
                  <p className="font-medium">파일 업로드하기</p>
                  <p className="text-xs text-gray-500">갤러리에서 사진을 선택합니다</p>
                </div>
              </button>
            </div>
          </div>
          
          {/* Instructions */}
          <div className="border border-[#FFE4B5] bg-[#FFF9F0] rounded-lg p-3">
            <p className="text-xs text-[#D97706]">💡 얼굴이 선명하게 나온 정면 사진을 사용해주세요.</p>
          </div>
        </div>
      </div>
    );
  }
  
  // Regular bot message
  return (
    <div className="flex items-start gap-3">
      <BotAvatar />
      <div className="flex-1">
        <div className="border border-[#E1E2FF] rounded-lg p-4 bg-white">
          <p className="text-sm text-gray-800 whitespace-pre-wrap">{message.content}</p>
        </div>
        
        {/* File Upload Request */}
        {message.requiresFileUpload && (
          <button
            className="mt-3 px-4 py-2.5 bg-[#5D5FEF] text-white rounded-[10px] text-sm font-medium hover:bg-[#4a4bc8] transition-colors flex items-center gap-2"
            onClick={() => (document.querySelector('input[type="file"]') as HTMLInputElement)?.click()}
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
            </svg>
            {message.fileUploadType === 'id_card' && '신분증 사진 선택'}
            {message.fileUploadType === 'selfie' && '셀피 사진 선택'}
            {message.fileUploadType === 'bank_doc' && '은행 서류 선택'}
            {message.fileUploadType === 'insurance_doc' && '보험 서류 선택'}
          </button>
        )}
        
        {/* Options Buttons */}
        {message.options && message.options.length > 0 && (
          <div className="mt-3 flex gap-2 flex-wrap">
            {message.options.map((option, idx) => (
              <button
                key={idx}
                onClick={() => onOptionClick(option)}
                className="px-4 py-2 border border-[#E1E2FF] bg-white text-gray-800 rounded-[10px] text-sm hover:bg-gray-50 transition-colors"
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

const MessageItem: React.FC<{ message: Message; onOptionClick: (option: string) => void }> = ({ message, onOptionClick }) => {
  const isUser = message.role === MessageRole.USER;
  
  console.log('Rendering message:', message);
  
  if (isUser) {
    // User message or upload
    return (
      <div className="flex items-start gap-3 justify-end">
        <div className="max-w-md">
          {message.userUpload ? (
            // User upload message with image
            <div className="bg-[#7879F1] text-white rounded-[10px] rounded-br-none p-4">
              <p className="text-sm mb-2">{message.userUpload.message}</p>
              <img 
                src={message.userUpload.imageUrl} 
                alt={message.userUpload.imageAlt} 
                className="rounded border-2 border-white"
                style={{ width: '106px', height: 'auto' }}
              />
            </div>
          ) : (
            // Regular user message
            <div className="bg-[#7879F1] text-white rounded-[10px] rounded-br-none px-4 py-3">
              <p className="text-sm">{message.content}</p>
            </div>
          )}
        </div>
        <UserAvatar />
      </div>
    );
  }
  
  // Bot message - use card-based design
  return <BotMessageCard message={message} onOptionClick={onOptionClick} />;
};

const LoadingIndicator: React.FC = () => (
  <div className="flex items-start gap-3">
    <BotAvatar />
    <div className="border border-[#E1E2FF] rounded-lg px-4 py-3 bg-white">
      <div className="flex space-x-2">
        <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></div>
        <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
        <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
      </div>
    </div>
  </div>
);

export const ChatInterface: React.FC<ChatInterfaceProps> = ({ 
  messages, 
  isLoading, 
  isUploading, 
  onOptionClick 
}) => {
  return (
    <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-4 bg-[#FDFDFF]">
      {messages.length === 0 && (
        <div className="flex items-center justify-center h-full">
          <div className="text-center">
            <div className="w-20 h-20 bg-gradient-to-br from-purple-100 to-blue-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <svg className="w-10 h-10 text-[#5D5FEF]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
              </svg>
            </div>
            <p className="text-gray-500">대화를 시작해보세요!</p>
          </div>
        </div>
      )}
      
      {messages.map((message, index) => (
        <MessageItem 
          key={index} 
          message={message} 
          onOptionClick={onOptionClick}
        />
      ))}
      
      {(isLoading || isUploading) && <LoadingIndicator />}
    </div>
  );
};