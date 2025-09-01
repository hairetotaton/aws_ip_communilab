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
    // Get token from header
    const authHeader = req.headers.authorization;
    
    if (!authHeader) {
      return res.status(401).json({
        success: false,
        message: 'No authorization header provided'
      });
    }

    // Check if header format is correct (Bearer <token>)
    if (!authHeader.startsWith('Bearer ')) {
      return res.status(401).json({
        success: false,
        message: 'Invalid authorization header format'
      });
    }

    const token = authHeader.substring(7);

    // First, try to verify as Cognito token
    try {
      // Use Cognito verification
      await new Promise((resolve, reject) => {
        const mockReq = { headers: { authorization: authHeader } };
        const mockRes = {
          status: (code) => ({
            json: (data) => reject(new Error(data.message))
          })
        };
        const mockNext = (error) => {
          if (error) reject(error);
          else resolve();
        };
        
        verifyCognitoToken(mockReq, mockRes, mockNext).then(() => {
          req.user = mockReq.user;
          req.authType = 'cognito';
          resolve();
        }).catch(reject);
      });
      
      // Check if user has admin privileges (Cognito)
      if (!req.user.isAdmin) {
        return res.status(403).json({
          success: false,
          message: 'Insufficient permissions - Admin role required'
        });
      }
      
      console.log('✅ Cognito authentication successful for user:', req.user.username);
      return next();
      
    } catch (cognitoError) {
      // Cognito verification failed, try legacy JWT
      console.log('Cognito verification failed, trying legacy JWT...');
      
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