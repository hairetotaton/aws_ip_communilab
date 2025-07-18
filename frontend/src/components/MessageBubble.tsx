import React from 'react';
import './MessageBubble.css';
import { Message, MessageRole } from '../types';

interface MessageBubbleProps {
  message: Message;
  onOptionClick?: (option: string) => void;
}

const MessageBubble: React.FC<MessageBubbleProps> = ({ message, onOptionClick }) => {
  const isUser = message.role === MessageRole.USER;

  return (
    <div className={`message-bubble-wrapper ${isUser ? 'user' : 'assistant'}`}>
      <div className={`message-bubble ${isUser ? 'user' : 'assistant'}`}>
        <div className="message-content">
          {message.content.split('\n').map((line, index) => (
            <p key={index}>{line}</p>
          ))}
        </div>
        
        
        {message.options && message.options.length > 0 && (
          <div className="message-options">
            {message.options.map((option, index) => (
              <button
                key={index}
                className="option-button"
                onClick={() => onOptionClick && onOptionClick(option)}
              >
                {option}
              </button>
            ))}
          </div>
        )}
        
        <div className="message-time">
          {message.timestamp.toLocaleTimeString('ko-KR', { 
            hour: '2-digit', 
            minute: '2-digit' 
          })}
        </div>
      </div>
    </div>
  );
};

export default MessageBubble;