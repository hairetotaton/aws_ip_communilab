import React from 'react';
import { ConversationState } from '../types';

interface LeftPanelProps {
  currentState: ConversationState;
  applicationData?: {
    cardName: string;
    userName?: string;
    userType?: string;
    birthDate?: string;
    email?: string;
    applicationId?: string;
  };
}

// AI Icon Component
const AIIcon: React.FC = () => (
  <svg className="w-full h-full" viewBox="0 0 24 24" fill="none">
    <circle cx="12" cy="12" r="10" fill="#4446F0"/>
    <text x="12" y="16" fontSize="10" fill="white" textAnchor="middle" fontWeight="bold">AI</text>
  </svg>
);

export const LeftPanel: React.FC<LeftPanelProps> = ({ currentState, applicationData }) => {
  const steps = [
    { id: ConversationState.INITIAL, name: '카드 선택' },
    { id: ConversationState.ID_UPLOAD, name: '본인 인증' },
    { id: ConversationState.FACE_AUTH, name: '얼굴 인증' },
    { id: ConversationState.PERSONAL_INFO, name: '개인 정보 입력' },
    { id: ConversationState.BANK_DOCS, name: '필요 서류 확인' },
    { id: ConversationState.INSURANCE_DOCS, name: '추가 서류' },
    { id: ConversationState.COMPLETED, name: '신청 결과 안내' },
  ];

  const currentStepIndex = steps.findIndex(step => step.id === currentState);
  const progressPercentage = ((currentStepIndex + 1) / steps.length) * 100;

  return (
    <div className="w-full md:w-[380px] lg:w-[450px] flex flex-col bg-white dark:bg-gray-800 border-r border-[#E1E2FF] dark:border-gray-700 overflow-y-auto">
      {/* AI Header */}
      <div className="p-6 space-y-4 border-b border-[#E1E2FF] dark:border-gray-700">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-full">
            <AIIcon />
          </div>
          <div className="flex items-center gap-1 text-xs text-[#A5A6F6]">
            <span>AI와</span>
            <span className="text-[#5D5FEF] font-semibold">5분</span>
            <span>이면 카드 신청 끝!</span>
          </div>
        </div>
      </div>

      {/* Card Display */}
      <div className="p-6 space-y-4 flex-grow">
        {/* Card Image Box */}
        <div className="aspect-[1.6/1] bg-gradient-to-br from-purple-100 to-blue-100 rounded-lg p-6 flex items-center justify-center">
          <div className="text-center">
            <h2 className="text-2xl font-bold text-gray-800 mb-2">taptap O</h2>
            <p className="text-sm text-gray-600">해외 결제 수수료 0%</p>
          </div>
        </div>

        {/* Application Summary */}
        <div className="space-y-4">
          <div className="border border-[#E1E2FF] rounded-lg p-4 space-y-3">
            <h3 className="text-sm font-bold text-gray-800">신청 카드 정보</h3>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-[#A5A6F6]">카드명</span>
                <span className="text-gray-800 font-medium">taptap O</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#A5A6F6]">연회비</span>
                <span className="text-gray-800 font-medium">없음</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#A5A6F6]">혜택</span>
                <span className="text-gray-800 font-medium">해외 수수료 0%</span>
              </div>
            </div>
          </div>

          {/* User Info (if available) */}
          {applicationData?.userName && (
            <div className="border border-[#E1E2FF] rounded-lg p-4 space-y-3">
              <h3 className="text-sm font-bold text-gray-800">신청자 정보</h3>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-[#A5A6F6]">이름</span>
                  <span className="text-gray-800 font-medium">{applicationData.userName}</span>
                </div>
                {applicationData.userType && (
                  <div className="flex justify-between">
                    <span className="text-[#A5A6F6]">구분</span>
                    <span className="text-gray-800 font-medium">{applicationData.userType}</span>
                  </div>
                )}
                {applicationData.birthDate && (
                  <div className="flex justify-between">
                    <span className="text-[#A5A6F6]">생년월일</span>
                    <span className="text-gray-800 font-medium">
                      {applicationData.birthDate.substring(0, 4)}년 
                      {applicationData.birthDate.substring(4, 6)}월 
                      {applicationData.birthDate.substring(6, 8)}일
                    </span>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Application Status - Bottom Section */}
      <div className="p-6 border-t border-[#E1E2FF] dark:border-gray-700">
        <div className="space-y-3">
          <h3 className="text-sm font-bold text-gray-800">진행 상황</h3>
          
          {/* Progress Bar */}
          <div className="relative h-4 flex items-center">
            {/* Background Line */}
            <div className="absolute inset-0 flex items-center">
              <div className="h-1 w-full bg-gray-300 rounded-full">
                <div 
                  className="h-1 bg-[#7879F1] rounded-full transition-all duration-500"
                  style={{ width: `${progressPercentage}%` }}
                />
              </div>
            </div>
            
            {/* Step Dots - Positioned on the line */}
            <div className="relative w-full">
              {steps.map((step, index) => {
                const isCompleted = index < currentStepIndex;
                const isCurrent = index === currentStepIndex;
                const stepPosition = (index / (steps.length - 1)) * 100;
                
                return (
                  <div
                    key={step.id}
                    className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2"
                    style={{ left: `${stepPosition}%` }}
                  >
                    <div
                      className={`w-4 h-4 rounded-full border-2 transition-all duration-300 ${
                        isCurrent 
                          ? 'bg-[#F17878] border-[#F17878]' 
                          : isCompleted 
                          ? 'bg-[#7879F1] border-[#7879F1]' 
                          : 'bg-white border-gray-300'
                      }`}
                    />
                  </div>
                );
              })}
            </div>
          </div>
          
          {/* Current Step Name */}
          <div className="mt-4">
            <p className="text-xs text-[#A5A6F6]">현재 단계</p>
            <p className="text-sm font-bold text-gray-800">{steps[currentStepIndex]?.name}</p>
          </div>
        </div>
      </div>
    </div>
  );
};