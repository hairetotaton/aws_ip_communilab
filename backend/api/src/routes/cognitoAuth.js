/**
 * AWS Cognito Authentication Routes
 * These routes handle authentication with AWS Cognito User Pool
 */

const express = require('express');
const router = express.Router();
const { verifyCognitoToken, requireAdmin, verifyIdToken } = require('../middleware/cognitoAuth');

/**
 * @route   GET /api/cognito/verify
 * @desc    Verify Cognito access token and return user information
 * @access  Private (requires valid Cognito token)
 */
router.get('/verify', verifyCognitoToken, (req, res) => {
  res.json({
    success: true,
    message: 'Token is valid',
    user: req.user
  });
});

/**
 * @route   GET /api/cognito/profile
 * @desc    Get user profile from ID token
 * @access  Private (requires valid Cognito ID token)
 */
router.get('/profile', verifyIdToken, (req, res) => {
  res.json({
    success: true,
    message: 'Profile retrieved',
    profile: req.userProfile
  });
});

/**
 * @route   GET /api/cognito/admin/check
 * @desc    Check if user has admin privileges
 * @access  Private (requires valid Cognito token with admin group)
 */
router.get('/admin/check', verifyCognitoToken, requireAdmin, (req, res) => {
  res.json({
    success: true,
    message: 'User has admin privileges',
    user: req.user
  });
});

/**
 * @route   GET /api/cognito/session
 * @desc    Get current session information
 * @access  Private (requires valid Cognito token)
 */
router.get('/session', verifyCognitoToken, (req, res) => {
  const now = new Date();
  const expiresIn = Math.floor((req.user.expiresAt - now) / 1000);
  
  res.json({
    success: true,
    session: {
      user: req.user,
      expiresIn: expiresIn > 0 ? expiresIn : 0,
      expiresAt: req.user.expiresAt,
      isValid: expiresIn > 0
    }
  });
});

/**
 * @route   POST /api/cognito/logout
 * @desc    Logout endpoint (client-side token removal)
 * @access  Private (requires valid Cognito token)
 */
router.post('/logout', verifyCognitoToken, (req, res) => {
  // Note: Cognito tokens cannot be invalidated server-side
  // The client should remove tokens from storage
  // For additional security, you could maintain a token blacklist in Redis
  
  res.json({
    success: true,
    message: 'Logout successful. Please remove tokens from client storage.',
    user: req.user.username
  });
});

/**
 * @route   GET /api/cognito/health
 * @desc    Health check for Cognito integration
 * @access  Public
 */
router.get('/health', (req, res) => {
  const { config } = require('../middleware/cognitoAuth');
  
  res.json({
    success: true,
    message: 'Cognito authentication service is healthy',
    config: {
      userPoolId: config.USER_POOL_ID,
      clientId: config.CLIENT_ID,
      region: config.REGION,
      configured: !!(config.USER_POOL_ID && config.CLIENT_ID)
    }
  });
});

module.exports = router;