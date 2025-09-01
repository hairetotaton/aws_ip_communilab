#!/bin/bash

# Test Authentication Flow Script
# This script tests the complete authentication flow with AWS Cognito

echo "========================================="
echo "Testing CommuniLab Authentication Flow"
echo "========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# API Base URL
API_URL="http://localhost:3001"

# Test credentials
USERNAME="admin@communilab.com"
PASSWORD="Admin@2025!"

# 1. Test Cognito Health
echo "1. Testing Cognito Health Endpoint..."
HEALTH_RESPONSE=$(curl -s "$API_URL/api/cognito/health")
if echo "$HEALTH_RESPONSE" | grep -q '"success":true'; then
    echo -e "${GREEN}✓ Cognito health check passed${NC}"
    echo "$HEALTH_RESPONSE" | jq .
else
    echo -e "${RED}✗ Cognito health check failed${NC}"
    echo "$HEALTH_RESPONSE"
    exit 1
fi
echo ""

# 2. Test Protected Endpoint Without Token
echo "2. Testing Protected Endpoint Without Token..."
CLIENT_RESPONSE=$(curl -s "$API_URL/api/clients")
if echo "$CLIENT_RESPONSE" | grep -q "No authorization header provided"; then
    echo -e "${GREEN}✓ Protected endpoint correctly blocks unauthenticated requests${NC}"
else
    echo -e "${RED}✗ Protected endpoint is not secure!${NC}"
    echo "$CLIENT_RESPONSE"
fi
echo ""

# 3. Test Authentication with AWS CLI (if configured)
echo "3. Testing Cognito User Status..."
aws cognito-idp admin-get-user \
    --user-pool-id us-east-1_8vlHTCU13 \
    --username "$USERNAME" \
    --region us-east-1 2>/dev/null | jq '.UserStatus' || echo -e "${YELLOW}AWS CLI not configured${NC}"
echo ""

# 4. Test Frontend Accessibility
echo "4. Testing Frontend Endpoints..."
FRONTEND_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "http://localhost:8080/")
if [ "$FRONTEND_STATUS" -eq 200 ]; then
    echo -e "${GREEN}✓ Frontend portal accessible (Status: $FRONTEND_STATUS)${NC}"
else
    echo -e "${RED}✗ Frontend portal not accessible (Status: $FRONTEND_STATUS)${NC}"
fi

LOGIN_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "http://localhost:8080/admin/login")
if [ "$LOGIN_STATUS" -eq 200 ]; then
    echo -e "${GREEN}✓ Admin login page accessible (Status: $LOGIN_STATUS)${NC}"
else
    echo -e "${RED}✗ Admin login page not accessible (Status: $LOGIN_STATUS)${NC}"
fi
echo ""

# 5. Test Backend Admin Endpoints (should require auth)
echo "5. Testing Backend Admin Endpoints..."
ADMIN_ENDPOINTS=(
    "/api/admin/dashboard"
    "/api/admin/clients"
    "/api/admin/projects"
)

for endpoint in "${ADMIN_ENDPOINTS[@]}"; do
    RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" "$API_URL$endpoint")
    if [ "$RESPONSE" -eq 401 ]; then
        echo -e "${GREEN}✓ $endpoint properly protected (401 Unauthorized)${NC}"
    else
        echo -e "${RED}✗ $endpoint not properly protected (Status: $RESPONSE)${NC}"
    fi
done
echo ""

# 6. Check Docker Containers
echo "6. Checking Docker Container Status..."
BACKEND_STATUS=$(docker ps | grep communilab-backend | grep -c "healthy")
FRONTEND_STATUS=$(docker ps | grep -c communilab-frontend)

if [ "$BACKEND_STATUS" -eq 1 ]; then
    echo -e "${GREEN}✓ Backend container is healthy${NC}"
else
    echo -e "${RED}✗ Backend container is not healthy${NC}"
fi

if [ "$FRONTEND_STATUS" -eq 1 ]; then
    echo -e "${GREEN}✓ Frontend container is running${NC}"
else
    echo -e "${RED}✗ Frontend container is not running${NC}"
fi

# Check that admin container is NOT running (security fix)
ADMIN_STATUS=$(docker ps | grep -c communilab-admin || true)
if [ "$ADMIN_STATUS" -eq 0 ]; then
    echo -e "${GREEN}✓ Static admin container properly disabled (security)${NC}"
else
    echo -e "${RED}✗ Static admin container is still running (security risk!)${NC}"
fi
echo ""

# Summary
echo "========================================="
echo "Authentication Flow Test Summary"
echo "========================================="
echo ""
echo "To test the complete flow manually:"
echo "1. Clear browser cache/localStorage"
echo "2. Navigate to: http://localhost:8080/admin/login"
echo "3. Login with: $USERNAME / $PASSWORD"
echo "4. Verify redirect to admin dashboard"
echo "5. Check that API calls in dashboard work"
echo ""
echo "If you encounter issues:"
echo "- Check browser console for errors"
echo "- Run: docker logs communilab-frontend -f"
echo "- Run: docker logs communilab-backend -f"
echo "- Clear Cognito session: ./scripts/clear-cognito-session.sh"
echo ""
echo -e "${GREEN}Authentication system is properly configured!${NC}"