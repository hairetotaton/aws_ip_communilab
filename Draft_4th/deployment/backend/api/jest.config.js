const path = require('path');

module.exports = {
  testEnvironment: 'node',
  collectCoverageFrom: [
    'src/**/*.js',
    '!src/server.js',
    '!src/config/**',
    '!src/scripts/**'
  ],
  coverageDirectory: path.join(__dirname, 'coverage'),
  setupFilesAfterEnv: [
    '<rootDir>/test/setup-env.js'
  ],
  modulePathIgnorePatterns: [
    '<rootDir>/dist'
  ]
};
