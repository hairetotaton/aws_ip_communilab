/**
 * AWS Cognito Authentication Middleware
 * Validates JWT tokens from AWS Cognito User Pool
 */

const { CognitoJwtVerifier } = require('aws-jwt-verify');

// Configuration from environment variables
const USER_POOL_ID = process.env.COGNITO_USER_POOL_ID || 'us-east-1_8vlHTCU13';
const CLIENT_ID = process.env.COGNITO_CLIENT_ID || '70i8q28rl6arvvh2fvgpb0jmit';
const REGION = process.env.AWS_REGION || 'us-east-1';

// Create the verifier instance
const verifier = CognitoJwtVerifier.create({
  userPoolId: USER_POOL_ID,
  tokenUse: 'access', // Use 'access' token for API authorization
  clientId: CLIENT_ID,
});

/**
 * Middleware to verify Cognito JWT tokens
 * Extracts and validates the Bearer token from Authorization header
 */
const verifyCognitoToken = async (req, res, next) => {
  try {
    // Extract token from Authorization header
    const authHeader = req.headers.authorization;
    
    if (!authHeader) {
      return res.status(401).json({
        success: false,
        message: 'No authorization token provided'
      });
    }

    // Check for Bearer token format
    if (!authHeader.startsWith('Bearer ')) {
      return res.status(401).json({
        success: false,
        message: 'Invalid token format. Use Bearer token'
      });
    }

    // Extract the token
    const token = authHeader.substring(7); // Remove 'Bearer ' prefix
    
    if (!token) {
      return res.status(401).json({
        success: false,
        message: 'Token is missing'
      });
    }

    // Verify the token with Cognito
    const payload = await verifier.verify(token);
    
    // Add user information to request object
    req.user = {
      id: payload.sub, // User ID from Cognito
      username: payload.username || payload['cognito:username'],
      email: payload.email,
      groups: payload['cognito:groups'] || [],
      tokenUse: payload.token_use,
      issuedAt: new Date(payload.iat * 1000),
      expiresAt: new Date(payload.exp * 1000)
    };

    // Check if user is in admin group (optional)
    req.user.isAdmin = req.user.groups.includes('Admins');

    next();
  } catch (error) {
    console.error('Token verification failed:', error);
    
    // Handle specific JWT errors
    if (error.name === 'TokenExpiredError') {
      return res.status(401).json({
        success: false,
        message: 'Token has expired',
        code: 'TOKEN_EXPIRED'
      });
    } else if (error.name === 'JwtNotValidError') {
      return res.status(401).json({
        success: false,
        message: 'Invalid token',
        code: 'INVALID_TOKEN'
      });
    } else if (error.name === 'JwtParseError') {
      return res.status(401).json({
        success: false,
        message: 'Malformed token',
        code: 'MALFORMED_TOKEN'
      });
    }
    
    // Generic error response
    return res.status(401).json({
      success: false,
      message: 'Authentication failed',
      code: 'AUTH_FAILED'
    });
  }
};

/**
 * Middleware to check if user is in admin group
 * Must be used after verifyCognitoToken middleware
 */
const requireAdmin = (req, res, next) => {
  if (!req.user) {
    return res.status(401).json({
      success: false,
      message: 'Authentication required'
    });
  }

  if (!req.user.isAdmin) {
    return res.status(403).json({
      success: false,
      message: 'Admin privileges required',
      code: 'INSUFFICIENT_PRIVILEGES'
    });
  }

  next();
};

/**
 * Optional middleware to verify ID tokens (for user profile operations)
 */
const verifyIdToken = async (req, res, next) => {
  try {
    const authHeader = req.headers.authorization;
    
    if (!authHeader || !authHeader.startsWith('Bearer ')) {
      return res.status(401).json({
        success: false,
        message: 'No authorization token provided'
      });
    }

    const token = authHeader.substring(7);
    
    // Create a verifier for ID tokens
    const idTokenVerifier = CognitoJwtVerifier.create({
      userPoolId: USER_POOL_ID,
      tokenUse: 'id', // Use 'id' token for user identity
      clientId: CLIENT_ID,
    });
    
    const payload = await idTokenVerifier.verify(token);
    
    // Add user profile information to request
    req.userProfile = {
      id: payload.sub,
      email: payload.email,
      emailVerified: payload.email_verified,
      name: payload.name,
      username: payload['cognito:username'],
      groups: payload['cognito:groups'] || [],
      attributes: payload
    };

    next();
  } catch (error) {
    console.error('ID token verification failed:', error);
    
    return res.status(401).json({
      success: false,
      message: 'Invalid ID token'
    });
  }
};

/**
 * Helper function to extract user information from token without verification
 * Useful for logging or non-critical operations
 * WARNING: Do not use for authorization decisions
 */
const decodeToken = (token) => {
  try {
    const parts = token.split('.');
    if (parts.length !== 3) {
      return null;
    }
    
    const payload = JSON.parse(
      Buffer.from(parts[1], 'base64').toString('utf-8')
    );
    
    return payload;
  } catch (error) {
    console.error('Token decode error:', error);
    return null;
  }
};

module.exports = {
  verifyCognitoToken,
  requireAdmin,
  verifyIdToken,
  decodeToken,
  // Export configuration for reference
  config: {
    USER_POOL_ID,
    CLIENT_ID,
    REGION
  }
};