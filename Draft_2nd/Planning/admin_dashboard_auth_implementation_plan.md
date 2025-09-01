# Admin Dashboard Authentication Implementation Plan

## Overview
This document outlines the implementation plan for adding authentication to the admin dashboard of the CommuniLab application using AWS Amplify and Amazon Cognito.

## 1. AWS Setup

### 1.1 Create Cognito User Pool
- Create a new User Pool in Amazon Cognito specifically for admin users
- Configure sign-in options (email required, username optional)
- Set up password policies with high security (minimum length, special characters, etc.)
- Configure multi-factor authentication (MFA) as optional or required
- Set up email verification

### 1.2 Create Admin User Group
- Create an "Admins" group within the User Pool
- Set appropriate IAM role with necessary permissions
- Configure group precedence for proper role assignment

### 1.3 Create Initial Admin Users
- Create admin users via Cognito Console or AWS CLI
- Assign users to the "Admins" group
- Set initial temporary passwords and force password change on first login

### 1.4 Set up Amplify Project
- Install Amplify CLI: `npm install -g @aws-amplify/cli`
- Initialize Amplify: `amplify init`
- Add authentication: `amplify add auth`
  - Select "Manual configuration" 
  - Connect to existing Cognito User Pool
  - Provide User Pool ID and App Client ID
- Push configuration: `amplify push`

## 2. Frontend Implementation

### 2.1 Install Required Dependencies
```bash
cd Dev/frontend/client-portal
npm install aws-amplify @aws-amplify/ui-react
```

### 2.2 Create Amplify Configuration
Create a config file at `src/config/amplify-config.ts`:
```typescript
export const amplifyConfig = {
  Auth: {
    region: 'us-east-1', // or your AWS region
    userPoolId: 'us-east-1_xxxxxxxxx', // your user pool ID
    userPoolWebClientId: 'xxxxxxxxxxxxxxxxxxxxxxxxxx', // your app client ID
    mandatorySignIn: true,
    authenticationFlowType: 'USER_SRP_AUTH'
  }
};
```

### 2.3 Initialize Amplify
Update `src/index.tsx` to configure Amplify:
```typescript
import React from 'react';
import ReactDOM from 'react-dom/client';
import './index.css';
import App from './App';
import { Amplify } from 'aws-amplify';
import { amplifyConfig } from './config/amplify-config';

// Configure Amplify
Amplify.configure(amplifyConfig);

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
```

### 2.4 Create Authentication Context
Create an auth context at `src/contexts/AuthContext.tsx`:
```typescript
import React, { createContext, useState, useEffect, useContext } from 'react';
import { Auth, Hub } from 'aws-amplify';

interface AuthContextType {
  isAuthenticated: boolean;
  user: any;
  isAdmin: boolean;
  isLoading: boolean;
  signIn: (username: string, password: string) => Promise<any>;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [user, setUser] = useState<any>(null);
  const [isAdmin, setIsAdmin] = useState(false);

  useEffect(() => {
    const checkAuth = async () => {
      try {
        const currentUser = await Auth.currentAuthenticatedUser();
        setUser(currentUser);
        setIsAuthenticated(true);
        
        // Check if user is in admin group
        const groups = currentUser.signInUserSession.accessToken.payload['cognito:groups'] || [];
        setIsAdmin(groups.includes('Admins'));
      } catch (error) {
        setUser(null);
        setIsAuthenticated(false);
        setIsAdmin(false);
      }
      setIsLoading(false);
    };
    
    checkAuth();
    
    // Listen for auth events
    const listener = Hub.listen('auth', ({ payload: { event, data } }) => {
      switch (event) {
        case 'signIn':
          checkAuth();
          break;
        case 'signOut':
          setUser(null);
          setIsAuthenticated(false);
          setIsAdmin(false);
          break;
      }
    });
    
    return () => {
      Hub.remove('auth', listener);
    };
  }, []);
  
  const signIn = async (username: string, password: string) => {
    try {
      const user = await Auth.signIn(username, password);
      return user;
    } catch (error) {
      throw error;
    }
  };
  
  const signOut = async () => {
    try {
      await Auth.signOut();
    } catch (error) {
      console.error('Error signing out:', error);
    }
  };
  
  return (
    <AuthContext.Provider value={{ isAuthenticated, user, isAdmin, isLoading, signIn, signOut }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
```

### 2.5 Create Login Page
Create `src/pages/LoginPage.tsx`:
```typescript
import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import InputField from '../components/InputField';

const LoginPage: React.FC = () => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  
  const { signIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  
  const from = (location.state as any)?.from?.pathname || '/admin/dashboard';
  
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);
    
    try {
      const user = await signIn(username, password);
      
      // Check if user is in Admins group
      const groups = user.signInUserSession.accessToken.payload['cognito:groups'] || [];
      if (!groups.includes('Admins')) {
        setError('You do not have permission to access the admin dashboard');
        await signIn(username, password); // Sign out
        setIsLoading(false);
        return;
      }
      
      navigate(from, { replace: true });
    } catch (err: any) {
      setError(err.message || 'An error occurred during sign in');
    } finally {
      setIsLoading(false);
    }
  };
  
  return (
    <div className="login-container">
      <div className="login-form">
        <h2>Admin Login</h2>
        {error && <div className="error-message">{error}</div>}
        <form onSubmit={handleSubmit}>
          <InputField
            label="Username"
            id="username"
            type="text"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
          />
          <InputField
            label="Password"
            id="password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
          <button 
            type="submit" 
            className="login-button" 
            disabled={isLoading}
          >
            {isLoading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>
      </div>
    </div>
  );
};

export default LoginPage;
```

