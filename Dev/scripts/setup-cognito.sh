#!/bin/bash

# AWS Cognito Setup Script for CommuniLab Admin Dashboard
# This script automates the creation of Cognito User Pool and initial admin user
# Requires: AWS CLI configured with appropriate permissions

set -e

# Configuration
REGION="us-east-1"
USER_POOL_NAME="communilab-admin-pool"
APP_CLIENT_NAME="communilab-admin-client"
ADMIN_GROUP_NAME="Admins"
ADMIN_USERNAME="admin"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}==================================${NC}"
echo -e "${GREEN} CommuniLab Cognito Setup Script ${NC}"
echo -e "${GREEN}==================================${NC}"
echo ""

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo -e "${RED}Error: AWS CLI is not installed. Please install it first.${NC}"
    echo "Visit: https://aws.amazon.com/cli/"
    exit 1
fi

# Check AWS credentials
echo -e "${YELLOW}Checking AWS credentials...${NC}"
if ! aws sts get-caller-identity --region $REGION &> /dev/null; then
    echo -e "${RED}Error: AWS credentials not configured or invalid.${NC}"
    echo "Run: aws configure"
    exit 1
fi

echo -e "${GREEN}✓ AWS credentials verified${NC}"
echo ""

# Create User Pool
echo -e "${YELLOW}Creating Cognito User Pool...${NC}"

USER_POOL_ID=$(aws cognito-idp create-user-pool \
    --pool-name "$USER_POOL_NAME" \
    --region $REGION \
    --policies "PasswordPolicy={MinimumLength=8,RequireUppercase=true,RequireLowercase=true,RequireNumbers=true,RequireSymbols=true}" \
    --auto-verified-attributes email \
    --username-attributes email \
    --mfa-configuration OFF \
    --account-recovery-setting "RecoveryMechanisms=[{Priority=1,Name=verified_email}]" \
    --user-attribute-update-settings "AttributesRequireVerificationBeforeUpdate=[email]" \
    --schema \
        "Name=email,AttributeDataType=String,Required=true,Mutable=true" \
        "Name=name,AttributeDataType=String,Required=true,Mutable=true" \
    --query 'UserPool.Id' \
    --output text)

if [ -z "$USER_POOL_ID" ]; then
    echo -e "${RED}Error: Failed to create User Pool${NC}"
    exit 1
fi

echo -e "${GREEN}✓ User Pool created: $USER_POOL_ID${NC}"

# Create App Client
echo -e "${YELLOW}Creating App Client...${NC}"

CLIENT_ID=$(aws cognito-idp create-user-pool-client \
    --user-pool-id $USER_POOL_ID \
    --client-name "$APP_CLIENT_NAME" \
    --region $REGION \
    --no-generate-secret \
    --refresh-token-validity 30 \
    --access-token-validity 60 \
    --id-token-validity 60 \
    --token-validity-units "AccessToken=minutes,IdToken=minutes,RefreshToken=days" \
    --explicit-auth-flows \
        ALLOW_USER_SRP_AUTH \
        ALLOW_REFRESH_TOKEN_AUTH \
    --prevent-user-existence-errors ENABLED \
    --enable-token-revocation \
    --query 'UserPoolClient.ClientId' \
    --output text)

if [ -z "$CLIENT_ID" ]; then
    echo -e "${RED}Error: Failed to create App Client${NC}"
    exit 1
fi

echo -e "${GREEN}✓ App Client created: $CLIENT_ID${NC}"

# Create Admin Group
echo -e "${YELLOW}Creating Admin group...${NC}"

aws cognito-idp create-group \
    --group-name "$ADMIN_GROUP_NAME" \
    --user-pool-id $USER_POOL_ID \
    --description "Admin users with full dashboard access" \
    --precedence 0 \
    --region $REGION

echo -e "${GREEN}✓ Admin group created${NC}"

# Ask if user wants to create an admin user
echo ""
echo -e "${YELLOW}Do you want to create an admin user now? (y/n)${NC}"
read -r CREATE_USER

