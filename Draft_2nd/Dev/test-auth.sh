#!/bin/bash

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Get Cloud9 URL
CLOUD9_URL="https://${C9_PID}.vfs.cloud9.us-east-1.amazonaws.com:8080"
LOCAL_URL="http://localhost:8080"

echo -e "${YELLOW}🔧 Testing Authentication Flow${NC}"
echo "================================================"

# Test 1: Health check
echo -e "\n${YELLOW}1. Testing Health Check...${NC}"
curl -s "${LOCAL_URL}/health" | jq '.'

# Test 2: Test unauthenticated access to admin endpoint
echo -e "\n${YELLOW}2. Testing Unauthenticated Access to Admin API...${NC}"
response=$(curl -s -w "\n%{http_code}" "${LOCAL_URL}/api/admin/dashboard")
http_code=$(echo "$response" | tail -n 1)
body=$(echo "$response" | head -n -1)

if [ "$http_code" = "401" ]; then
    echo -e "${GREEN}✅ Correctly returned 401 for unauthenticated request${NC}"
    echo "$body" | jq '.'
else
    echo -e "${RED}❌ Expected 401, got $http_code${NC}"
    echo "$body" | jq '.'
fi

# Test 3: Test public client registration endpoint
echo -e "\n${YELLOW}3. Testing Public Client Registration Endpoint...${NC}"
response=$(curl -s -w "\n%{http_code}" -X POST "${LOCAL_URL}/api/clients" \
    -H "Content-Type: application/json" \
    -d '{
        "name": "Test User",
        "email": "test'$(date +%s)'@example.com",
        "phone": "010-1234-5678",
        "companyName": "Test Company",
        "jobTitle": "Developer"
    }')
http_code=$(echo "$response" | tail -n 1)
body=$(echo "$response" | head -n -1)

if [ "$http_code" = "201" ]; then
    echo -e "${GREEN}✅ Client registration successful${NC}"
    echo "$body" | jq '.'
else
    echo -e "${RED}❌ Client registration failed with $http_code${NC}"
    echo "$body" | jq '.'
fi

# Test 4: Test protected client list endpoint
echo -e "\n${YELLOW}4. Testing Protected Client List Endpoint (No Auth)...${NC}"
response=$(curl -s -w "\n%{http_code}" "${LOCAL_URL}/api/clients")
http_code=$(echo "$response" | tail -n 1)
body=$(echo "$response" | head -n -1)

if [ "$http_code" = "401" ]; then
    echo -e "${GREEN}✅ Correctly returned 401 for protected endpoint${NC}"
    echo "$body" | jq '.'
else
    echo -e "${RED}❌ Expected 401, got $http_code${NC}"
    echo "$body" | jq '.'
fi

# Test 5: Check Cognito health
echo -e "\n${YELLOW}5. Testing Cognito Health Endpoint...${NC}"
curl -s "${LOCAL_URL}/api/cognito/health" | jq '.'

echo -e "\n${YELLOW}================================================${NC}"
echo -e "${GREEN}✅ Authentication tests complete!${NC}"
echo -e "${YELLOW}Please check the backend logs for debug information${NC}"
echo -e "\n${YELLOW}To test in Cloud9 browser:${NC}"
echo -e "Admin Login: ${CLOUD9_URL}/admin/login"
echo -e "Client Portal: ${CLOUD9_URL}"