### 2.6 Create Protected Route Component
Create `src/components/ProtectedRoute.tsx`:
```typescript
import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';

interface ProtectedRouteProps {
  children: React.ReactNode;
  adminOnly?: boolean;
}

const ProtectedRoute: React.FC<ProtectedRouteProps> = ({ children, adminOnly = true }) => {
  const { isAuthenticated, isAdmin, isLoading } = useAuth();
  const location = useLocation();
  
  if (isLoading) {
    return <div>Loading...</div>;
  }
  
  if (!isAuthenticated) {
    return <Navigate to="/admin/login" state={{ from: location }} replace />;
  }
  
  if (adminOnly && !isAdmin) {
    return <Navigate to="/admin/unauthorized" replace />;
  }
  
  return <>{children}</>;
};

export default ProtectedRoute;
```

### 2.7 Update App Routing
Modify the main App component to include authentication and routes:
```typescript
import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './contexts/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import LoginPage from './pages/LoginPage';
import AdminDashboard from './pages/AdminDashboard';
import UnauthorizedPage from './pages/UnauthorizedPage';

const App: React.FC = () => {
  return (
    <AuthProvider>
      <Router>
        <Routes>
          <Route path="/admin/login" element={<LoginPage />} />
          <Route path="/admin/unauthorized" element={<UnauthorizedPage />} />
          <Route 
            path="/admin/dashboard" 
            element={
              <ProtectedRoute>
                <AdminDashboard />
              </ProtectedRoute>
            } 
          />
          <Route path="/admin" element={<Navigate to="/admin/dashboard" replace />} />
          {/* Add other routes here */}
        </Routes>
      </Router>
    </AuthProvider>
  );
};

export default App;
```

## 3. Backend Implementation

### 3.1 Create Authentication Middleware
Create a middleware at `Dev/backend/api/src/middlewares/authMiddleware.js`:
```javascript
const { CognitoJwtVerifier } = require('aws-jwt-verify');
require('dotenv').config();

const verifier = CognitoJwtVerifier.create({
  userPoolId: process.env.COGNITO_USER_POOL_ID,
  clientId: process.env.COGNITO_CLIENT_ID,
  tokenUse: 'access',
});

const authMiddleware = async (req, res, next) => {
  try {
    // Get the token from the Authorization header
    const authHeader = req.headers.authorization;
    if (!authHeader) {
      return res.status(401).json({ message: 'Authorization header missing' });
    }
    
    const token = authHeader.split(' ')[1];
    if (!token) {
      return res.status(401).json({ message: 'Token missing' });
    }
    
    // Verify the token
    const payload = await verifier.verify(token);
    
    // Check if user is in admin group
    const groups = payload['cognito:groups'] || [];
    if (!groups.includes('Admins')) {
      return res.status(403).json({ message: 'Access denied: Admin privileges required' });
    }
    
    // Add user information to the request
    req.user = {
      sub: payload.sub,
      username: payload.username,
      email: payload.email,
      groups: groups
    };
    
    next();
  } catch (err) {
    console.error('Authentication error:', err);
    return res.status(401).json({ message: 'Invalid or expired token' });
  }
};

module.exports = authMiddleware;
```

### 3.2 Apply Middleware to API Routes
Update backend routes to apply authentication middleware:
```javascript
const express = require('express');
const router = express.Router();
const authMiddleware = require('../middlewares/authMiddleware');

// Protected admin routes
router.use('/admin', authMiddleware);

// Admin routes
router.get('/admin/dashboard', (req, res) => {
  res.json({ message: 'Admin dashboard data', user: req.user });
});

// Other admin routes...

module.exports = router;
```

## 4. Testing and Validation

### 4.1 Test Admin User Creation
- Create admin users in Cognito console
- Assign users to the Admins group
- Verify user shows up in the group

### 4.2 Test Authentication Flow
- Test login with valid admin credentials
- Test login with valid non-admin credentials (should be denied)
- Test login with invalid credentials
- Test protected route access

### 4.3 Test Token Validation
- Test API endpoints with valid admin token
- Test API endpoints with expired token
- Test API endpoints with non-admin token

## 5. Security Considerations

### 5.1 HTTPS Configuration
- Ensure all authentication traffic uses HTTPS
- Configure proper SSL/TLS settings in deployment

### 5.2 Token Handling
- Store tokens securely (no localStorage)
- Implement token refresh mechanism
- Handle token expiration gracefully

### 5.3 Error Handling
- Implement generic error messages (don't expose sensitive information)
- Log authentication failures for security monitoring
- Implement rate limiting for login attempts

## 6. Deployment Checklist

- [ ] Configure proper CORS settings
- [ ] Set up environment variables for production
- [ ] Verify proper secure cookie settings
- [ ] Test authentication in production environment
- [ ] Implement monitoring for authentication failures
- [ ] Create documentation for admin user management

## Resources

- [AWS Amplify Authentication Documentation](https://docs.amplify.aws/lib/auth/getting-started/)
- [Amazon Cognito User Pool Documentation](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-identity-pools.html)
- [AWS Amplify React UI Components](https://ui.docs.amplify.aws/)
- [React Router Documentation](https://reactrouter.com/en/main)