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

const InfoRow = ({ label, value }: { label: string; value: React.ReactNode }) => (
    <div className="info-row">
        <span className="info-label">{label}</span>
        <span className="info-value">{value}</span>
    </div>
);

const ActionButton = ({ text }: { text: string }) => (
    <button className="action-button">
        {text}
    </button>
);

const FooterNote = () => (
    <div className="footer-note">
        <p>카드 신청 완료를 위한 단계 표기입니다.</p>
        <p>조금만 더 힘내세요!</p>
    </div>
);



export const LeftPanel: React.FC<LeftPanelProps> = ({ currentState, applicationData }) => {
  // Debug log
  React.useEffect(() => {
    // console.log('LeftPanel currentState:', currentState);
    // console.log('LeftPanel applicationData:', applicationData);
  }, [currentState, applicationData]);
  
  const steps = [
    { id: ConversationState.INITIAL, name: '카드선택'},
    { id: ConversationState.ID_UPLOAD, name: '본인인증'},
    { id: ConversationState.FACE_AUTH, name: '얼굴인증'},
    { id: ConversationState.PERSONAL_INFO, name: '개인정보입력'},
    { id: ConversationState.BANK_DOCS, name: '필요서류확인'},
    { id: ConversationState.INSURANCE_DOCS, name: '추가서류'},
    { id: ConversationState.COMPLETED, name: '신청결과안내'},
  ];

  const currentStepIndex = steps.findIndex(step => step.id === currentState);
  // console.log('Current Step Index:', currentStepIndex);
  const progressPercentage = ((currentStepIndex + 1) / steps.length) * 100;
  
  // Debug logging for progress calculation
  React.useEffect(() => {
    console.log('Progress Debug:', {
      currentState,
      currentStepIndex,
      progressPercentage,
      stepsCount: steps.length
    });

    // steps.forEach((step, index) => {
    //   if (index >= currentStepIndex) {
    //     step.status = "completed";
    //   }
    // });


  }, [currentState, currentStepIndex, progressPercentage, steps.length]);

  return (
    <>
        <main className="card">
            <header className="card-header">
                <div>
                    <h1 className="card-title">taptap O 카드 신청</h1>
                </div>
                <div>
                    <img src="../taptapo.png" width="150" alt="Credit Card" />
                </div>
            </header>
            
            {/* Application Status - 기존 Progress Bar 임시로 display: 'none' 설정함. */}
            <div className="progress-bar-container" style={{display: 'none'}}>
                <div className="progress-bar">
                    {/* Progress Line Background */}
                    <div className="progress-line-bg"></div>
                    {/* Progress Line Foreground */}
                    <div 
                        className="progress-line-fg"
                        style={{ width: `${progressPercentage}%` }}
                    ></div>

                    {steps.map((step, index) => (
                        <div key={step.id} className="progress-step">
                            {/* <div className={`step-dot ${step.status}`}></div> */}
                            <div className="step-label-container">
                                {/* <p className="step-id">{step.id}</p> */}
                                <p className="step-id">{index+1}</p>
                                <p className="step-label">{step.name}</p>
                            </div>
                        </div>
                    ))}
                    
                </div>
            </div>



            {/* Application Status - Bottom Section */}
              {/* <div style={{ border: '1px solid red' }}> */}
                <div>
                  <h3 className="text-sm font-bold text-gray-800">진행 상황</h3>
                  
                  {/* Progress Bar */}
                  <div className="relative h-4 flex items-center" style={{ marginTop:'10px' }}>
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
                    {/* <div style={{ display:'flex', border: '2px solid yellow' }}> */}
                      {steps.map((step, index) => {
                        const isCompleted = index < currentStepIndex;
                        const isCurrent = index === currentStepIndex;
                        // const stepPosition = (index / (steps.length - 1)) * 100;
                        const stepPosition = 410 * (index / (steps.length - 1)) - 17 ;
                        return (
                          <div 
                            key={step.id}
                            className="absolute"
                            style={{top:"-2px", display:'flex', justifyContent: 'center', alignItems:'center', flexDirection:'column', left: `${stepPosition}px`}}
                          >
                            <div
                              className="w-4 h-4 rounded-full border-2 transition-all duration-300"
                              style={{
                                backgroundColor: isCurrent ? colors.accent : isCompleted ? colors.primaryLight : 'white',
                                borderColor: isCurrent ? colors.accent : isCompleted ? colors.primaryLight : '#d1d5db'
                              }}
                            />
                            <div className="step-id">{index+1}</div>
                            <div className="step-label">{step.name}</div>

                          </div>
                        );
                      })}
                    {/* </div> */}
                  </div>

                </div>
                
              {/* </div> */}


              {/* Current Step Name */}
              <div style={{ marginTop:'50px', display:'flex'}}>
                <div className="text-xs font-bold" style={{ color: colors.primaryLighter }}>현재 단계 : </div>
                <div className="text-xs font-bold" style={{ marginLeft:  '10px' }}>{steps[currentStepIndex]?.name}</div>
              </div>



            <div className="application-info-container">
                <div className="application-info">
                    <InfoRow label="신청 카드명" value={applicationData?.cardName} />
                    <InfoRow label="이름" value={applicationData?.userName} />
                    <InfoRow label="카드 수령지" value={"카드 수령지가 applicationData에 없는데...ㅠ"} />
                    <InfoRow label="이메일 주소" value={ applicationData?.email} />
                    <InfoRow label="자동 이체 은행명" value={ "자동 이체 은행명 필요"} />
                    <div className="info-row">
                        <span className="info-label">소득 증명</span>
                        <ActionButton text={ "소득 증명 필요 "} />
                    </div>

                </div>
            </div>

            <FooterNote />

        </main>


    </>
  );
};