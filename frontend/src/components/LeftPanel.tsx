import React from 'react';
import { ConversationState } from '../types';
import { colors, borderRadius, layout } from '../styles/constants';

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
    <circle cx="12" cy="12" r="10" fill={colors.blue}/>
    <text x="12" y="16" fontSize="10" fill="white" textAnchor="middle" fontWeight="bold">AI</text>
  </svg>
);

export const LeftPanel: React.FC<LeftPanelProps> = ({ currentState, applicationData }) => {
  // Debug log
  React.useEffect(() => {
    console.log('LeftPanel currentState:', currentState);
    console.log('LeftPanel applicationData:', applicationData);
  }, [currentState, applicationData]);
  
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
  
  // Debug logging for progress calculation
  React.useEffect(() => {
    console.log('Progress Debug:', {
      currentState,
      currentStepIndex,
      progressPercentage,
      stepsCount: steps.length
    });
  }, [currentState, currentStepIndex, progressPercentage, steps.length]);

  return (
    <div 
      className="w-full flex flex-col bg-white dark:bg-gray-800 border-r dark:border-gray-700 overflow-y-auto"
      style={{ 
        width: window.innerWidth >= 1024 ? layout.leftPanelWidthLg : window.innerWidth >= 768 ? layout.leftPanelWidthMd : '100%',
        borderColor: colors.primaryBorder 
      }}
    >
      {/* AI Header */}
      <div className="p-6 space-y-4 border-b dark:border-gray-700" style={{ borderColor: colors.primaryBorder }}>
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-full">
            <AIIcon />
          </div>
          <div className="flex items-center gap-1 text-xs" style={{ color: colors.primaryLighter }}>
            <span>AI와</span>
            <span className="font-semibold" style={{ color: colors.primary }}>5분</span>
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
            <p className="text-sm text-gray-600">내 생활에 맞춰 혜택을 tap하는 맞춤형 데일리 할인 카드</p>
          </div>
        </div>

        {/* Application Summary */}
        <div className="space-y-4">
          <div className="border rounded-lg p-4 space-y-3" style={{ borderColor: colors.primaryBorder, borderRadius: borderRadius.lg }}>
            <h3 className="text-sm font-bold text-gray-800">신청 카드 정보</h3>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span style={{ color: colors.primaryLighter }}>카드명</span>
                <span className="text-gray-800 font-medium">taptap O</span>
              </div>
              <div className="flex justify-between">
                <span style={{ color: colors.primaryLighter }}>연회비</span>
                <span className="text-gray-800 font-medium">1만원</span>
              </div>
              <div className="flex justify-between">
                <span style={{ color: colors.primaryLighter }}>혜택</span>
                <span className="text-gray-800 font-medium">스타벅스 50% 할인, 통신비/교통비 10% 할인</span>
              </div>
            </div>
          </div>

          {/* User Info (if available) */}
          {applicationData?.userName && (
            <div className="border rounded-lg p-4 space-y-3" style={{ borderColor: colors.primaryBorder, borderRadius: borderRadius.lg }}>
              <h3 className="text-sm font-bold text-gray-800">신청자 정보</h3>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span style={{ color: colors.primaryLighter }}>이름</span>
                  <span className="text-gray-800 font-medium">{applicationData.userName}</span>
                </div>
                {applicationData.userType && (
                  <div className="flex justify-between">
                    <span style={{ color: colors.primaryLighter }}>구분</span>
                    <span className="text-gray-800 font-medium">{applicationData.userType}</span>
                  </div>
                )}
                {applicationData.birthDate && (
                  <div className="flex justify-between">
                    <span style={{ color: colors.primaryLighter }}>생년월일</span>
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
      <div className="p-6 border-t dark:border-gray-700" style={{ borderColor: colors.primaryBorder }}>
        <div className="space-y-3">
          <h3 className="text-sm font-bold text-gray-800">진행 상황</h3>
          
          {/* Progress Bar */}
          <div className="relative h-4 flex items-center">
            {/* Background Line */}
            <div className="absolute inset-0 flex items-center">
              <div className="h-1 w-full bg-gray-300 rounded-full">
                <div 
                  className="h-1 rounded-full transition-all duration-500"
                  style={{ 
                    backgroundColor: colors.primaryLight,
                    width: `${progressPercentage}%` 
                  }}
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
                      className="w-4 h-4 rounded-full border-2 transition-all duration-300"
                      style={{
                        backgroundColor: isCurrent ? colors.accent : isCompleted ? colors.primaryLight : 'white',
                        borderColor: isCurrent ? colors.accent : isCompleted ? colors.primaryLight : '#d1d5db'
                      }}
                    />
                  </div>
                );
              })}
            </div>
          </div>
          
          {/* Current Step Name */}
          <div className="mt-4">
            <p className="text-xs" style={{ color: colors.primaryLighter }}>현재 단계</p>
            <p className="text-sm font-bold text-gray-800">{steps[currentStepIndex]?.name}</p>
          </div>
        </div>
      </div>
    </div>
  );
};