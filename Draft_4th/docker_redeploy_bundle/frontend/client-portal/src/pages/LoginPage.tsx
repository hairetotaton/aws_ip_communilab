import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import InputField from '../components/InputField';
import { useAuth } from '../contexts/AuthContext';
import '../styles/LoginPage.css';

const LoginPage: React.FC = () => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  
  const navigate = useNavigate();
  const { login } = useAuth();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);

    try {
      const result = await login(username, password);
      if (result.success) {
        navigate('/admin/dashboard');
      } else {
        setError(result.message || 'Login failed');
      }
    } catch (err: any) {
      setError(err.message || 'An error occurred during login');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="login-container">
      <div className="login-box">
        <div className="login-header">
          <h1>CommuniLab Admin</h1>
          <p>관리자 로그인</p>
        </div>
        
        <form onSubmit={handleSubmit} className="login-form">
          {error && (
            <div className="error-message">
              <span aria-hidden="true">!</span> {error}
            </div>
          )}
          
          <InputField
            id="username"
            label="아이디"
            type="text"
            value={username}
            onChange={setUsername}
            required
            placeholder="관리자 아이디 입력"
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
          <p className="copyright">Copyright 2025 CommuniLab. All rights reserved.</p>
        </div>
      </div>
    </div>
  );
};

export default LoginPage;
