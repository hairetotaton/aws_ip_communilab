import React from 'react';
import { BotAvatar } from '../common/BotAvatar';
import { colors, borderRadius } from '../../styles/constants';

export const LoadingIndicator: React.FC = () => (
  // <div className="flex items-start gap-3">
  //   <BotAvatar />
  //   <div 
  //     className="border rounded-lg px-4 py-3 bg-white"
  //     style={{ 
  //       borderColor: colors.primaryBorder,
  //       borderRadius: borderRadius.lg 
  //     }}
  //   >
  //     <div className="flex space-x-2">
  //       <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></div>
  //       <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
  //       <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
  //     </div>
  //   </div>
  // </div>

    <div className="typing-indicator-container">
      <div className="avatar ai-avatar">
        AI
      </div>
      <div className="typing-dots-wrapper">
        <span>...</span>
        <div className="typing-dot"></div>
        <div className="typing-dot"></div>
        <div className="typing-dot"></div>
      </div>
    </div>  
);