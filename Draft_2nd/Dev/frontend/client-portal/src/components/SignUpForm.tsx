
import React, { useState } from 'react';
import InputField from './InputField';

interface FormData {
  name: string;
  email: string;
  phone: string;
  companyName: string;
  jobTitle: string;
}

interface ApiResponse {
  success: boolean;
  message: string;
  data?: {
    id: string;
    name: string;
    email: string;
    phone: string;
    companyName: string;
    jobTitle: string;
    status: string;
    createdAt: string;
  };
  error?: string;
}

interface SignUpFormProps {
  onSuccess?: (clientData: ApiResponse['data']) => void;
}

const SignUpForm: React.FC<SignUpFormProps> = ({ onSuccess }) => {
  const [formData, setFormData] = useState<FormData>({
    name: '',
    email: '',
    phone: '',
    companyName: '',
    jobTitle: ''
  });
  
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitStatus, setSubmitStatus] = useState<'idle' | 'success' | 'error'>('idle');
  const [errorMessage, setErrorMessage] = useState('');

  // 입력값 변경 핸들러
  const handleInputChange = (field: keyof FormData, value: string) => {
    setFormData(prev => ({
      ...prev,
      [field]: value
    }));
  };

  // 폼 제출 핸들러
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    // 필수 필드 검증
    if (!formData.name.trim() || !formData.email.trim() || !formData.phone.trim()) {
      setErrorMessage('필수 항목을 모두 입력해주세요.');
      setSubmitStatus('error');
      return;
    }
    
    setIsSubmitting(true);
    setSubmitStatus('idle');
    setErrorMessage('');
    
    try {
      const response = await fetch('/api/clients', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(formData)
      });
      
      const result: ApiResponse = await response.json();
      
      if (result.success) {
        setSubmitStatus('success');
        // 성공 시 폼 초기화
        setFormData({
          name: '',
          email: '',
          phone: '',
          companyName: '',
          jobTitle: ''
        });
        
        // 성공 콜백 호출
        console.log('Success callback check:', { onSuccess: !!onSuccess, resultData: !!result.data });
        if (onSuccess && result.data) {
          console.log('Calling onSuccess callback in 1.5 seconds...');
          setTimeout(() => {
            console.log('Executing onSuccess callback with data:', result.data);
            onSuccess(result.data);
          }, 1500); // 성공 메시지를 1.5초 보여준 후 이동
        } else {
          console.log('onSuccess callback not called. Reasons:', { 
            hasOnSuccess: !!onSuccess, 
            hasResultData: !!result.data 
          });
        }
      } else {
        setSubmitStatus('error');
        setErrorMessage(result.message || '등록 중 오류가 발생했습니다.');
      }
    } catch (error) {
      console.error('Registration error:', error);
      setSubmitStatus('error');
      setErrorMessage('서버와의 연결에 문제가 발생했습니다.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="flex flex-col justify-center items-center bg-white p-8 md:p-12">
      <div className="w-full max-w-md space-y-8">
        <div className="text-center">
          <h2 className="text-4xl font-extrabold text-gray-900">의뢰인 정보 입력</h2>
          <p className="mt-3 text-base text-gray-500">
            최적화된 AI 추천 서비스를 받으려면 정보를 입력해 주세요.
          </p>
        </div>
        <form className="mt-8 space-y-8" onSubmit={handleSubmit}>
          <div className="space-y-6">
            <InputField 
              label="성함" 
              placeholder="이름을 입력하세요" 
              id="name" 
              type="text"
              value={formData.name}
              onChange={(value) => handleInputChange('name', value)}
              required
            />
            
            <div className="space-y-4">
              <label className="block text-sm font-bold text-gray-700">회사정보</label>
              <div className="space-y-3">
                <InputField 
                  placeholder="회사명" 
                  id="company-name" 
                  type="text" 
                  hideLabel={true}
                  value={formData.companyName}
                  onChange={(value) => handleInputChange('companyName', value)}
                />
                <InputField 
                  placeholder="직함" 
                  id="job-title" 
                  type="text" 
                  hideLabel={true}
                  value={formData.jobTitle}
                  onChange={(value) => handleInputChange('jobTitle', value)}
                />
              </div>
            </div>
            
            <div className="space-y-4">
              <label className="block text-sm font-bold text-gray-700">연락처</label>
              <div className="space-y-3">
                <InputField 
                  placeholder="이메일 주소" 
                  id="email" 
                  type="email" 
                  hideLabel={true}
                  value={formData.email}
                  onChange={(value) => handleInputChange('email', value)}
                  required
                />
                <InputField 
                  placeholder="휴대폰 번호 (예: 010-1234-5678)" 
                  id="phone" 
                  type="tel" 
                  hideLabel={true}
                  value={formData.phone}
                  onChange={(value) => handleInputChange('phone', value)}
                  required
                />
              </div>
            </div>
          </div>

          {/* 상태 메시지 표시 */}
          {submitStatus === 'error' && (
            <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-red-800 text-sm">{errorMessage}</p>
            </div>
          )}
          
          {submitStatus === 'success' && (
            <div className="p-4 bg-green-50 border border-green-200 rounded-lg">
              <p className="text-green-800 text-sm">✅ 의뢰인 정보가 성공적으로 등록되었습니다!</p>
            </div>
          )}

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full flex justify-center items-center gap-2 py-3.5 px-6 bg-gradient-to-r from-indigo-500 to-blue-600 text-white font-semibold rounded-lg shadow-lg hover:from-indigo-600 hover:to-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed transform hover:scale-105"
          >
            {isSubmitting ? (
              <>
                <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></div>
                <span>등록 중...</span>
              </>
            ) : (
              <>
                <span>계속</span>
                <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
                  <path fillRule="evenodd" d="M10.293 3.293a1 1 0 011.414 0l6 6a1 1 0 010 1.414l-6 6a1 1 0 01-1.414-1.414L14.586 11H3a1 1 0 110-2h11.586l-4.293-4.293a1 1 0 010-1.414z" clipRule="evenodd" />
                </svg>
              </>
            )}
          </button>
        </form>
      </div>
    </div>
  );
};

export default SignUpForm;
