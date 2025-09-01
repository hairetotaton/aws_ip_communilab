#!/bin/bash

# Clear Cognito session for testing
# This script logs out the admin user session from Cognito

echo "Clearing Cognito session for admin@communilab.com..."

# Global sign out for the user
aws cognito-idp admin-user-global-sign-out \
  --user-pool-id us-east-1_8vlHTCU13 \
  --username admin@communilab.com \
  --region us-east-1

if [ $? -eq 0 ]; then
  echo "✅ Cognito session cleared successfully"
  echo "User will need to login again at /admin/login"
else
  echo "⚠️ Failed to clear Cognito session"
  echo "Note: This may fail if the user is not currently signed in"
fi

echo ""
echo "To test the login flow:"
echo "1. Clear browser cache/localStorage"
echo "2. Navigate to http://localhost:8080/admin/login"
echo "3. Login with: admin@communilab.com / Admin@2025!"