import axios from 'axios';
import { fetchAuthSession } from '@aws-amplify/auth';

// Create axios instance with default config
const axiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
axiosInstance.interceptors.request.use(
  async (config) => {
    console.log('📤 [Axios Debug] Preparing request to:', config.url);
    console.log('📤 [Axios Debug] Base URL:', config.baseURL);
    console.log('📤 [Axios Debug] Full URL:', config.baseURL + config.url);
    
    // Check if this is a public endpoint that doesn't require auth
    const publicEndpoints = ['/clients', '/projects', '/project-requests', '/recommendations'];
    const url = config.url || '';
    const isPublicEndpoint = publicEndpoints.some(endpoint => url.endsWith(endpoint));
    
    // Skip auth for public endpoints
    if (isPublicEndpoint) {
      console.log('🔓 [Axios Debug] Public endpoint, skipping auth:', config.url);
      return config;
    }
    
    try {
      // Get the current auth session
      const session = await fetchAuthSession();
      console.log('🔐 [Axios Debug] Session fetched:', {
        hasTokens: !!session.tokens,
        hasAccessToken: !!session.tokens?.accessToken,
        tokenType: session.tokens?.accessToken ? 'Cognito' : 'none'
      });
      
      const accessToken = session.tokens?.accessToken;
      
      if (accessToken) {
        // Add the token to the Authorization header
        config.headers.Authorization = `Bearer ${accessToken.toString()}`;
        console.log('✅ [Axios Debug] Token added to request:', config.url);
        console.log('✅ [Axios Debug] Token length:', accessToken.toString().length);
      } else {
        console.warn('⚠️ [Axios Debug] No access token available for request:', config.url);
      }
    } catch (error) {
      console.error('❌ [Axios Debug] Error getting auth token:', error);
      // Continue without token - let the backend handle unauthorized
    }
    
    return config;
  },
  (error) => {
    console.error('❌ [Axios Debug] Request interceptor error:', error);
    return Promise.reject(error);
  }
);

// Response interceptor to handle auth errors
axiosInstance.interceptors.response.use(
  (response) => {
    // Return successful response
    return response;
  },
  async (error) => {
    const originalRequest = error.config;
    
    // Check if this is a public endpoint that doesn't require auth
    const publicEndpoints = ['/clients', '/projects', '/project-requests', '/recommendations'];
    const requestUrl = originalRequest.url || '';
    const isPublicEndpoint = publicEndpoints.some(endpoint => requestUrl.endsWith(endpoint));
    
    // Handle 401 Unauthorized errors
    if (error.response?.status === 401 && !originalRequest._retry && !isPublicEndpoint) {
      originalRequest._retry = true;
      
      try {
        // Try to refresh the session
        const session = await fetchAuthSession({ forceRefresh: true });
        const accessToken = session.tokens?.accessToken;
        
        if (accessToken) {
          // Update the authorization header with new token
          originalRequest.headers.Authorization = `Bearer ${accessToken.toString()}`;
          // Retry the original request
          return axiosInstance(originalRequest);
        }
      } catch (refreshError) {
        console.error('Token refresh failed:', refreshError);
        // Only redirect to login for admin routes
        if (window.location.pathname.startsWith('/admin')) {
          window.location.href = '/admin/login';
        }
        return Promise.reject(refreshError);
      }
    }
    
    // Handle other errors
    if (error.response?.status === 403) {
      console.error('Access forbidden - insufficient permissions');
    } else if (error.response?.status === 500) {
      console.error('Server error:', error.response.data);
    }
    
    return Promise.reject(error);
  }
);

export default axiosInstance;

// Export a function to set up axios defaults for the app
export const setupAxiosDefaults = () => {
  // Set default axios config for all requests
  axios.defaults.baseURL = import.meta.env.VITE_API_URL || '/api';
  axios.defaults.timeout = 30000;
  
  // Add request interceptor to default axios
  axios.interceptors.request.use(
    async (config) => {
      // Check if this is a public endpoint that doesn't require auth
      const publicEndpoints = ['/clients', '/projects', '/project-requests', '/recommendations'];
      const isPublicEndpoint = publicEndpoints.some(endpoint => 
        config.url?.endsWith(endpoint)
      );
      
      // Skip auth for public endpoints
      if (isPublicEndpoint) {
        return config;
      }
      
      try {
        const session = await fetchAuthSession();
        const accessToken = session.tokens?.accessToken;
        
        if (accessToken) {
          config.headers.Authorization = `Bearer ${accessToken.toString()}`;
        }
      } catch (error) {
        console.error('Error getting auth token:', error);
      }
      
      return config;
    },
    (error) => Promise.reject(error)
  );
  
  // Add response interceptor to default axios
  axios.interceptors.response.use(
    (response) => response,
    async (error) => {
      // Check if this is a public endpoint that doesn't require auth
      const publicEndpoints = ['/clients', '/projects', '/project-requests', '/recommendations'];
      const isPublicEndpoint = publicEndpoints.some(endpoint => 
        error.config?.url?.endsWith(endpoint)
      );
      
      if (error.response?.status === 401 && !error.config._retry && !isPublicEndpoint) {
        error.config._retry = true;
        
        try {
          const session = await fetchAuthSession({ forceRefresh: true });
          const accessToken = session.tokens?.accessToken;
          
          if (accessToken) {
            error.config.headers.Authorization = `Bearer ${accessToken.toString()}`;
            return axios(error.config);
          }
        } catch (refreshError) {
          // Only redirect to login for admin routes
          if (window.location.pathname.startsWith('/admin')) {
            window.location.href = '/admin/login';
          }
        }
      }
      
      return Promise.reject(error);
    }
  );
};
