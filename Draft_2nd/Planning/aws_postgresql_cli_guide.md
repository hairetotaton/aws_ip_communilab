# AWS RDS PostgreSQL & CLI Tools Comprehensive Guide

A complete guide for creating AWS RDS PostgreSQL databases via CLI, setting up PostgreSQL client tools, and managing database connections effectively.

## Table of Contents

1. [AWS RDS PostgreSQL Creation](#aws-rds-postgresql-creation)
2. [PostgreSQL CLI Tools](#postgresql-cli-tools)
3. [Connection Methods](#connection-methods)
4. [Best Practices](#best-practices)
5. [Troubleshooting](#troubleshooting)

---

## AWS RDS PostgreSQL Creation

### Prerequisites

- AWS CLI installed and configured
- Proper IAM permissions for RDS operations
- VPC and security groups configured

### Aurora PostgreSQL Cluster Creation

#### Basic Aurora PostgreSQL Cluster

```bash
aws rds create-db-cluster \
    --db-cluster-identifier my-pg-cluster \
    --engine aurora-postgresql \
    --master-username admin \
    --master-user-password SecurePassword123! \
    --db-subnet-group-name default \
    --vpc-security-group-ids sg-0b9130572daf3dc16
```

#### Aurora PostgreSQL with Serverless v2

```bash
aws rds create-db-cluster \
    --db-cluster-identifier my-sv2-cluster \
    --engine aurora-postgresql \
    --engine-version 15.2-limitless \
    --storage-type aurora-iopt1 \
    --serverless-v2-scaling-configuration MinCapacity=2,MaxCapacity=16 \
    --enable-limitless-database \
    --master-username myuser \
    --master-user-password mypassword \
    --enable-cloudwatch-logs-exports postgresql
```

#### Create DB Instance for Aurora Cluster

After creating the cluster, you must create the writer instance:

```bash
aws rds create-db-instance \
    --db-instance-identifier my-sv2-instance \
    --db-cluster-identifier my-sv2-cluster \
    --engine aurora-postgresql \
    --db-instance-class db.serverless
```

### Standard RDS PostgreSQL Instance

#### Basic RDS Instance

```bash
aws rds create-db-instance \
    --db-instance-identifier pg-instance \
    --db-instance-class db.t3.micro \
    --engine postgres \
    --master-username admin \
    --master-user-password SecurePassword123! \
    --allocated-storage 20 \
    --storage-type gp2 \
    --vpc-security-group-ids sg-12345abc \
    --db-subnet-group-name default
```

#### RDS Instance with Custom Parameters

```bash
aws rds create-db-instance \
    --db-instance-identifier pg-production \
    --db-instance-class db.r5.large \
    --engine postgres \
    --engine-version 15.4 \
    --master-username dbadmin \
    --master-user-password MySecurePassword123! \
    --allocated-storage 100 \
    --storage-type io1 \
    --iops 1000 \
    --storage-encrypted \
    --backup-retention-period 7 \
    --preferred-backup-window "03:00-04:00" \
    --preferred-maintenance-window "sun:04:00-sun:05:00" \
    --multi-az \
    --publicly-accessible false \
    --vpc-security-group-ids sg-12345abc \
    --db-subnet-group-name my-subnet-group \
    --db-parameter-group-name my-pg-params \
    --enable-performance-insights \
    --monitoring-interval 60 \
    --monitoring-role-arn arn:aws:iam::123456789012:role/rds-monitoring-role
```

### Network Configuration

#### Create DB Subnet Group

```bash
aws rds create-db-subnet-group \
    --db-subnet-group-name my-pg-subnet-group \
    --db-subnet-group-description "PostgreSQL subnet group" \
    --subnet-ids '["subnet-0a1dc4e1a6f123456","subnet-070dd7ecb3aaaaaaa","subnet-00f5b198bc0abcdef"]'
```

#### Create Security Group

```bash
# Create security group
aws ec2 create-security-group \
    --group-name postgresql-sg \
    --description "PostgreSQL database access" \
    --vpc-id vpc-12345678

# Allow PostgreSQL access (port 5432)
aws ec2 authorize-security-group-ingress \
    --group-id sg-903004f8 \
    --protocol tcp \
    --port 5432 \
    --cidr 10.0.0.0/8
```

### Parameter Groups

#### Create Custom Parameter Group

```bash
aws rds create-db-parameter-group \
    --db-parameter-group-name my-postgres-params \
    --db-parameter-group-family postgres15 \
    --description "Custom PostgreSQL parameters"
```

#### Modify Parameters

```bash
aws rds modify-db-parameter-group \
    --db-parameter-group-name my-postgres-params \
    --parameters "ParameterName=shared_preload_libraries,ParameterValue='pg_stat_statements',ApplyMethod=pending-reboot" \
                 "ParameterName=log_statement,ParameterValue=all,ApplyMethod=immediate"
```

### Monitoring and Backup

#### Create DB Snapshot

```bash
aws rds create-db-snapshot \
    --db-instance-identifier pg-instance \
    --db-snapshot-identifier pg-instance-snapshot-$(date +%Y%m%d%H%M%S)
```

#### Enable Enhanced Monitoring

```bash
aws rds modify-db-instance \
    --db-instance-identifier pg-instance \
    --monitoring-interval 60 \
    --monitoring-role-arn arn:aws:iam::123456789012:role/rds-monitoring-role
```

---

## PostgreSQL CLI Tools

### Standard PostgreSQL Tools (psql)

#### Installation Methods

**Ubuntu/Debian:**
```bash
# Install PostgreSQL client tools
sudo apt-get update
sudo apt-get install postgresql-client

# Install specific version
sudo apt-get install postgresql-client-15
```

**RHEL/CentOS/Amazon Linux:**
```bash
# Install PostgreSQL repository
sudo yum install -y https://download.postgresql.org/pub/repos/yum/reporpms/EL-7-x86_64/pgdg-redhat-repo-latest.noarch.rpm

# Install client tools
sudo yum install -y postgresql15
```

**macOS:**
```bash
# Using Homebrew
brew install postgresql

# Using MacPorts
sudo port install postgresql15
```

**Windows:**
```bash
# Download from PostgreSQL website or use chocolatey
choco install postgresql
```

#### Basic psql Usage

**Check psql version:**
```bash
psql --version
```

**Connect to database:**
```bash
# Connect to local database
psql dbname

# Connect with username
psql -U username dbname

# Connect to remote host
psql -h hostname -p 5432 -U username dbname

# Connect with full URI
psql postgresql://username:password@hostname:5432/dbname
```

**Common psql meta-commands:**
```sql
-- List databases
\l

-- Connect to database
\c database_name

-- List tables
\dt

-- Describe table
\d table_name

-- List users/roles
\du

-- Show current connection info
\conninfo

-- Get help
\?

-- Quit
\q
```

### Enhanced CLI Tool: pgcli

#### Installation

**Using pip:**
```bash
pip install -U pgcli
```

**Ubuntu/Debian:**
```bash
sudo apt-get install pgcli
```

**macOS:**
```bash
brew install pgcli
```

**Using pipx (recommended):**
```bash
pipx install pgcli
```

**Using Docker:**
```bash
docker run --rm -ti pgcli pgcli --help
```

#### pgcli Features

- **Autocompletion:** Smart completion for SQL keywords, table names, columns
- **Syntax highlighting:** Color-coded SQL syntax
- **Multi-line queries:** Better handling of complex queries
- **Query history:** Persistent command history
- **Named queries:** Save frequently used queries

#### pgcli Usage Examples

**Basic connection:**
```bash
# Connect to local database
pgcli dbname

# Connect with URI
pgcli postgresql://user:password@localhost:5432/mydb

# Connect with SSL
pgcli postgres://user@example.com:5432/mydb?sslmode=require
```

**Advanced connection with SSL:**
```bash
export PGSSLMODE="verify-full"
export PGSSLCERT="/path/to/client.crt"
export PGSSLKEY="/path/to/client.key"
export PGSSLROOTCERT="/path/to/ca.crt"
pgcli -h localhost -p 5432 -U username postgres
```

**pgcli Special Commands:**
```sql
-- Refresh autocompletion cache
\refresh

-- Save named query
\ns myquery SELECT * FROM users WHERE active = true

-- List named queries
\n+

-- Execute named query
\n myquery

-- Delete named query
\nd myquery

-- Watch query (execute periodically)
SELECT * FROM pg_stat_activity; \watch 5

-- Toggle timing
\timing

-- Toggle expanded output
\x
```

### Other Useful PostgreSQL Tools

#### pg_dump and pg_restore

```bash
# Backup database
pg_dump -h hostname -U username -d dbname > backup.sql

# Backup in custom format
pg_dump -h hostname -U username -Fc dbname > backup.dump

# Restore from SQL
psql -h hostname -U username -d dbname < backup.sql

# Restore from custom format
pg_restore -h hostname -U username -d dbname backup.dump
```

#### pg_isready

```bash
# Check if server is ready
pg_isready -h hostname -p 5432

# Check with timeout
pg_isready -h hostname -p 5432 -t 10
```

---

## Connection Methods

### Environment Variables

Set up PostgreSQL environment variables for easier connections:

```bash
# Add to ~/.bashrc or ~/.zshrc
export PGHOST=your-rds-endpoint.region.rds.amazonaws.com
export PGPORT=5432
export PGDATABASE=mydb
export PGUSER=dbuser
export PGPASSWORD=password  # Not recommended for security

# Better: use .pgpass file
echo "hostname:port:database:username:password" >> ~/.pgpass
chmod 600 ~/.pgpass
```

### Connection Strings

#### Standard PostgreSQL URI Format
```
postgresql://[user[:password]@][netloc][:port][/dbname][?param1=value1&...]
```

**Examples:**
```bash
# Basic connection
postgresql://user@localhost/mydb

# With password
postgresql://user:pass@localhost/mydb

# With SSL
postgresql://user:pass@host:5432/mydb?sslmode=require

# AWS RDS with SSL
postgresql://admin:password@mydb.cluster-xyz.us-west-2.rds.amazonaws.com:5432/postgres?sslmode=require
```

### SSL Configuration

#### SSL Modes
- `disable`: No SSL
- `allow`: SSL if available
- `prefer`: SSL preferred (default)
- `require`: SSL required
- `verify-ca`: SSL required, verify CA
- `verify-full`: SSL required, verify CA and hostname

#### SSL Environment Variables
```bash
export PGSSLMODE=require
export PGSSLCERT=/path/to/client-cert.pem
export PGSSLKEY=/path/to/client-key.pem
export PGSSLROOTCERT=/path/to/ca-cert.pem
```

### Connection Pooling

#### Using pgbouncer

**Installation:**
```bash
# Ubuntu/Debian
sudo apt-get install pgbouncer

# Configure /etc/pgbouncer/pgbouncer.ini
[databases]
mydb = host=rds-endpoint.amazonaws.com port=5432 dbname=mydb

[pgbouncer]
listen_port = 6432
listen_addr = *
auth_type = md5
auth_file = /etc/pgbouncer/userlist.txt
pool_mode = transaction
max_client_conn = 100
default_pool_size = 20
```

**Connect through pgbouncer:**
```bash
psql -h localhost -p 6432 -U username mydb
```

---

## Best Practices

### Security

1. **Never use master credentials for applications**
   ```bash
   # Create application-specific user
   CREATE USER app_user WITH PASSWORD 'secure_password';
   GRANT CONNECT ON DATABASE mydb TO app_user;
   GRANT USAGE ON SCHEMA public TO app_user;
   GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app_user;
   ```

2. **Use IAM database authentication when possible**
   ```bash
   aws rds modify-db-instance \
       --db-instance-identifier mydb \
       --enable-iam-database-authentication
   ```

3. **Always use SSL in production**
   ```bash
   # Force SSL connections
   ALTER SYSTEM SET ssl = on;
   ALTER SYSTEM SET ssl_require_ssl = on;
   SELECT pg_reload_conf();
   ```

### Performance

1. **Monitor connection counts**
   ```sql
   SELECT count(*) FROM pg_stat_activity;
   ```

2. **Use connection pooling**
   - Configure pgbouncer or application-level pooling
   - Set appropriate `max_connections` parameter

3. **Optimize queries**
   ```sql
   -- Enable query statistics
   ALTER SYSTEM SET shared_preload_libraries = 'pg_stat_statements';
   
   -- Monitor slow queries
   SELECT query, mean_time, calls 
   FROM pg_stat_statements 
   ORDER BY mean_time DESC 
   LIMIT 10;
   ```

### Backup and Recovery

1. **Automated backups**
   ```bash
   aws rds modify-db-instance \
       --db-instance-identifier mydb \
       --backup-retention-period 7 \
       --preferred-backup-window "03:00-04:00"
   ```

2. **Point-in-time recovery**
   ```bash
   aws rds restore-db-instance-to-point-in-time \
       --source-db-instance-identifier mydb \
       --target-db-instance-identifier mydb-restored \
       --restore-time 2023-12-01T12:00:00Z
   ```

### Monitoring

1. **Enable Performance Insights**
   ```bash
   aws rds modify-db-instance \
       --db-instance-identifier mydb \
       --enable-performance-insights \
       --performance-insights-retention-period 7
   ```

2. **CloudWatch monitoring**
   ```bash
   aws rds modify-db-instance \
       --db-instance-identifier mydb \
       --monitoring-interval 60 \
       --monitoring-role-arn arn:aws:iam::account:role/rds-monitoring-role
   ```

---

## Troubleshooting

### Common Connection Issues

#### 1. Connection Timeout
```bash
# Check security group rules
aws ec2 describe-security-groups --group-ids sg-12345

# Test network connectivity
telnet your-rds-endpoint.amazonaws.com 5432
```

#### 2. Authentication Failed
```bash
# Verify credentials
psql -h endpoint -U username -d postgres -W

# Check pg_hba.conf equivalent (RDS parameter groups)
aws rds describe-db-parameters \
    --db-parameter-group-name default.postgres15 \
    --source user
```

#### 3. SSL Connection Issues
```bash
# Test SSL connection
psql "sslmode=require host=endpoint dbname=postgres user=username"

# Disable SSL for testing
psql "sslmode=disable host=endpoint dbname=postgres user=username"
```

### Performance Issues

#### 1. High Connection Count
```sql
-- Check active connections
SELECT state, count(*) 
FROM pg_stat_activity 
GROUP BY state;

-- Kill idle connections
SELECT pg_terminate_backend(pid) 
FROM pg_stat_activity 
WHERE state = 'idle' 
AND query_start < now() - interval '1 hour';
```

#### 2. Slow Queries
```sql
-- Enable logging
ALTER SYSTEM SET log_min_duration_statement = 1000;
SELECT pg_reload_conf();

-- Check slow queries
SELECT query, mean_time, calls, total_time
FROM pg_stat_statements 
WHERE mean_time > 1000
ORDER BY mean_time DESC;
```

### AWS RDS Specific Issues

#### 1. Parameter Group Changes
```bash
# Apply parameter group changes
aws rds reboot-db-instance --db-instance-identifier mydb

# Check parameter status
aws rds describe-db-parameters \
    --db-parameter-group-name my-params \
    --source user
```

#### 2. Maintenance Windows
```bash
# Modify maintenance window
aws rds modify-db-instance \
    --db-instance-identifier mydb \
    --preferred-maintenance-window "sun:03:00-sun:04:00"
```

### Useful Diagnostic Commands

#### Database Status
```sql
-- Check database size
SELECT pg_size_pretty(pg_database_size('mydb'));

-- Check table sizes
SELECT schemaname, tablename, 
       pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
FROM pg_tables 
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Check connection info
SELECT inet_server_addr(), inet_server_port(), version();
```

#### System Information
```sql
-- Check server uptime
SELECT date_trunc('second', current_timestamp - pg_postmaster_start_time()) as uptime;

-- Check configuration
SHOW all;

-- Check locks
SELECT * FROM pg_locks WHERE NOT granted;
```

---

## Quick Reference

### Essential Commands Cheat Sheet

```bash
# AWS RDS
aws rds create-db-instance --help
aws rds describe-db-instances
aws rds modify-db-instance --help

# PostgreSQL Connection
psql -h host -p port -U user -d database
pgcli postgresql://user:pass@host:port/db

# Common psql commands
\l          # List databases
\c dbname   # Connect to database
\dt         # List tables
\d table    # Describe table
\q          # Quit
```

### Environment Variables Quick Setup

```bash
# Add to shell profile
export PGHOST=your-rds-endpoint.amazonaws.com
export PGPORT=5432
export PGDATABASE=mydb
export PGUSER=dbuser
# Use .pgpass for password

# Create .pgpass
echo "host:port:database:username:password" >> ~/.pgpass
chmod 600 ~/.pgpass
```

This guide provides a comprehensive foundation for working with AWS RDS PostgreSQL databases and PostgreSQL CLI tools. Always refer to the latest AWS and PostgreSQL documentation for the most current features and best practices.