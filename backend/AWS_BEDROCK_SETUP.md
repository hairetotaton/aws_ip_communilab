# AWS Bedrock Claude 3 Sonnet Setup Guide

## Prerequisites

1. AWS Account with Bedrock access
2. Claude 3 Sonnet model enabled in your AWS Bedrock console

## Configuration

1. Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

2. Edit `.env` with your AWS credentials:
```
AWS_REGION=us-east-1  # or your preferred region
AWS_ACCESS_KEY_ID=your_access_key_here
AWS_SECRET_ACCESS_KEY=your_secret_key_here
```

## Alternative: Using AWS CLI Profile

If you have AWS CLI configured, you can use your profile instead:

```bash
export AWS_PROFILE=your_profile_name
```

## Enabling Claude 3 Sonnet in AWS Bedrock

1. Go to AWS Bedrock Console
2. Navigate to "Model access"
3. Enable "Claude 3 Sonnet" model
4. Wait for approval (usually instant)

## Testing

The application will automatically use AWS Bedrock Claude 3 Sonnet for generating responses. If AWS credentials are not configured or the model fails, it will fall back to hardcoded responses.

## Language Support

The chatbot supports both Korean and Chinese languages based on user selection in the initial screen.