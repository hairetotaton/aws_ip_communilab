# AWS Cognito Setup Guide for CommuniLab Admin Dashboard

This guide will walk you through setting up AWS Cognito User Pool for the CommuniLab admin dashboard authentication in the us-east-1 region.

## Prerequisites

- AWS Account with access to Cognito service
- AWS CLI configured (optional, for advanced setup)
- Access to create resources in us-east-1 region

## Step 1: Create Cognito User Pool

### 1.1 Navigate to Amazon Cognito

1. Log in to [AWS Console](https://console.aws.amazon.com)
2. Make sure you're in **us-east-1 (N. Virginia)** region
3. Search for "Cognito" in the services search bar
4. Click on "Amazon Cognito"

### 1.2 Create User Pool

1. Click **"Create user pool"**
2. Configure sign-in experience:
   - **Cognito user pool sign-in options**: 
     - (필수) User name
     - (필수) Email
   - **User name requirements**:
     - (권장) Allow users to sign in with a preferred user name
   - Click **Next**

3. Configure security requirements:
   - **Password policy**:
     - Minimum length: 8
     - (필수) Require numbers
     - (필수) Require special character
     - (필수) Require uppercase letters
     - (필수) Require lowercase letters
   - **Multi-factor authentication**:
     - Choose "Optional MFA" (recommended for admin users)
     - MFA methods: Authenticator apps (권장)
   - **Account recovery**:
     - (권장) Enable self-service account recovery
     - Delivery method: Email only
   - Click **Next**

4. Configure sign-up experience:
   - **Self-registration**: Disable (admins will be created manually)
   - **Attribute verification**: Email
   - **Required attributes**:
     - (필수) email
     - (필수) name
   - Click **Next**

5. Configure message delivery:
   - **Email provider**: Cognito (for development)
   - For production, consider using Amazon SES
   - Click **Next**

6. Integrate your app:
   - **User pool name**: `communilab-admin-pool`
   - **App client name**: `communilab-admin-client`
   - **Client secret**: Don't generate (for public client)
   - **Advanced app client settings**:
     - Authentication flows:
       - (필수) ALLOW_USER_SRP_AUTH
       - (필수) ALLOW_REFRESH_TOKEN_AUTH
   - Click **Next**

7. Review and create:
   - Review all settings
   - Click **"Create user pool"**

### 1.3 Note Your IDs

After creation, note down:
- **User Pool ID**: `us-east-1_XXXXXXXXX`
- **App Client ID**: `XXXXXXXXXXXXXXXXXXXXXXXXXX`

## Step 2: Create Admin Group

### 2.1 Navigate to User Pool

1. Click on your newly created user pool
2. Go to the **"Groups"** tab
3. Click **"Create group"**

### 2.2 Create Admins Group

1. **Group name**: `Admins`
2. **Description**: `Admin users with full dashboard access`
3. **IAM role**: Leave empty (optional)
4. **Precedence**: `0` (highest priority)
5. Click **"Create group"**

## Step 3: Create Admin Users

### 3.1 Create User via Console

1. In your User Pool, go to **"Users"** tab
2. Click **"Create user"**
3. Fill in user details:
   - **User name**: `admin` (or desired username)
   - **Email address**: Admin's email
   - **Temporary password**: Set a strong temporary password
   - (필수) Mark email address as verified
   - Click **"Create user"**

### 3.2 Add User to Admin Group

1. Click on the created user
2. Go to **"Group memberships"** tab
3. Click **"Add user to group"**
4. Select **"Admins"** group
5. Click **"Add"**

### 3.3 Alternative: Create User via AWS CLI

```bash
# Create user
aws cognito-idp admin-create-user \
  --user-pool-id us-east-1_XXXXXXXXX \
  --username admin \
  --user-attributes Name=email,Value=admin@example.com Name=email_verified,Value=true \
  --temporary-password "TempPassword123!" \
  --message-action SUPPRESS \
  --region us-east-1

# Add user to Admins group
aws cognito-idp admin-add-user-to-group \
  --user-pool-id us-east-1_XXXXXXXXX \
  --username admin \
  --group-name Admins \
  --region us-east-1
```

## Step 4: Configure Frontend Application

### 4.1 Update Environment Variables

1. Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

2. Edit `.env` file with your Cognito details:
```env
# AWS Cognito Configuration
VITE_COGNITO_USER_POOL_ID=us-east-1_XXXXXXXXX
VITE_COGNITO_CLIENT_ID=XXXXXXXXXXXXXXXXXXXXXXXXXX
```

### 4.2 Update App.tsx to Use Cognito

Update your `App.tsx` to use the Cognito components:

```typescript
import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { CognitoAuthProvider } from './contexts/CognitoAuthContext';
import CognitoProtectedRoute from './components/CognitoProtectedRoute';
import CognitoLoginPage from './pages/CognitoLoginPage';
import AdminDashboard from './pages/AdminDashboard';

function App() {
  return (
    <CognitoAuthProvider>
      <Router>
        <Routes>
          <Route path="/admin/login" element={<CognitoLoginPage />} />
          <Route 
            path="/admin/dashboard" 
            element={
              <CognitoProtectedRoute>
                <AdminDashboard />
              </CognitoProtectedRoute>
            } 
          />
          <Route path="/admin" element={<Navigate to="/admin/dashboard" replace />} />
          <Route path="/" element={<Navigate to="/admin/login" replace />} />
        </Routes>
      </Router>
    </CognitoAuthProvider>
  );
}

export default App;
```

## Step 5: Testing

### 5.1 Start the Application

```bash
npm run dev
```

### 5.2 Test Login Flow

1. Navigate to `http://localhost:5173/admin/login`
2. Enter admin credentials:
   - Username: `admin` (or email)
   - Password: Temporary password you set
3. On first login, you'll be prompted to set a new password
4. After setting new password, you should be redirected to dashboard

### 5.3 Verify Admin Access

- Only users in the "Admins" group can access the dashboard
- Non-admin users will see an "Access Denied" message

## Step 6: Production Considerations

### 6.1 Security Best Practices

1. **Enable MFA**: Require MFA for all admin users
2. **Password Policy**: Enforce strong password requirements
3. **Session Management**: Configure appropriate session timeout
4. **HTTPS Only**: Always use HTTPS in production
5. **Rate Limiting**: Enable advanced security features

### 6.2 Monitoring and Logging

1. Enable CloudWatch logging for Cognito
2. Set up CloudWatch alarms for:
   - Failed authentication attempts
   - Account lockouts
   - Unusual activity patterns

### 6.3 Backup and Recovery

1. Document all Cognito configurations
2. Implement user backup strategies
3. Test account recovery procedures

## Troubleshooting

### Common Issues

1. **"User Pool not found"**
   - Verify User Pool ID is correct
   - Check you're in the correct region (us-east-1)

2. **"Invalid UserPoolId or ClientId"**
   - Double-check IDs in `.env` file
   - Ensure no extra spaces in environment variables

3. **"User is not in admin group"**
   - Verify user is added to "Admins" group in Cognito console
   - Check group name matches exactly (case-sensitive)

4. **"Password does not meet requirements"**
   - Ensure password meets all policy requirements
   - Check for special characters, numbers, uppercase, and lowercase

### Support Resources

- [AWS Cognito Documentation](https://docs.aws.amazon.com/cognito/)
- [Amplify Auth Documentation](https://docs.amplify.aws/lib/auth/getting-started/)
- [AWS Support Center](https://console.aws.amazon.com/support/)

## Next Steps

After completing the setup:

1. Test the authentication flow thoroughly
2. Configure backup authentication methods
3. Set up monitoring and alerts
4. Document admin user management procedures
5. Plan for user onboarding and offboarding

---

**Note**: Remember to keep your Cognito User Pool ID and Client ID secure. Never commit them to public repositories. Use environment variables and secure secret management in production.
