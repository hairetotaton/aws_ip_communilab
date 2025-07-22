import React, { useState } from 'react';
import AttachFileIcon from './icons/AttachFileIcon';
import SendIcon from './icons/SendIcon';
import { colors, borderRadius, spacing } from '../styles/constants';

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
    ? `w-full bg-white/50 backdrop-blur-sm border-t flex-shrink-0`
    : "w-full";
  
  const containerStyle = {
    borderColor: `${colors.primaryBorder}50`,
    padding: spacing.md
  };

  return (
    <div className={containerClasses} style={variant === 'default' ? containerStyle : { padding: spacing.md }}>
      <form onSubmit={handleSubmit} className="w-full max-w-7xl mx-auto flex items-center gap-4">
        <div className="flex-1 relative">
          <input
            type="text"
            value={text}
            onChange={(e) => setText(e.target.value)}
            disabled={disabled}
            placeholder={getPlaceholderText()}
            className="w-full h-[57px] bg-white border pl-12 pr-4 text-sm text-gray-800 placeholder:text-gray-400 focus:outline-none focus:ring-2 disabled:bg-gray-100"
            style={{
              borderColor: colors.primaryLighter,
              borderRadius: borderRadius.lg,
              '--tw-ring-color': colors.primary
            } as React.CSSProperties}
          />
          <button 
            type="button" 
            className="absolute left-3 top-1/2 -translate-y-1/2 hover:bg-gray-100 rounded-full p-1.5 transition-colors disabled:text-gray-400" 
            style={{ color: disabled ? undefined : colors.primary }}
            disabled={disabled}
          >
            <AttachFileIcon />
          </button>
        </div>
        <button
          type="submit"
          disabled={disabled || !text.trim()}
          className="w-10 h-10 flex items-center justify-center flex-shrink-0 disabled:bg-gray-400 disabled:cursor-not-allowed hover:bg-opacity-90 transition-all transform enabled:hover:scale-105"
          style={{
            backgroundColor: disabled || !text.trim() ? undefined : colors.primary,
            borderRadius: borderRadius.lg
          }}
        >
          <SendIcon />
        </button>
      </form>
    </div>
  );
};