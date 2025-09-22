import React, { useState } from 'react';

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

  const handleInputChange = (field: keyof FormData, value: string) => {
    setFormData(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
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
      console.log('API Response:', result); // Debug log
      
      if (result.success) {
        setSubmitStatus('success');
        setFormData({
          name: '',
          email: '',
          phone: '',
          companyName: '',
          jobTitle: ''
        });
        
        console.log('onSuccess prop:', onSuccess); // Debug log
        console.log('result.data:', result.data); // Debug log
        
        if (onSuccess && result.data) {
          setTimeout(() => {
            console.log('Calling onSuccess with data:', result.data); // Debug log
            onSuccess(result.data);
          }, 1500);
        } else {
          console.warn('onSuccess not called - onSuccess:', !!onSuccess, 'result.data:', !!result.data);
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
    <div 
      className="flex flex-col justify-center items-center bg-white min-h-[574px] md:min-h-screen"
      style={{
        padding: '60px 40px',
        borderRight: '1px solid #E1E2FF'
      }}
    >
      <div style={{ width: '358.75px' }}>
        {/* Header */}
        <div style={{ marginBottom: '40px' }}>
          <h2 
            style={{
              fontFamily: 'Alexandria, sans-serif',
              fontWeight: 600,
              fontSize: '25.85px',
              lineHeight: '100%',
              color: '#404040',
              marginBottom: '15px'
            }}
          >
            의뢰인 정보 입력
          </h2>
          <p 
            style={{
              fontFamily: 'Roboto, sans-serif',
              fontWeight: 400,
              fontSize: '12px',
              lineHeight: '16px',
              letterSpacing: '0.4px',
              color: '#404040'
            }}
          >
            최적화된 AI 추천 서비스를 받으려면 정보를 입력해 주세요.
          </p>
        </div>

        <form onSubmit={handleSubmit}>
          {/* Form Container */}
          <div style={{ height: '288.91px', marginBottom: '30px' }}>
            
            {/* 성함 Section */}
            <div style={{ height: '58.36px', marginBottom: '20px' }}>
              <label 
                style={{
                  display: 'block',
                  fontFamily: 'Inter, sans-serif',
                  fontWeight: 500,
                  fontSize: '14px',
                  lineHeight: '140%',
                  color: '#000000',
                  marginBottom: '8px',
                  height: '15.71px'
                }}
              >
                성함
              </label>
              <input
                id="name"
                name="name"
                type="text"
                placeholder="Name"
                value={formData.name}
                onChange={(e) => handleInputChange('name', e.target.value)}
                required
                style={{
                  width: '358.75px',
                  height: '35.4px',
                  padding: '0 16px',
                  background: '#FFFFFF',
                  border: '1px solid #D9D9D9',
                  borderRadius: '5px',
                  fontFamily: 'Roboto, sans-serif',
                  fontWeight: 400,
                  fontSize: '14px',
                  lineHeight: '20px',
                  letterSpacing: '0.25px',
                  color: '#000000'
                }}
                className="placeholder:text-[#8C8C8C] focus:outline-none focus:ring-2 focus:ring-[#5080FF] focus:border-[#5080FF]"
              />
            </div>
            
            {/* 회사정보 Section */}
            <div style={{ height: '99.11px', marginBottom: '20px' }}>
              <label 
                style={{
                  display: 'block',
                  fontFamily: 'Inter, sans-serif',
                  fontWeight: 500,
                  fontSize: '14px',
                  lineHeight: '140%',
                  color: '#000000',
                  marginBottom: '8px',
                  height: '15.71px'
                }}
              >
                회사정보
              </label>
              <div style={{ height: '76.53px' }}>
                <input
                  id="company-name"
                  name="company-name"
                  type="text"
                  placeholder="회사명"
                  value={formData.companyName}
                  onChange={(e) => handleInputChange('companyName', e.target.value)}
                  style={{
                    width: '358.75px',
                    height: '35.4px',
                    padding: '0 16px',
                    background: '#FFFFFF',
                    border: '1px solid #D9D9D9',
                    borderRadius: '5px',
                    fontFamily: 'Roboto, sans-serif',
                    fontWeight: 400,
                    fontSize: '14px',
                    lineHeight: '20px',
                    letterSpacing: '0.25px',
                    color: '#000000',
                    marginBottom: '5.73px'
                  }}
                  className="placeholder:text-[#8C8C8C] focus:outline-none focus:ring-2 focus:ring-[#5080FF] focus:border-[#5080FF]"
                />
                <input
                  id="job-title"
                  name="job-title"
                  type="text"
                  placeholder="직함"
                  value={formData.jobTitle}
                  onChange={(e) => handleInputChange('jobTitle', e.target.value)}
                  style={{
                    width: '358.75px',
                    height: '35.4px',
                    padding: '0 16px',
                    background: '#FFFFFF',
                    border: '1px solid #D9D9D9',
                    borderRadius: '5px',
                    fontFamily: 'Roboto, sans-serif',
                    fontWeight: 400,
                    fontSize: '14px',
                    lineHeight: '20px',
                    letterSpacing: '0.25px',
                    color: '#000000'
                  }}
                  className="placeholder:text-[#8C8C8C] focus:outline-none focus:ring-2 focus:ring-[#5080FF] focus:border-[#5080FF]"
                />
              </div>
            </div>
            
            {/* 연락처 Section */}
            <div style={{ height: '98.54px' }}>
              <label 
                style={{
                  display: 'block',
                  fontFamily: 'Inter, sans-serif',
                  fontWeight: 500,
                  fontSize: '14px',
                  lineHeight: '140%',
                  color: '#000000',
                  marginBottom: '8px',
                  height: '15.71px'
                }}
              >
                연락처
              </label>
              <div style={{ height: '76.53px' }}>
                <input
                  id="email"
                  name="email"
                  type="email"
                  placeholder="Email address"
                  value={formData.email}
                  onChange={(e) => handleInputChange('email', e.target.value)}
                  required
                  style={{
                    width: '358.75px',
                    height: '35.4px',
                    padding: '0 16px',
                    background: '#FFFFFF',
                    border: '1px solid #D9D9D9',
                    borderRadius: '5px',
                    fontFamily: 'Roboto, sans-serif',
                    fontWeight: 400,
                    fontSize: '14px',
                    lineHeight: '20px',
                    letterSpacing: '0.25px',
                    color: '#000000',
                    marginBottom: '5.73px'
                  }}
                  className="placeholder:text-[#8C8C8C] focus:outline-none focus:ring-2 focus:ring-[#5080FF] focus:border-[#5080FF]"
                />
                <input
                  id="phone"
                  name="phone"
                  type="tel"
                  placeholder="휴대폰 번호 숫자만 입력"
                  value={formData.phone}
                  onChange={(e) => handleInputChange('phone', e.target.value)}
                  required
                  style={{
                    width: '358.75px',
                    height: '35.4px',
                    padding: '0 16px',
                    background: '#FFFFFF',
                    border: '1px solid #D9D9D9',
                    borderRadius: '5px',
                    fontFamily: 'Roboto, sans-serif',
                    fontWeight: 400,
                    fontSize: '14px',
                    lineHeight: '20px',
                    letterSpacing: '0.25px',
                    color: '#000000'
                  }}
                  className="placeholder:text-[#8C8C8C] focus:outline-none focus:ring-2 focus:ring-[#5080FF] focus:border-[#5080FF]"
                />
              </div>
            </div>
          </div>

          {/* Status Messages */}
          {submitStatus === 'error' && (
            <div 
              style={{
                padding: '12px',
                marginBottom: '20px',
                borderRadius: '5px',
                backgroundColor: '#FFE5E5',
                border: '1px solid #FF5555',
                color: '#CC0000',
                fontSize: '12px',
                fontFamily: 'Roboto, sans-serif'
              }}
            >
              {errorMessage}
            </div>
          )}
          
          {submitStatus === 'success' && (
            <div 
              style={{
                padding: '12px',
                marginBottom: '20px',
                borderRadius: '5px',
                backgroundColor: '#E5F5E5',
                border: '1px solid #55CC55',
                color: '#008800',
                fontSize: '12px',
                fontFamily: 'Roboto, sans-serif'
              }}
            >
              ✅ 의뢰인 정보가 성공적으로 등록되었습니다!
            </div>
          )}

          {/* Submit Button */}
          <button
            type="submit"
            disabled={isSubmitting}
            className="flex justify-center items-center gap-2 transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed hover:shadow-md"
            style={{
              width: '356.84px',
              height: '40.18px',
              background: '#E7EDFF',
              border: '2px solid #5080FF',
              borderRadius: '5px',
              fontFamily: 'Inter, sans-serif',
              fontWeight: 500,
              fontSize: '16px',
              lineHeight: '140%',
              color: '#1455FE',
              cursor: isSubmitting ? 'not-allowed' : 'pointer'
            }}
          >
            {isSubmitting ? '처리 중...' : '계속'}
            {!isSubmitting && (
              <svg 
                width="18" 
                height="18" 
                viewBox="0 0 18 18" 
                fill="none" 
                xmlns="http://www.w3.org/2000/svg"
              >
                <path 
                  d="M6.75 13.5L11.25 9L6.75 4.5" 
                  stroke="#1455FE" 
                  strokeWidth="2" 
                  strokeLinecap="round" 
                  strokeLinejoin="round"
                />
              </svg>
            )}
          </button>
        </form>
      </div>
    </div>
  );
};

export default SignUpForm;