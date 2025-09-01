/**
 * Combined Authentication Middleware
 * Supports both legacy JWT tokens and AWS Cognito tokens
 * This allows for gradual migration from hardcoded auth to Cognito
 */

const jwt = require('jsonwebtoken');
const { verifyCognitoToken } = require('./cognitoAuth');

const JWT_SECRET = process.env.JWT_SECRET || 'your-secret-key-change-this-in-production';

/**
 * Try to verify as Cognito token first, fall back to legacy JWT
 */
const combinedAuthMiddleware = async (req, res, next) => {
  try {
    // Debug logging for Cloud9 environment
    console.log('🔍 [Auth Debug] Request URL:', req.originalUrl);
    console.log('🔍 [Auth Debug] Request Headers:', {
      origin: req.headers.origin,
      authorization: req.headers.authorization ? 'Bearer [TOKEN]' : 'none',
      'user-agent': req.headers['user-agent']
    });
    
    // Get token from header
    const authHeader = req.headers.authorization;
    
    if (!authHeader) {
      console.log('❌ [Auth Debug] No authorization header provided');
      return res.status(401).json({
        success: false,
        message: 'No authorization header provided'
      });
    }

    // Check if header format is correct (Bearer <token>)
    if (!authHeader.startsWith('Bearer ')) {
      console.log('❌ [Auth Debug] Invalid header format:', authHeader.substring(0, 20));
      return res.status(401).json({
        success: false,
        message: 'Invalid authorization header format'
      });
    }

    const token = authHeader.substring(7);
    console.log('🔍 [Auth Debug] Token received, length:', token.length);

    // First, try to verify as Cognito token
    let cognitoSuccess = false;
    try {
      // Use Cognito verification by wrapping it in a promise
      await new Promise((resolve, reject) => {
        verifyCognitoToken(req, res, (error) => {
          if (error) {
            reject(error);
          } else {
            cognitoSuccess = true;
            resolve();
          }
        });
      });
      
      // If Cognito succeeded and user was properly set
      if (cognitoSuccess && req.user) {
        req.authType = 'cognito';
        
        // Check if user has admin privileges (Cognito)
        if (!req.user.isAdmin) {
          console.log('❌ [Auth Debug] User is not admin:', req.user.username, 'Groups:', req.user.groups);
          return res.status(403).json({
            success: false,
            message: 'Insufficient permissions - Admin role required'
          });
        }
        
        console.log('✅ [Auth Debug] Cognito authentication successful!');
        console.log('✅ [Auth Debug] User:', req.user.username, 'Admin:', req.user.isAdmin);
        return next();
      } else {
        throw new Error('User not set after Cognito verification');
      }
      
    } catch (cognitoError) {
      // Cognito verification failed, try legacy JWT
      console.log('⚠️ [Auth Debug] Cognito verification failed:', cognitoError.message);
      console.log('🔄 [Auth Debug] Trying legacy JWT authentication...');
      
      try {
        // Verify legacy JWT token
        const decoded = jwt.verify(token, JWT_SECRET);
        
        // Check if user has admin role
        if (decoded.role !== 'admin') {
          return res.status(403).json({
            success: false,
            message: 'Insufficient permissions'
          });
        }
        
        // Add user info to request object
        req.user = {
          username: decoded.username,
          role: decoded.role,
          timestamp: decoded.timestamp,
          isAdmin: decoded.role === 'admin'
        };
        req.authType = 'legacy';
        
        console.log('✅ Legacy JWT authentication successful for user:', req.user.username);
        return next();
        
      } catch (jwtError) {
        // Both authentication methods failed
        if (jwtError.name === 'TokenExpiredError') {
          return res.status(401).json({
            success: false,
            message: 'Token has expired'
          });
        } else if (jwtError.name === 'JsonWebTokenError') {
          return res.status(401).json({
            success: false,
            message: 'Invalid token'
          });
        }
        
        console.error('Both auth methods failed:', { cognito: cognitoError.message, jwt: jwtError.message });
        return res.status(401).json({
          success: false,
          message: 'Authentication failed'
        });
      }
    }
  } catch (error) {
    console.error('Combined auth middleware error:', error);
    return res.status(500).json({
      success: false,
      message: 'Internal server error during authentication'
    });
  }
};

/**
 * Optional combined authentication
 * Allows both authenticated and non-authenticated requests
 */
const optionalCombinedAuth = async (req, res, next) => {
  try {
    const authHeader = req.headers.authorization;
    
    if (!authHeader || !authHeader.startsWith('Bearer ')) {
      return next();
    }

    // Try combined auth but don't fail if it doesn't work
    await new Promise((resolve) => {
      const mockRes = {
        status: () => ({
          json: () => resolve()
        })
      };
      
      combinedAuthMiddleware(req, mockRes, () => resolve()).catch(() => resolve());
    });
    
    next();
  } catch (error) {
    console.error('Optional combined auth error:', error);
    next();
  }
};

module.exports = {
  combinedAuthMiddleware,
  optionalCombinedAuth,
  // Export original middlewares for backward compatibility
  authMiddleware: combinedAuthMiddleware,
  optionalAuth: optionalCombinedAuth
};