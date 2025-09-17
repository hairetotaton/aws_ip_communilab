import { defineConfig } from '@playwright/test';

export default defineConfig({
  use: {
    baseURL: 'http://localhost:8080',
    launchOptions: {
      logger: {
        isEnabled: (name, severity) => true,
        log: (name, severity, message, args) => {
          console.log(`${name} ${message}`);
        }
      }
    }
  },
});
