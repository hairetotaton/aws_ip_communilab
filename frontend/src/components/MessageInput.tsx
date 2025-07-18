import React, { useState } from 'react';
import AttachFileIcon from './icons/AttachFileIcon';
import SendIcon from './icons/SendIcon';

interface MessageInputProps {
  onSendMessage: (text: string) => void;
  disabled: boolean;
  chatStarted: boolean;
  variant?: 'default' | 'welcome';
}

export const MessageInput: React.FC<MessageInputProps> = ({ onSendMessage, disabled, chatStarted, variant = 'default' }) => {
  const [text, setText] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (text.trim() && !disabled) {
      onSendMessage(text);
      setText('');
    }
  };

  const getPlaceholderText = () => {
    if (!chatStarted) {
      return "안녕하세요! taptapO 카드 신청을 도와드리겠습니다. 대한민국 국민이신가요?";
    }
    if (disabled) {
      return "AI가 답변을 생각중입니다...";
    }
    return "메시지를 입력하세요...";
  };

  const containerClasses = variant === 'default'
    ? "w-full bg-white/50 backdrop-blur-sm border-t border-[#E1E2FF]/50 p-4 flex-shrink-0"
    : "w-full p-4";

  return (
    <div className={containerClasses}>
      <form onSubmit={handleSubmit} className="w-full max-w-7xl mx-auto flex items-center gap-4">
        <div className="flex-1 relative">
          <input
            type="text"
            value={text}
            onChange={(e) => setText(e.target.value)}
            disabled={disabled}
            placeholder={getPlaceholderText()}
            className="w-full h-[57px] bg-white border border-[#A5A6F6] rounded-[10px] pl-12 pr-4 text-sm text-gray-800 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-[#5D5FEF] disabled:bg-gray-100"
          />
          <button type="button" className="absolute left-3 top-1/2 -translate-y-1/2 text-[#5D5FEF] hover:bg-gray-100 rounded-full p-1.5 transition-colors disabled:text-gray-400" disabled={disabled}>
            <AttachFileIcon />
          </button>
        </div>
        <button
          type="submit"
          disabled={disabled || !text.trim()}
          className="w-10 h-10 bg-[#5D5FEF] rounded-[10px] flex items-center justify-center flex-shrink-0 disabled:bg-gray-400 disabled:cursor-not-allowed hover:bg-opacity-90 transition-all transform enabled:hover:scale-105"
        >
          <SendIcon />
        </button>
      </form>
    </div>
  );
};