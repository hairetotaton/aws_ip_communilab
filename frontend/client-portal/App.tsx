
import React, { useState } from 'react';
import InfoPanel from './src/components/InfoPanel';
import SignUpForm from './src/components/SignUpForm';
import ProjectInfoForm from './src/pages/ProjectInfoForm';

interface ClientData {
  id: string;
  name: string;
  email: string;
  phone: string;
  companyName: string;
  jobTitle: string;
  status: string;
  createdAt: string;
}

const App: React.FC = () => {
  const [currentStep, setCurrentStep] = useState<'signup' | 'project'>('signup');
  const [clientData, setClientData] = useState<ClientData | null>(null);

  const handleSignUpSuccess = (data: ClientData) => {
    console.log('handleSignUpSuccess called with data:', data);
    setClientData(data);
    setCurrentStep('project');
    console.log('Current step set to project');
  };

  const handleProjectSubmit = async (projectData: any) => {
    try {
      const response = await fetch('/api/projects', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          ...projectData,
          clientId: clientData?.id
        })
      });
      
      const result = await response.json();
      
      if (result.success) {
        alert('프로젝트 정보가 성공적으로 등록되었습니다!');
        // 완료 후 처리 (예: 새로운 페이지로 이동 또는 초기화)
      } else {
        alert('프로젝트 등록 중 오류가 발생했습니다: ' + result.message);
      }
    } catch (error) {
      console.error('Project submission error:', error);
      alert('서버와의 연결에 문제가 발생했습니다.');
    }
  };

  console.log('Current step in render:', currentStep);
  
  // 개발용 관리자 링크 (임시)
  if (process.env.NODE_ENV === 'development') {
    console.log('Admin page: /api -> http://localhost:3001/admin.html');
  }
  
  if (currentStep === 'project') {
    console.log('Rendering ProjectInfoForm with clientId:', clientData?.id);
    return <ProjectInfoForm clientId={clientData?.id} onSubmit={handleProjectSubmit} />;
  }

  console.log('Rendering SignUpForm');
  return (
    <main className="min-h-screen bg-white font-sans">
      <div className="grid grid-cols-1 md:grid-cols-2 min-h-screen">
        <InfoPanel />
        <SignUpForm onSuccess={handleSignUpSuccess} />
      </div>
    </main>
  );
};

export default App;
