import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import InputField from '../components/InputField';
import { useCognitoAuth } from '../contexts/CognitoAuthContext';
import '../styles/LoginPage.css';

const CognitoLoginPage: React.FC = () => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [mfaCode, setMfaCode] = useState('');
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [authStep, setAuthStep] = useState<'login' | 'newPassword' | 'mfa'>('login');
  
  const navigate = useNavigate();
  const location = useLocation();
  const { login, isAuthenticated, isAdmin, isLoading: authLoading } = useCognitoAuth();

  // Redirect to dashboard if already authenticated
  useEffect(() => {
    if (!authLoading && isAuthenticated && isAdmin) {
      // Get the intended destination or default to dashboard
      const from = location.state?.from?.pathname || '/admin/dashboard';
      navigate(from, { replace: true });
    }
  }, [isAuthenticated, isAdmin, authLoading, navigate, location]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);

    try {
      const result = await login(username, password);
      
      if (result.success) {
        navigate('/admin/dashboard');
      } else if (result.needsNewPassword) {
        // User needs to set a new password (first login)
        setAuthStep('newPassword');
        setError('');
      } else if (result.needsMFA) {
        // User needs to provide MFA code
        setAuthStep('mfa');
        setError('');
      } else if (result.needsPasswordReset) {
        // User needs to reset password
        setError('Password reset required. Please contact your administrator.');
      } else {
        setError(result.message || 'Login failed');
      }
    } catch (err: any) {
      setError(err.message || 'An error occurred during login');
    } finally {
      setIsLoading(false);
    }
  };

  const handleNewPasswordSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    
    if (newPassword !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }
    
    if (newPassword.length < 8) {
      setError('Password must be at least 8 characters long');
      return;
    }
    
    setIsLoading(true);
    
    try {
      // TODO: Implement completeNewPassword flow with Amplify
      // This will be implemented when Cognito User Pool is set up
      setError('New password feature will be available after Cognito setup');
    } catch (err: any) {
      setError(err.message || 'Failed to set new password');
    } finally {
      setIsLoading(false);
    }
  };

  const handleMFASubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);
    
    try {
      // TODO: Implement confirmSignIn with MFA code
      // This will be implemented when MFA is configured in Cognito
      setError('MFA feature will be available after Cognito setup');
    } catch (err: any) {
      setError(err.message || 'Failed to verify MFA code');
    } finally {
      setIsLoading(false);
    }
  };

  // Show loading while checking authentication status
  if (authLoading) {
    return (
      <div className="login-container">
        <div className="login-box">
          <div className="loading-spinner">
            <div className="spinner"></div>
            <p>인증 상태 확인 중...</p>
          </div>
        </div>
      </div>
    );
  }

  // Render login form
  if (authStep === 'login') {
    return (
      <div className="login-container">
        <div className="login-box">
          <div className="login-header">
            <h1>CommuniLab Admin</h1>
            <p>AWS Cognito 관리자 로그인</p>
          </div>
          
          <form onSubmit={handleSubmit} className="login-form">
            {error && (
              <div className="error-message">
                <span aria-hidden="true">!</span> {error}
              </div>
            )}
            
            <InputField
              id="username"
              label="아이디 또는 이메일"
              type="text"
              value={username}
              onChange={setUsername}
              required
              placeholder="관리자 아이디 또는 이메일 입력"
              disabled={isLoading}
            />
            
            <InputField
              id="password"
              label="비밀번호"
              type="password"
              value={password}
              onChange={setPassword}
              required
              placeholder="비밀번호 입력"
              disabled={isLoading}
            />
            
            <button 
              type="submit" 
              className="login-button"
              disabled={isLoading}
            >
              {isLoading ? (
                <span className="loading-spinner">로그인 중...</span>
              ) : (
                '로그인'
              )}
            </button>
          </form>
          
          <div className="login-footer">
            <p className="security-notice">
               AWS Cognito 보안 인증 사용
            </p>
            <p className="copyright">Copyright 2025 CommuniLab. All rights reserved.</p>
          </div>
        </div>
      </div>
    );
  }

  // Render new password form (for first-time login)
  if (authStep === 'newPassword') {
    return (
      <div className="login-container">
        <div className="login-box">
          <div className="login-header">
            <h1>새 비밀번호 설정</h1>
            <p>첫 로그인 시 새 비밀번호를 설정해주세요</p>
          </div>
          
          <form onSubmit={handleNewPasswordSubmit} className="login-form">
            {error && (
              <div className="error-message">
                <span aria-hidden="true">!</span> {error}
              </div>
            )}
            
            <InputField
              id="newPassword"
              label="새 비밀번호"
              type="password"
              value={newPassword}
              onChange={setNewPassword}
              required
              placeholder="새 비밀번호 입력 (최소 8자)"
              disabled={isLoading}
            />
            
            <InputField
              id="confirmPassword"
              label="새 비밀번호 확인"
              type="password"
              value={confirmPassword}
              onChange={setConfirmPassword}
              required
              placeholder="새 비밀번호 다시 입력"
              disabled={isLoading}
            />
            
            <div className="password-requirements">
              <p>비밀번호 요구사항:</p>
              <ul>
                <li>최소 8자 이상</li>
                <li>대문자 포함</li>
                <li>소문자 포함</li>
                <li>숫자 포함</li>
                <li>특수문자 포함</li>
              </ul>
            </div>
            
            <button 
              type="submit" 
              className="login-button"
              disabled={isLoading}
            >
              {isLoading ? (
                <span className="loading-spinner">설정 중...</span>
              ) : (
                '비밀번호 설정'
              )}
            </button>
          </form>
        </div>
      </div>
    );
  }

  // Render MFA form
  if (authStep === 'mfa') {
    return (
      <div className="login-container">
        <div className="login-box">
          <div className="login-header">
            <h1>2단계 인증</h1>
            <p>인증 앱에서 6자리 코드를 입력하세요</p>
          </div>
          
          <form onSubmit={handleMFASubmit} className="login-form">
            {error && (
              <div className="error-message">
                <span aria-hidden="true">!</span> {error}
              </div>
            )}
            
            <InputField
              id="mfaCode"
              label="인증 코드"
              type="text"
              value={mfaCode}
              onChange={setMfaCode}
              required
              placeholder="6자리 코드 입력"
              maxLength={6}
              pattern="[0-9]{6}"
              disabled={isLoading}
            />
            
            <button 
              type="submit" 
              className="login-button"
              disabled={isLoading}
            >
              {isLoading ? (
                <span className="loading-spinner">확인 중...</span>
              ) : (
                '확인'
              )}
            </button>
            
            <button
              type="button"
              className="link-button"
              onClick={() => {
                setAuthStep('login');
                setMfaCode('');
                setError('');
              }}
            >
              다시 로그인
            </button>
          </form>
        </div>
      </div>
    );
  }

  return null;
};

export default CognitoLoginPage;
