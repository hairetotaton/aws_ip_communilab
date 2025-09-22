import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { CognitoAuthProvider } from './contexts/CognitoAuthContext';
import CognitoProtectedRoute from './components/CognitoProtectedRoute';
import CognitoLoginPage from './pages/CognitoLoginPage';
import AdminDashboard from './pages/AdminDashboard';
import InfoPanel from './components/InfoPanel';
import SignUpForm from './components/SignUpForm';
import ProjectInfoForm from './pages/ProjectInfoForm';
import RecommendationReportPage from './pages/RecommendationReportPage';
import { setupAxiosDefaults } from './config/axios-config';

export interface ClientData {
  id: string;
  name: string;
  email: string;
  phone: string;
  companyName: string;
  jobTitle: string;
  status: string;
  createdAt: string;
}

// Beautiful UI Component - Original Client Portal
const BeautifulClientPortal: React.FC = () => {
  const [currentStep, setCurrentStep] = useState<'signup' | 'project' | 'recommendations'>('signup');
  const [clientData, setClientData] = useState<ClientData | null>(null);
  const [projectFormData, setProjectFormData] = useState<any | null>(null);
  const [recommendationResult, setRecommendationResult] = useState<any | null>(null);

  // Force reset to initial state on component mount
  useEffect(() => {
    console.log('🔄 BeautifulClientPortal mounted - forcing initial state reset');
    setCurrentStep('signup');
    setClientData(null);
    setProjectFormData(null);
    setRecommendationResult(null);
  }, []);

  const handleSignUpSuccess = (data: ClientData) => {
    console.log('🎯 handleSignUpSuccess called with data:', data);
    console.log('🎯 Current step before:', currentStep);
    setClientData(data);
    setCurrentStep('project');
    console.log('🎯 Setting step to: project');
  };

  const handleProjectSubmit = async (projectData: any) => {
    try {
      const payloadWithClient = {
        ...projectData,
        clientId: clientData?.id || projectData?.clientId
      };

      setProjectFormData(payloadWithClient);

      const response = await fetch('/api/projects', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payloadWithClient)
      });
      
      const result = await response.json();
      
      if (result.success) {
        const recommendationResponse = await fetch('/api/recommendations', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify(payloadWithClient)
        });

        const recommendationJson = await recommendationResponse.json();

        if (recommendationJson.success) {
          setRecommendationResult(recommendationJson.data);
          setCurrentStep('recommendations');
        } else {
          alert('추천 보고서 생성 중 문제가 발생했습니다: ' + (recommendationJson.message || '오류'));
        }
      } else {
        alert('프로젝트 등록 중 오류가 발생했습니다: ' + result.message);
      }
    } catch (error) {
      console.error('Project submission error:', error);
      alert('서버와의 연결에 문제가 발생했습니다.');
    }
  };

  console.log('🔍 Render check - currentStep:', currentStep, 'clientData:', clientData);
  console.log('🔍 Recommendation data:', recommendationResult);
  
  if (currentStep === 'recommendations' && recommendationResult && clientData) {
    return (
      <RecommendationReportPage
        client={clientData}
        projectInput={projectFormData}
        recommendation={recommendationResult}
        onRestart={() => {
          setRecommendationResult(null);
          setProjectFormData(null);
          setCurrentStep('signup');
          setClientData(null);
        }}
        onBackToProject={() => {
          setCurrentStep('project');
        }}
      />
    );
  }

  // Render project form if in project step
  if (currentStep === 'project' && clientData) {
    console.log('🚀 Rendering ProjectInfoForm');
    return (
      <main className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 font-sans flex items-center justify-center p-4">
        <div className="w-full flex items-center justify-center">
          <ProjectInfoForm clientId={clientData.id} onSubmit={handleProjectSubmit} />
        </div>
      </main>
    );
  }

  // Render the Beautiful UI signup form
  console.log('📝 Rendering SignUpForm');
  return (
    <main className="min-h-screen bg-white font-sans">
      <div className="grid grid-cols-1 md:grid-cols-2 min-h-screen">
        <InfoPanel />
        <SignUpForm onSuccess={handleSignUpSuccess} />
      </div>
    </main>
  );
};

const App: React.FC = () => {
  useEffect(() => {
    // Set up axios defaults with authentication interceptors
    setupAxiosDefaults();
  }, []);

  return (
    <CognitoAuthProvider>
      <Router>
        <Routes>
          {/* Beautiful UI Client Registration Portal - Default Route */}
          <Route path="/" element={<BeautifulClientPortal />} />
          <Route path="/client" element={<BeautifulClientPortal />} />
          <Route path="/client/*" element={<BeautifulClientPortal />} />
          
          {/* Admin Routes */}
          <Route path="/admin/login" element={<CognitoLoginPage />} />
          
          <Route
            path="/admin/dashboard"
            element={
              <CognitoProtectedRoute requireAdmin={true}>
                <AdminDashboard />
              </CognitoProtectedRoute>
            }
          />
          
          {/* Admin redirect */}
          <Route path="/admin" element={<Navigate to="/admin/dashboard" replace />} />
          
          {/* 404 Page */}
          <Route path="*" element={
            <div style={{ 
              display: 'flex', 
              flexDirection: 'column',
              alignItems: 'center', 
              justifyContent: 'center', 
              minHeight: '100vh',
              background: '#f5f6fa'
            }}>
              <h1 style={{ fontSize: '72px', margin: '0', color: '#e74c3c' }}>404</h1>
              <h2 style={{ color: '#2c3e50', margin: '10px 0' }}>페이지를 찾을 수 없습니다</h2>
              <p style={{ color: '#7f8c8d', margin: '20px 0' }}>요청하신 페이지가 존재하지 않습니다.</p>
              <button 
                onClick={() => window.history.back()}
                style={{
                  padding: '10px 30px',
                  background: '#667eea',
                  color: 'white',
                  border: 'none',
                  borderRadius: '4px',
                  cursor: 'pointer'
                }}
              >
                돌아가기
              </button>
            </div>
          } />
        </Routes>
      </Router>
    </CognitoAuthProvider>
  );
};

export default App;
