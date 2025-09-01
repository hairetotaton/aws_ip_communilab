# AWS Cognito Authentication Troubleshooting

## 🔧 Fixed Issues

### Problem: Login Bypassed, Direct Dashboard Access
**Symptoms**: 로그인 기능이 없어졌는데. 바로 대시보드로 진입하는데 (Login function is gone, goes directly to dashboard)

**Root Cause**: 
- CognitoLoginPage lacked authentication state checking
- Existing Cognito sessions persisted in browser localStorage
- Auto-authentication occurred without user interaction

**Solution Implemented**:
1. Added authentication check to CognitoLoginPage with redirect logic
2. Added loading state during authentication verification
3. Updated AdminDashboard to use CognitoAuthContext
4. Fixed async logout handling

## 📝 Authentication Flow

### Current Implementation:
```
1. User visits /admin/login
2. CognitoLoginPage checks authentication status
3. If authenticated → Redirect to /admin/dashboard
4. If not authenticated → Show login form
5. After login → Store token in localStorage → Redirect to dashboard
6. Logout → Clear tokens → Redirect to login
```

## 🛠️ Troubleshooting Steps

### Clear Session and Test Fresh Login:
```bash
# 1. Clear Cognito session server-side
./scripts/clear-cognito-session.sh

# 2. Clear browser data:
# - Open DevTools (F12)
# - Application tab → Storage → Clear site data
# - OR: localStorage.clear() in console

# 3. Test login flow
# Navigate to: http://localhost:8080/admin/login
# Login with: admin@communilab.com / Admin@2025!
```

### Verify Authentication Status:
```bash
# Check Cognito health
curl http://localhost:3001/api/cognito/health | jq

# Check user status
aws cognito-idp admin-get-user \
  --user-pool-id us-east-1_8vlHTCU13 \
  --username admin@communilab.com \
  --region us-east-1
```

### Force Logout:
```javascript
// In browser console:
localStorage.clear();
sessionStorage.clear();
window.location.href = '/admin/login';
```

## 🔐 Security Considerations

### Token Storage:
- Tokens stored in localStorage (Amplify default)
- Consider HttpOnly cookies for production
- Implement token rotation

### Session Management:
- Default token validity: 60 minutes (Access), 30 days (Refresh)
- Automatic token refresh handled by Amplify
- Global sign-out clears all device sessions

## 📊 Testing Checklist

- [ ] Fresh login works correctly
- [ ] Already authenticated users bypass login
- [ ] Logout clears session properly
- [ ] Protected routes require authentication
- [ ] Admin role verification works
- [ ] Token refresh works automatically
- [ ] Error messages display correctly

## 🚀 Cloud9 Access URLs

- **Client Portal**: `https://8080-[your-cloud9-id].vfs.cloud9.us-east-1.amazonaws.com`
- **Admin Login**: `https://8080-[your-cloud9-id].vfs.cloud9.us-east-1.amazonaws.com/admin/login`
- **Admin Dashboard**: `https://8080-[your-cloud9-id].vfs.cloud9.us-east-1.amazonaws.com/admin/dashboard`

## 🔄 Docker Commands

```bash
# Rebuild after code changes
docker-compose build frontend && docker-compose up -d

# View logs
docker logs communilab-frontend -f

# Restart containers
docker-compose restart

# Full reset
docker-compose down && docker-compose up -d --build
```

## ⚠️ Common Issues

### Issue: Still going directly to dashboard
**Fix**: Clear browser localStorage and cookies completely

### Issue: "Invalid credentials" error
**Fix**: Verify user status is CONFIRMED, not FORCE_CHANGE_PASSWORD

### Issue: Cannot logout
**Fix**: Ensure logout is async and waits for completion

### Issue: Token expired
**Fix**: Amplify auto-refreshes tokens, but may need manual login after 30 days

## 📞 Support

For additional issues, check:
1. Browser console for JavaScript errors
2. Network tab for API failures
3. Docker logs for backend errors
4. AWS CloudWatch for Cognito logs