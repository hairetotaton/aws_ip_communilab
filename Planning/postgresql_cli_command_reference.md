# PostgreSQL CLI Command Reference

Quick reference guide for AWS RDS PostgreSQL creation and PostgreSQL CLI tools usage.

## Table of Contents

1. [AWS CLI - RDS PostgreSQL Commands](#aws-cli---rds-postgresql-commands)
2. [PostgreSQL Client Commands (psql)](#postgresql-client-commands-psql)
3. [Enhanced CLI (pgcli) Commands](#enhanced-cli-pgcli-commands)
4. [Connection Strings & Environment Variables](#connection-strings--environment-variables)
5. [Database Administration Commands](#database-administration-commands)
6. [Performance & Monitoring Commands](#performance--monitoring-commands)

---

## AWS CLI - RDS PostgreSQL Commands

### Database Creation

#### Aurora PostgreSQL Cluster
```bash
# Basic Aurora PostgreSQL cluster
aws rds create-db-cluster \
    --db-cluster-identifier CLUSTER_NAME \
    --engine aurora-postgresql \
    --master-username USERNAME \
    --master-user-password PASSWORD \
    --db-subnet-group-name SUBNET_GROUP \
    --vpc-security-group-ids SECURITY_GROUP_ID

# Aurora Serverless v2
aws rds create-db-cluster \
    --db-cluster-identifier CLUSTER_NAME \
    --engine aurora-postgresql \
    --engine-version 15.2-limitless \
    --serverless-v2-scaling-configuration MinCapacity=2,MaxCapacity=16 \
    --master-username USERNAME \
    --master-user-password PASSWORD
```

#### Standard RDS PostgreSQL
```bash
# Basic RDS instance
aws rds create-db-instance \
    --db-instance-identifier INSTANCE_NAME \
    --db-instance-class db.t3.micro \
    --engine postgres \
    --master-username USERNAME \
    --master-user-password PASSWORD \
    --allocated-storage 20

# Production RDS instance
aws rds create-db-instance \
    --db-instance-identifier INSTANCE_NAME \
    --db-instance-class db.r5.large \
    --engine postgres \
    --engine-version 15.4 \
    --master-username USERNAME \
    --master-user-password PASSWORD \
    --allocated-storage 100 \
    --storage-type io1 \
    --iops 1000 \
    --storage-encrypted \
    --backup-retention-period 7 \
    --multi-az \
    --publicly-accessible false
```

### Database Management
```bash
# List DB instances
aws rds describe-db-instances

# Get specific instance info
aws rds describe-db-instances --db-instance-identifier INSTANCE_NAME

# Modify instance
aws rds modify-db-instance \
    --db-instance-identifier INSTANCE_NAME \
    --db-instance-class db.r5.xlarge \
    --apply-immediately

# Delete instance
aws rds delete-db-instance \
    --db-instance-identifier INSTANCE_NAME \
    --skip-final-snapshot

# Create snapshot
aws rds create-db-snapshot \
    --db-instance-identifier INSTANCE_NAME \
    --db-snapshot-identifier SNAPSHOT_NAME

# Restore from snapshot
aws rds restore-db-instance-from-db-snapshot \
    --db-instance-identifier NEW_INSTANCE_NAME \
    --db-snapshot-identifier SNAPSHOT_NAME
```

### Network & Security
```bash
# Create subnet group
aws rds create-db-subnet-group \
    --db-subnet-group-name SUBNET_GROUP_NAME \
    --db-subnet-group-description "Description" \
    --subnet-ids '["subnet-1","subnet-2","subnet-3"]'

# Create parameter group
aws rds create-db-parameter-group \
    --db-parameter-group-name PARAM_GROUP_NAME \
    --db-parameter-group-family postgres15 \
    --description "Custom parameters"

# Modify parameters
aws rds modify-db-parameter-group \
    --db-parameter-group-name PARAM_GROUP_NAME \
    --parameters "ParameterName=shared_preload_libraries,ParameterValue='pg_stat_statements',ApplyMethod=pending-reboot"
```

---

## PostgreSQL Client Commands (psql)

### Installation
```bash
# Ubuntu/Debian
sudo apt-get install postgresql-client

# RHEL/CentOS/Amazon Linux
sudo yum install postgresql15

# macOS
brew install postgresql

# Check version
psql --version
```

### Connection
```bash
# Basic connection
psql -h HOSTNAME -p 5432 -U USERNAME -d DATABASE

# Connection with URI
psql postgresql://USERNAME:PASSWORD@HOSTNAME:5432/DATABASE

# Connection with SSL
psql "sslmode=require host=HOSTNAME dbname=DATABASE user=USERNAME"

# Local connection
psql DATABASE_NAME
```

### Meta Commands
```sql
-- Database operations
\l                    -- List databases
\c DATABASE           -- Connect to database
\conninfo            -- Show connection info

-- Schema exploration  
\dt                  -- List tables
\dt+                 -- List tables with sizes
\d TABLE_NAME        -- Describe table
\di                  -- List indexes
\dv                  -- List views
\df                  -- List functions
\dn                  -- List schemas
\du                  -- List users/roles

-- Query operations
\e                   -- Edit query in external editor
\g                   -- Execute last query
\h COMMAND           -- Help for SQL command
\?                   -- Help for psql meta-commands

-- Output control
\x                   -- Toggle expanded output
\timing              -- Toggle timing display
\pset format FORMAT  -- Set output format (table, csv, html, etc.)

-- File operations
\i FILE              -- Execute commands from file
\o FILE              -- Send output to file
\copy TABLE FROM FILE -- Import data from file

-- System
\! COMMAND           -- Execute shell command
\q                   -- Quit
```

### Configuration
```bash
# Environment setup
export PGHOST=hostname
export PGPORT=5432  
export PGDATABASE=mydb
export PGUSER=username
export PGPASSWORD=password  # Not recommended

# Better: use .pgpass file
echo "hostname:port:database:username:password" >> ~/.pgpass
chmod 600 ~/.pgpass

# psql configuration file
echo "\set PROMPT1 '%n@%m:%>%R%x%# '" >> ~/.psqlrc
echo "\timing on" >> ~/.psqlrc
echo "\x auto" >> ~/.psqlrc
```

---

## Enhanced CLI (pgcli) Commands

### Installation
```bash
# Using pip
pip install pgcli

# Ubuntu/Debian
sudo apt-get install pgcli

# macOS
brew install pgcli

# Using pipx (recommended)
pipx install pgcli

# Docker
docker run --rm -ti pgcli pgcli --help
```

### Connection
```bash
# Basic connection
pgcli DATABASE_NAME

# With parameters
pgcli -h HOSTNAME -p 5432 -U USERNAME DATABASE_NAME

# URI connection
pgcli postgresql://USER:PASS@HOST:PORT/DATABASE

# SSL connection
pgcli postgres://user@host:5432/db?sslmode=require
```

### Special Commands
```sql
-- Completion and help
\refresh             -- Refresh auto-completion cache
\?                   -- Help

-- Named queries
\ns NAME QUERY       -- Save named query
\n+                  -- List all named queries  
\n NAME              -- Execute named query
\nd NAME             -- Delete named query

-- Query execution
\watch SECONDS       -- Execute query repeatedly
SELECT * FROM users; \watch 5

-- Output control
\timing              -- Toggle timing
\x                   -- Toggle expanded output
\T FORMAT            -- Set table format

-- File operations
\e [FILE]            -- Edit query in external editor

-- Standard psql commands also work
\l, \dt, \d, \c, etc.
```

### Configuration
```bash
# Config file location: ~/.config/pgcli/config

# Sample config
[main]
smart_completion = True
wider_completion_menu = False
syntax_style = default
key_bindings = emacs
history_file = ~/.config/pgcli/history
```

---

## Connection Strings & Environment Variables

### PostgreSQL URI Format
```
postgresql://[user[:password]@][netloc][:port][/dbname][?param1=value1&...]
```

### Examples
```bash
# Basic
postgresql://user@localhost/mydb

# With password
postgresql://user:pass@localhost/mydb

# Full specification
postgresql://user:pass@host:5432/db?sslmode=require&connect_timeout=10

# AWS RDS
postgresql://admin:pass@mydb.xyz.us-west-2.rds.amazonaws.com:5432/postgres?sslmode=require
```

### Environment Variables
```bash
# Connection parameters
export PGHOST=hostname
export PGPORT=5432
export PGDATABASE=dbname
export PGUSER=username
export PGPASSWORD=password  # Use .pgpass instead

# SSL parameters  
export PGSSLMODE=require
export PGSSLCERT=/path/to/client.crt
export PGSSLKEY=/path/to/client.key
export PGSSLROOTCERT=/path/to/ca.crt

# Other options
export PGCONNECT_TIMEOUT=10
export PGAPPNAME=myapp
```

### SSL Modes
- `disable` - No SSL
- `allow` - SSL if available
- `prefer` - SSL preferred (default)
- `require` - SSL required
- `verify-ca` - SSL + verify CA
- `verify-full` - SSL + verify CA + hostname

---

## Database Administration Commands

### User Management
```sql
-- Create user
CREATE USER username WITH PASSWORD 'password';

-- Grant privileges
GRANT CONNECT ON DATABASE mydb TO username;
GRANT USAGE ON SCHEMA public TO username;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO username;

-- Create role
CREATE ROLE readonly_role;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO readonly_role;
GRANT readonly_role TO username;

-- List users and roles
\du
```

### Database Operations
```sql
-- Create database
CREATE DATABASE mydb WITH OWNER username;

-- Drop database
DROP DATABASE mydb;

-- Database size
SELECT pg_size_pretty(pg_database_size('mydb'));

-- List databases with sizes
SELECT datname, pg_size_pretty(pg_database_size(datname)) 
FROM pg_database 
ORDER BY pg_database_size(datname) DESC;
```

### Schema Management
```sql
-- Create schema
CREATE SCHEMA schema_name;

-- Set search path
SET search_path TO schema_name, public;

-- List schemas
\dn

-- Schema size
SELECT schema_name, 
       pg_size_pretty(sum(pg_total_relation_size(quote_ident(schemaname)||'.'||quote_ident(tablename)))::bigint) as size
FROM pg_tables 
GROUP BY schemaname;
```

### Backup & Restore
```bash
# Backup database
pg_dump -h HOST -U USER -d DATABASE > backup.sql

# Backup with custom format
pg_dump -h HOST -U USER -Fc DATABASE > backup.dump

# Backup specific tables
pg_dump -h HOST -U USER -d DATABASE -t table1 -t table2 > tables_backup.sql

# Restore from SQL
psql -h HOST -U USER -d DATABASE < backup.sql

# Restore from custom format
pg_restore -h HOST -U USER -d DATABASE backup.dump

# Restore with options
pg_restore -h HOST -U USER -d DATABASE --clean --if-exists backup.dump
```

---

## Performance & Monitoring Commands

### Connection Monitoring
```sql
-- Active connections
SELECT count(*) FROM pg_stat_activity;

-- Connections by state
SELECT state, count(*) 
FROM pg_stat_activity 
GROUP BY state;

-- Connection details
SELECT pid, usename, application_name, client_addr, state, query_start, query
FROM pg_stat_activity 
WHERE state != 'idle'
ORDER BY query_start;

-- Kill connections
SELECT pg_terminate_backend(pid) 
FROM pg_stat_activity 
WHERE state = 'idle' 
AND query_start < now() - interval '1 hour';
```

### Query Performance
```sql
-- Enable pg_stat_statements
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

-- Top slow queries
SELECT query, mean_time, calls, total_time
FROM pg_stat_statements 
ORDER BY mean_time DESC 
LIMIT 10;

-- Most frequent queries
SELECT query, calls, mean_time
FROM pg_stat_statements 
ORDER BY calls DESC 
LIMIT 10;

-- Reset statistics
SELECT pg_stat_statements_reset();
```

### Database Statistics
```sql
-- Table sizes
SELECT schemaname, tablename, 
       pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size,
       pg_size_pretty(pg_relation_size(schemaname||'.'||tablename)) as table_size,
       pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename) - pg_relation_size(schemaname||'.'||tablename)) as index_size
FROM pg_tables 
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC
LIMIT 20;

-- Index usage
SELECT schemaname, tablename, indexname, idx_tup_read, idx_tup_fetch
FROM pg_stat_user_indexes 
ORDER BY idx_tup_read DESC;

-- Unused indexes
SELECT schemaname, tablename, indexname, idx_scan
FROM pg_stat_user_indexes 
WHERE idx_scan = 0;
```

### System Information
```sql
-- Server version and uptime
SELECT version();
SELECT date_trunc('second', current_timestamp - pg_postmaster_start_time()) as uptime;

-- Configuration
SHOW all;
SHOW shared_buffers;
SHOW max_connections;

-- Locks
SELECT * FROM pg_locks WHERE NOT granted;

-- Blocking queries
SELECT blocked_locks.pid AS blocked_pid,
       blocked_activity.usename AS blocked_user,
       blocking_locks.pid AS blocking_pid,
       blocking_activity.usename AS blocking_user,
       blocked_activity.query AS blocked_statement,
       blocking_activity.query AS current_statement_in_blocking_process
FROM pg_catalog.pg_locks blocked_locks
JOIN pg_catalog.pg_stat_activity blocked_activity ON blocked_activity.pid = blocked_locks.pid
JOIN pg_catalog.pg_locks blocking_locks ON blocking_locks.locktype = blocked_locks.locktype
AND blocking_locks.database IS NOT DISTINCT FROM blocked_locks.database
JOIN pg_catalog.pg_stat_activity blocking_activity ON blocking_activity.pid = blocking_locks.pid
WHERE NOT blocked_locks.granted;
```

### AWS RDS Specific
```bash
# RDS monitoring
aws rds describe-db-instances --db-instance-identifier INSTANCE_NAME

# Performance Insights
aws rds describe-db-instances \
    --query 'DBInstances[0].{PerformanceInsights:PerformanceInsightsEnabled,MonitoringInterval:MonitoringInterval}'

# Parameter groups
aws rds describe-db-parameters --db-parameter-group-name PARAM_GROUP

# Logs
aws rds describe-db-log-files --db-instance-identifier INSTANCE_NAME
aws rds download-db-log-file-portion \
    --db-instance-identifier INSTANCE_NAME \
    --log-file-name postgresql/postgresql.log.2023-12-01-12
```

---

## Quick Reference Summary

### Most Common Commands
```bash
# Connection
psql -h HOST -U USER -d DB
pgcli postgresql://user:pass@host:port/db

# AWS RDS
aws rds create-db-instance --help
aws rds describe-db-instances

# Database exploration
\l          # List databases
\c dbname   # Connect to database  
\dt         # List tables
\d table    # Describe table
\du         # List users

# Performance
SELECT * FROM pg_stat_activity;
SELECT * FROM pg_stat_statements ORDER BY mean_time DESC LIMIT 10;

# Backup
pg_dump -h HOST -U USER DATABASE > backup.sql
pg_restore -h HOST -U USER -d DATABASE backup.dump
```

### Emergency Commands
```sql
-- Kill all connections to database
SELECT pg_terminate_backend(pid) 
FROM pg_stat_activity 
WHERE datname = 'target_database' AND pid <> pg_backend_pid();

-- Cancel running query
SELECT pg_cancel_backend(PID);

-- Force terminate backend
SELECT pg_terminate_backend(PID);

-- Check disk space
SELECT pg_size_pretty(pg_database_size(current_database()));
```

This reference provides quick access to the most commonly used PostgreSQL CLI commands for both local PostgreSQL installations and AWS RDS instances.