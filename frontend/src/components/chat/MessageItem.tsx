import React from 'react';
import { Message, MessageRole } from '../../types';
import { BotAvatar } from '../common/BotAvatar';
import { UserAvatar } from '../common/UserAvatar';
import { BotMessageCard } from './BotMessageCard';
import { colors, borderRadius } from '../../styles/constants';

interface MessageItemProps {
  customerName: string | any;
  message: Message;
  onOptionClick: (option: string) => void;
}

export const MessageItem: React.FC<MessageItemProps> = ({ customerName, message, onOptionClick }) => {
  const isUser = message.role === MessageRole.USER;
  
  if (isUser) {
    return (
      <>
        <div className="message-bubble-container user">
          <div className="message-content-wrapper user">
            {message.userUpload ? (
              <div 
                className="message-bubble user"
                style={{ 
                  backgroundColor: colors.primaryLight,
                  borderRadius: borderRadius.lg 
                }}
              >
                <p className="message-text">{message.userUpload.message}</p>

                <img 
                  src={message.userUpload.imageUrl} 
                  alt={message.userUpload.imageAlt} 
                  style={{ width: '106px', height: 'auto', marginTop: '10px' }}
                />
              </div>
            ) : (
              <div 
                className="message-bubble user"
                style={{ 
                  backgroundColor: colors.primaryLight,
                  borderRadius: borderRadius.lg 
                }}
              >
                <p className="message-text">{message.content}</p>
              </div>
            )}
          </div>
          <UserAvatar customerName={customerName} />
        </div>






          <div className="flex items-start gap-3 justify-end" style={{ display: 'none'}}>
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
      </>

    );
  }
  
  return <BotMessageCard message={message} onOptionClick={onOptionClick} />;
};