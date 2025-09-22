import React, { createContext, useState, useContext, useEffect, ReactNode } from 'react';
import { 
  signIn, 
  signOut, 
  getCurrentUser, 
  fetchAuthSession,
  fetchUserAttributes,
  AuthUser,
  JWT
} from '@aws-amplify/auth';
import { COGNITO_ADMIN_GROUP } from '../config/amplify-config';

interface User {
  username: string;
  email?: string;
  role: string;
  attributes?: Record<string, string>;
}

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  isAdmin: boolean;
  isLoading: boolean;
  login: (username: string, password: string) => Promise<any>;
  logout: () => Promise<void>;
  checkAuth: () => Promise<void>;
  getAccessToken: () => Promise<string | null>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const CognitoAuthProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isAdmin, setIsAdmin] = useState(false);
  const [isLoading, setIsLoading] = useState(true);

  // Check if user is in admin group
  const checkAdminStatus = async (session: any): Promise<boolean> => {
    try {
      const accessToken = session.tokens?.accessToken as JWT;
      if (!accessToken || !accessToken.payload) return false;
      
      const groups = accessToken.payload['cognito:groups'] as string[] || [];
      return groups.includes(COGNITO_ADMIN_GROUP);
    } catch (error) {
      console.error('Error checking admin status:', error);
      return false;
    }
  };

  // Check authentication status
  const checkAuth = async () => {
    try {
      setIsLoading(true);
      
      // Get current authenticated user
      const authUser: AuthUser = await getCurrentUser();
      
      // Get user session and attributes
      const [session, attributes] = await Promise.all([
        fetchAuthSession(),
        fetchUserAttributes()
      ]);
      
      if (authUser && session.tokens) {
        // Check if user is admin
        const adminStatus = await checkAdminStatus(session);
        
        // Set user data
        const userData: User = {
          username: authUser.username,
          email: attributes.email,
          role: adminStatus ? 'admin' : 'user',
          attributes: attributes as Record<string, string>
        };
        
        setUser(userData);
        setIsAuthenticated(true);
        setIsAdmin(adminStatus);
      } else {
        // No authenticated user
        setUser(null);
        setIsAuthenticated(false);
        setIsAdmin(false);
      }
    } catch (error) {
      console.log('No authenticated user found:', error);
      setUser(null);
      setIsAuthenticated(false);
      setIsAdmin(false);
    } finally {
      setIsLoading(false);
    }
  };

  // Initial auth check
  useEffect(() => {
    checkAuth();
  }, []);

  // Login function
  const login = async (username: string, password: string) => {
    try {
      // Sign in with Cognito
      const { isSignedIn, nextStep } = await signIn({ 
        username, 
        password 
      });
      
      // Check if sign-in requires additional steps
      if (nextStep) {
        switch (nextStep.signInStep) {
          case 'CONFIRM_SIGN_IN_WITH_NEW_PASSWORD_REQUIRED':
            return {
              success: false,
              needsNewPassword: true,
              message: 'New password required'
            };
          case 'CONFIRM_SIGN_IN_WITH_MFA_CODE':
            return {
              success: false,
              needsMFA: true,
              message: 'MFA code required'
            };
          case 'DONE':
            // Sign-in successful
            break;
          default:
            return {
              success: false,
              message: `Additional step required: ${nextStep.signInStep}`
            };
        }
      }
      
      if (isSignedIn) {
        // Get user session to check admin status
        const session = await fetchAuthSession();
        const adminStatus = await checkAdminStatus(session);
        
        // Verify user is admin
        if (!adminStatus) {
          // Sign out non-admin users
          await signOut();
          return {
            success: false,
            message: 'Access denied. Admin privileges required.'
          };
        }
        
        // Refresh authentication state
        await checkAuth();
        
        return {
          success: true,
          message: 'Login successful'
        };
      }
      
      return {
        success: false,
        message: 'Login failed'
      };
    } catch (error: any) {
      console.error('Login error:', error);
      
      // Handle specific Cognito errors
      if (error.name === 'NotAuthorizedException') {
        return {
          success: false,
          message: 'Invalid username or password'
        };
      } else if (error.name === 'UserNotFoundException') {
        return {
          success: false,
          message: 'User not found'
        };
      } else if (error.name === 'UserNotConfirmedException') {
        return {
          success: false,
          message: 'User account not confirmed'
        };
      } else if (error.name === 'PasswordResetRequiredException') {
        return {
          success: false,
          needsPasswordReset: true,
          message: 'Password reset required'
        };
      } else if (error.name === 'TooManyRequestsException') {
        return {
          success: false,
          message: 'Too many failed attempts. Please try again later.'
        };
      }
      
      return {
        success: false,
        message: error.message || 'Login failed. Please try again.'
      };
    }
  };

  // Logout function
  const logout = async () => {
    try {
      await signOut();
      setUser(null);
      setIsAuthenticated(false);
      setIsAdmin(false);
    } catch (error) {
      console.error('Logout error:', error);
      // Force local logout even if Cognito fails
      setUser(null);
      setIsAuthenticated(false);
      setIsAdmin(false);
    }
  };

  // Get current access token
  const getAccessToken = async (): Promise<string | null> => {
    try {
      const session = await fetchAuthSession();
      const accessToken = session.tokens?.accessToken;
      return accessToken ? accessToken.toString() : null;
    } catch (error) {
      console.error('Error getting access token:', error);
      return null;
    }
  };

  const value = {
    user,
    isAuthenticated,
    isAdmin,
    isLoading,
    login,
    logout,
    checkAuth,
    getAccessToken
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};

export const useCognitoAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useCognitoAuth must be used within a CognitoAuthProvider');
  }
  return context;
};