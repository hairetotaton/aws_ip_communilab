import React from 'react';

export const ChatHeader: React.FC = () => {
  return (
    <div 
      className="flex-shrink-0 bg-[#5D5FEF] px-6 py-4 flex items-center justify-between"
      style={{ boxShadow: '0 4px 15px rgba(241, 120, 182, 0.25)' }}
    >
      {/* Left Side - AI Status */}
      <div className="flex items-center gap-3">
        <div className="relative">
          <div className="w-10 h-10 rounded-full bg-white/20 flex items-center justify-center">
            <svg className="w-6 h-6 text-white" viewBox="0 0 24 24" fill="none">
              <path 
                stroke="currentColor" 
                strokeWidth="2" 
                strokeLinecap="round" 
                strokeLinejoin="round"
                d="M12 2L2 7L12 12L22 7L12 2Z"
              />
              <path 
                stroke="currentColor" 
                strokeWidth="2" 
                strokeLinecap="round" 
                strokeLinejoin="round"
                d="M2 17L12 22L22 17"
              />
              <path 
                stroke="currentColor" 
                strokeWidth="2" 
                strokeLinecap="round" 
                strokeLinejoin="round"
                d="M2 12L12 17L22 12"
              />
            </svg>
          </div>
          {/* Online Indicator */}
          <div className="absolute bottom-0 right-0 w-3 h-3 bg-green-400 rounded-full border-2 border-white"></div>
        </div>
        
        <div className="text-white">
          <h3 className="font-semibold text-base">AI 상담사</h3>
          <p className="text-xs text-white/70">카드 신청을 도와드립니다</p>
        </div>
      </div>            
    </div>
  );
};