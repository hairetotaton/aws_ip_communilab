process.env.NODE_ENV = process.env.NODE_ENV || 'test';
process.env.AWS_REGION = process.env.AWS_REGION || 'us-east-1';
process.env.ALERT_EMAIL_SENDER = process.env.ALERT_EMAIL_SENDER || 'noreply@example.com';
process.env.ALERT_EMAIL_RECIPIENT = process.env.ALERT_EMAIL_RECIPIENT || 'recipient@example.com';

// Database defaults - override via .env.test when running in docker-compose
process.env.DB_HOST = process.env.DB_HOST || 'localhost';
process.env.DB_PORT = process.env.DB_PORT || '5432';
process.env.DB_NAME = process.env.DB_NAME || 'communilab_test';
process.env.DB_USER = process.env.DB_USER || 'communilab';
process.env.DB_PASSWORD = process.env.DB_PASSWORD || 'communilab';
process.env.DB_SSL = process.env.DB_SSL || 'false';
