import React from 'react';
import { Message } from '../../types';
import { MessageItem } from './MessageItem';
import { LoadingIndicator } from './LoadingIndicator';
import { colors } from '../../styles/constants';

interface ChatInterfaceProps {
  customerName: string | any;
  messages: Message[];
  isLoading: boolean;
  isUploading: boolean;
  onOptionClick: (option: string) => void;
}

export const ChatInterface: React.FC<ChatInterfaceProps> = ({ 
  customerName,
  messages, 
  isLoading, 
  isUploading, 
  onOptionClick 
}) => {
  return (
    <div className="message-list">
    {/* <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-4" style={{ backgroundColor: colors.background }} >
      {messages.length === 0 && (
        <div className="flex items-center justify-center h-full">
          <div className="text-center">
            <div className="w-20 h-20 bg-gradient-to-br from-purple-100 to-blue-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <svg 
                className="w-10 h-10" 
                fill="none" 
                stroke="currentColor" 
                viewBox="0 0 24 24"
                style={{ color: colors.primary }}
              >
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
              </svg>
            </div>
            <p className="text-gray-500">대화를 시작해보세요!</p>
          </div>
        </div>
      )} */}
      
      {messages.map((message, index) => (
        <MessageItem 
          key={index} 
          customerName={customerName}
          message={message} 
          onOptionClick={onOptionClick}
        />
      ))}
      
      {(isLoading || isUploading) && <LoadingIndicator />}
    </div>
  );
};