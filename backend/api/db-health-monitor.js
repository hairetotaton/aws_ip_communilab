#!/usr/bin/env node

const { Pool } = require('pg');
require('dotenv').config();

/**
 * Database Health Monitoring Script
 * Implements backend reliability principles: fail-fast detection, graceful degradation, comprehensive logging
 */

class DatabaseHealthMonitor {
  constructor() {
    this.pool = new Pool({
      host: process.env.DB_HOST,
      port: process.env.DB_PORT,
      database: process.env.DB_NAME,
      user: process.env.DB_USER,
      password: process.env.DB_PASSWORD,
      ssl: process.env.DB_SSL === 'true' ? { rejectUnauthorized: false } : false,
      
      // Connection pool settings optimized for monitoring
      min: 1,
      max: 3,
      idleTimeoutMillis: 30000,
      connectionTimeoutMillis: 5000,
      
      // Health check timeouts
      query_timeout: 10000,
      statement_timeout: 10000,
    });

    this.healthMetrics = {
      lastCheck: null,
      consecutiveFailures: 0,
      totalChecks: 0,
      successRate: 100,
      avgResponseTime: 0,
      errors: []
    };

    this.maxConsecutiveFailures = 3;
    this.checkInterval = 30000; // 30 seconds
  }

  /**
   * Comprehensive database health check
   * Tests connectivity, query execution, and performance
   */
  async performHealthCheck() {
    const startTime = Date.now();
    let client;
    
    try {
      console.log(`🔍 [${new Date().toISOString()}] Starting database health check...`);
      
      // Test 1: Connection acquisition
      client = await this.pool.connect();
      console.log('✅ Database connection acquired');

      // Test 2: Basic query execution
      const versionResult = await client.query('SELECT version(), now() as current_time');
      const responseTime = Date.now() - startTime;
      console.log(`✅ Query executed successfully (${responseTime}ms)`);

      // Test 3: Database-specific checks
      const dbStatsResult = await client.query(`
        SELECT 
          current_database() as database_name,
          current_user as user_name,
          (SELECT count(*) FROM information_schema.tables WHERE table_schema = 'communilab') as table_count
      `);

      // Test 4: Connection pool status
      const poolStats = {
        totalConnections: this.pool.totalCount,
        idleConnections: this.pool.idleCount,
        waitingClients: this.pool.waitingCount
      };

      // Update metrics
      this.updateSuccessMetrics(responseTime);
      
      const healthData = {
        status: 'healthy',
        timestamp: new Date().toISOString(),
        responseTime: responseTime,
        database: {
          version: versionResult.rows[0].version.split(' ')[0] + ' ' + versionResult.rows[0].version.split(' ')[1],
          name: dbStatsResult.rows[0].database_name,
          user: dbStatsResult.rows[0].user_name,
          tableCount: parseInt(dbStatsResult.rows[0].table_count),
          serverTime: versionResult.rows[0].current_time
        },
        connectionPool: poolStats,
        metrics: this.healthMetrics
      };

      console.log('🎉 Database health check passed');
      console.log(`📊 Response time: ${responseTime}ms`);
      console.log(`📊 Success rate: ${this.healthMetrics.successRate.toFixed(2)}%`);
      
      return healthData;

    } catch (error) {
      const responseTime = Date.now() - startTime;
      this.updateFailureMetrics(error, responseTime);
      
      console.error(`❌ Database health check failed (${responseTime}ms):`, error.message);
      
      const healthData = {
        status: 'unhealthy',
        timestamp: new Date().toISOString(),
        responseTime: responseTime,
        error: {
          message: error.message,
          code: error.code,
          detail: error.detail
        },
        connectionPool: {
          totalConnections: this.pool.totalCount,
          idleConnections: this.pool.idleCount,
          waitingClients: this.pool.waitingCount
        },
        metrics: this.healthMetrics
      };

      // Check if we need to trigger alerts
      if (this.healthMetrics.consecutiveFailures >= this.maxConsecutiveFailures) {
        console.error(`🚨 CRITICAL ALERT: ${this.maxConsecutiveFailures} consecutive database failures detected!`);
        // In production, this would trigger alerting systems
      }

      return healthData;
      
    } finally {
      if (client) {
        client.release();
      }
    }
  }

  /**
   * Update metrics for successful checks
   */
  updateSuccessMetrics(responseTime) {
    this.healthMetrics.lastCheck = new Date().toISOString();
    this.healthMetrics.consecutiveFailures = 0;
    this.healthMetrics.totalChecks++;
    
    // Update average response time
    if (this.healthMetrics.avgResponseTime === 0) {
      this.healthMetrics.avgResponseTime = responseTime;
    } else {
      this.healthMetrics.avgResponseTime = (this.healthMetrics.avgResponseTime + responseTime) / 2;
    }
    
    // Recalculate success rate
    const successfulChecks = this.healthMetrics.totalChecks - this.healthMetrics.errors.length;
    this.healthMetrics.successRate = (successfulChecks / this.healthMetrics.totalChecks) * 100;
  }

  /**
   * Update metrics for failed checks
   */
  updateFailureMetrics(error, responseTime) {
    this.healthMetrics.lastCheck = new Date().toISOString();
    this.healthMetrics.consecutiveFailures++;
    this.healthMetrics.totalChecks++;
    
    // Store error details
    const errorRecord = {
      timestamp: new Date().toISOString(),
      message: error.message,
      code: error.code,
      responseTime: responseTime
    };
    
    this.healthMetrics.errors.push(errorRecord);
    
    // Keep only last 10 errors
    if (this.healthMetrics.errors.length > 10) {
      this.healthMetrics.errors = this.healthMetrics.errors.slice(-10);
    }
    
    // Recalculate success rate
    const successfulChecks = this.healthMetrics.totalChecks - this.healthMetrics.errors.length;
    this.healthMetrics.successRate = (successfulChecks / this.healthMetrics.totalChecks) * 100;
  }

  /**
   * Start continuous monitoring
   */
  startContinuousMonitoring() {
    console.log(`🎯 Starting continuous database health monitoring (every ${this.checkInterval/1000}s)`);
    
    // Initial check
    this.performHealthCheck();
    
    // Set up recurring checks
    const intervalId = setInterval(async () => {
      await this.performHealthCheck();
    }, this.checkInterval);

    // Graceful shutdown handlers
    process.on('SIGINT', () => {
      console.log('\n🔄 Shutting down health monitor...');
      clearInterval(intervalId);
      this.pool.end();
      process.exit(0);
    });

    process.on('SIGTERM', () => {
      console.log('\n🔄 Shutting down health monitor...');
      clearInterval(intervalId);
      this.pool.end();
      process.exit(0);
    });
  }

  /**
   * Single health check for integration with other systems
   */
  async singleCheck() {
    const result = await this.performHealthCheck();
    await this.pool.end();
    return result;
  }
}

// Command line usage
if (require.main === module) {
  const monitor = new DatabaseHealthMonitor();
  
  const command = process.argv[2];
  
  if (command === 'continuous') {
    monitor.startContinuousMonitoring();
  } else {
    // Single check mode (default)
    monitor.singleCheck()
      .then(result => {
        console.log('\n📋 Health Check Summary:');
        console.log(JSON.stringify(result, null, 2));
        process.exit(result.status === 'healthy' ? 0 : 1);
      })
      .catch(error => {
        console.error('Health check failed:', error);
        process.exit(1);
      });
  }
}

module.exports = DatabaseHealthMonitor;