if [[ $CREATE_USER == "y" || $CREATE_USER == "Y" ]]; then
    echo -e "${YELLOW}Enter admin email address:${NC}"
    read -r ADMIN_EMAIL
    
    echo -e "${YELLOW}Enter temporary password (min 8 chars, must include uppercase, lowercase, number, and symbol):${NC}"
    read -s -r TEMP_PASSWORD
    echo ""
    
    # Create admin user
    echo -e "${YELLOW}Creating admin user...${NC}"
    
    aws cognito-idp admin-create-user \
        --user-pool-id $USER_POOL_ID \
        --username "$ADMIN_EMAIL" \
        --user-attributes Name=email,Value="$ADMIN_EMAIL" Name=email_verified,Value=true Name=name,Value="Admin User" \
        --temporary-password "$TEMP_PASSWORD" \
        --message-action SUPPRESS \
        --region $REGION
    
    echo -e "${GREEN}✓ Admin user created${NC}"
    
    # Add user to admin group
    echo -e "${YELLOW}Adding user to Admin group...${NC}"
    
    aws cognito-idp admin-add-user-to-group \
        --user-pool-id $USER_POOL_ID \
        --username "$ADMIN_EMAIL" \
        --group-name $ADMIN_GROUP_NAME \
        --region $REGION
    
    echo -e "${GREEN}✓ User added to Admin group${NC}"
fi

# Create .env file
echo ""
echo -e "${YELLOW}Creating .env configuration file...${NC}"

ENV_FILE="../frontend/client-portal/.env"

if [ -f "$ENV_FILE" ]; then
    echo -e "${YELLOW}Backing up existing .env file to .env.backup${NC}"
    cp "$ENV_FILE" "$ENV_FILE.backup"
fi

cat > "$ENV_FILE" << EOF
# API Configuration
VITE_API_URL=http://localhost:3002/api

# AWS Cognito Configuration
VITE_COGNITO_USER_POOL_ID=$USER_POOL_ID
VITE_COGNITO_CLIENT_ID=$CLIENT_ID

# Optional: OAuth Configuration (if using social sign-in)
# VITE_COGNITO_DOMAIN=
# VITE_COGNITO_REDIRECT_SIGNIN=http://localhost:5173/admin/dashboard
# VITE_COGNITO_REDIRECT_SIGNOUT=http://localhost:5173/admin/login
EOF

echo -e "${GREEN}✓ .env file created/updated${NC}"

# Display summary
echo ""
echo -e "${GREEN}==================================${NC}"
echo -e "${GREEN}     Setup Complete! 🎉          ${NC}"
echo -e "${GREEN}==================================${NC}"
echo ""
echo -e "${GREEN}Cognito Configuration:${NC}"
echo -e "  Region: ${YELLOW}$REGION${NC}"
echo -e "  User Pool ID: ${YELLOW}$USER_POOL_ID${NC}"
echo -e "  App Client ID: ${YELLOW}$CLIENT_ID${NC}"
echo -e "  Admin Group: ${YELLOW}$ADMIN_GROUP_NAME${NC}"

if [[ $CREATE_USER == "y" || $CREATE_USER == "Y" ]]; then
    echo ""
    echo -e "${GREEN}Admin User Created:${NC}"
    echo -e "  Username: ${YELLOW}$ADMIN_USERNAME${NC}"
    echo -e "  Email: ${YELLOW}$ADMIN_EMAIL${NC}"
    echo -e "  Password: ${YELLOW}[Temporary password set]${NC}"
    echo ""
    echo -e "${YELLOW}Note: User will be prompted to change password on first login${NC}"
fi

echo ""
echo -e "${GREEN}Next Steps:${NC}"
echo "1. Update your App.tsx to use CognitoAuthProvider (see App.cognito.example.tsx)"
echo "2. Start your development server: npm run dev"
echo "3. Test login at: http://localhost:5173/admin/login"

echo ""
echo -e "${YELLOW}Important:${NC}"
echo "- Save the User Pool ID and Client ID securely"
echo "- Never commit .env file to version control"
echo "- For production, configure additional security settings in AWS Console"

# Optional: Open AWS Console
echo ""
echo -e "${YELLOW}Do you want to open AWS Cognito Console? (y/n)${NC}"
read -r OPEN_CONSOLE

if [[ $OPEN_CONSOLE == "y" || $OPEN_CONSOLE == "Y" ]]; then
    URL="https://console.aws.amazon.com/cognito/users/?region=$REGION#/pool/$USER_POOL_ID/details"
    echo -e "${GREEN}Opening: $URL${NC}"
    
    # Try to open URL in browser (works on macOS and some Linux distros)
    if command -v open &> /dev/null; then
        open "$URL"
    elif command -v xdg-open &> /dev/null; then
        xdg-open "$URL"
    else
        echo -e "${YELLOW}Please open this URL in your browser:${NC}"
        echo "$URL"
    fi
fi

echo ""
echo -e "${GREEN}Script completed successfully!${NC}"