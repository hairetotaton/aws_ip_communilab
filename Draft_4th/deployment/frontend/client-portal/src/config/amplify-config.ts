/**
 * AWS Amplify Configuration for CommuniLab Admin Dashboard
 * This configuration connects the frontend to AWS Cognito for authentication
 * 
 * IMPORTANT: Replace the placeholder values with your actual AWS Cognito resources
 */

export const amplifyConfig = {
  Auth: {
    Cognito: {
      // AWS Region - us-east-1 as requested
      region: 'us-east-1',
      
      // User Pool configuration
      // Replace with your actual User Pool ID from AWS Console
      // Format: 'us-east-1_XXXXXXXXX'
      userPoolId: import.meta.env.VITE_COGNITO_USER_POOL_ID || 'us-east-1_8vlHTCU13',
      
      // User Pool Client ID
      // Replace with your actual App Client ID from AWS Console
      // Format: 'XXXXXXXXXXXXXXXXXXXXXXXXXX' (26 characters)
      userPoolClientId: import.meta.env.VITE_COGNITO_CLIENT_ID || '70i8q28rl6arvvh2fvgpb0jmit',
      
      // Authentication flow type
      // USER_SRP_AUTH: Secure Remote Password protocol (recommended)
      authenticationFlowType: 'USER_SRP_AUTH',
      
      // Sign-in options
      signInOptions: {
        username: true,
        email: true
      },
      
      // Password policy (will be enforced by Cognito User Pool settings)
      passwordPolicy: {
        minLength: 8,
        requireNumbers: true,
        requireSpecialCharacters: true,
        requireUppercase: true,
        requireLowercase: true
      },
      
      // OAuth settings (optional, for social sign-in)
      oauth: {
        domain: import.meta.env.VITE_COGNITO_DOMAIN || '',
        scope: ['email', 'profile', 'openid'],
        redirectSignIn: import.meta.env.VITE_COGNITO_REDIRECT_SIGNIN || 'http://localhost:5173/admin/dashboard',
        redirectSignOut: import.meta.env.VITE_COGNITO_REDIRECT_SIGNOUT || 'http://localhost:5173/admin/login',
        responseType: 'code'
      }
    }
  }
};

/**
 * Admin Group Configuration
 * This defines the group name for admin users in Cognito
 */
export const COGNITO_ADMIN_GROUP = 'Admins';

/**
 * Token Storage Configuration
 */
export const TOKEN_STORAGE = {
  // Use secure storage in production (e.g., HttpOnly cookies)
  // For development, using localStorage with proper security headers
  storage: typeof window !== 'undefined' ? window.localStorage : undefined
};