import React from 'react';
import { Message, MessageRole } from '../../types';
import { BotAvatar } from '../common/BotAvatar';
import { UserAvatar } from '../common/UserAvatar';
import { BotMessageCard } from './BotMessageCard';
import { colors, borderRadius } from '../../styles/constants';

interface MessageItemProps {
  message: Message;
  onOptionClick: (option: string) => void;
}

export const MessageItem: React.FC<MessageItemProps> = ({ message, onOptionClick }) => {
  const isUser = message.role === MessageRole.USER;
  
  if (isUser) {
    return (
      <div className="flex items-start gap-3 justify-end">
        <div className="max-w-md">
          {message.userUpload ? (
            <div 
              className="text-white rounded-br-none p-4"
              style={{ 
                backgroundColor: colors.primaryLight,
                borderRadius: borderRadius.lg 
              }}
            >
              <p className="text-sm mb-2">{message.userUpload.message}</p>
              <img 
                src={message.userUpload.imageUrl} 
                alt={message.userUpload.imageAlt} 
                className="rounded border-2 border-white"
                style={{ width: '106px', height: 'auto' }}
              />
            </div>
          ) : (
            <div 
              className="text-white rounded-br-none px-4 py-3"
              style={{ 
                backgroundColor: colors.primaryLight,
                borderRadius: borderRadius.lg 
              }}
            >
              <p className="text-sm">{message.content}</p>
            </div>
          )}
        </div>
        <UserAvatar />
      </div>
    );
  }
  
  return <BotMessageCard message={message} onOptionClick={onOptionClick} />;
};