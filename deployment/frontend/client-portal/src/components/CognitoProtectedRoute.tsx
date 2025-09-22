import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useCognitoAuth } from '../contexts/CognitoAuthContext';

interface CognitoProtectedRouteProps {
  children: React.ReactNode;
  requireAdmin?: boolean;
}

const CognitoProtectedRoute: React.FC<CognitoProtectedRouteProps> = ({ 
  children, 
  requireAdmin = true 
}) => {
  const { isAuthenticated, isAdmin, user, isLoading } = useCognitoAuth();
  const location = useLocation();

  // Show loading spinner while checking authentication
  if (isLoading) {
    return (
      <div className="loading-container">
        <div className="loading-spinner">
          <div className="spinner"></div>
          <p>AWS Cognito 인증 확인 중...</p>
        </div>
      </div>
    );
  }

  // Redirect to login if not authenticated
  if (!isAuthenticated) {
    return <Navigate to="/admin/login" state={{ from: location }} replace />;
  }

  // Check admin role if required
  if (requireAdmin && !isAdmin) {
    return (
      <div className="unauthorized-container">
        <div className="unauthorized-content">
          <h1>403</h1>
          <h2>접근 권한이 없습니다</h2>
          <p>관리자 그룹에 속한 사용자만 접근 가능합니다.</p>
          <p className="user-info">
            현재 사용자: {user?.username} ({user?.role})
          </p>
          <button 
            onClick={async () => {
              const { logout } = useCognitoAuth();
              await logout();
              window.location.href = '/admin/login';
            }}
            className="logout-button"
          >
            다른 계정으로 로그인
          </button>
          <button 
            onClick={() => window.history.back()}
            className="back-button"
          >
            돌아가기
          </button>
        </div>
      </div>
    );
  }

  // Render protected content
  return <>{children}</>;
};

export default CognitoProtectedRoute;