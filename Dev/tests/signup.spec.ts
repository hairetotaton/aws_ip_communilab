import { test, expect } from '@playwright/test';

test('fill and submit form', async ({ page }) => {
  await page.goto('/');

  await page.getByPlaceholder('Name').fill('Test User');
  await page.getByPlaceholder('회사명').fill('Test Company');
  await page.getByPlaceholder('직함').fill('Tester');
  const uniqueEmail = `test-${Date.now()}@example.com`;
  await page.getByPlaceholder('Email address').fill(uniqueEmail);
  await page.getByPlaceholder('휴대폰 번호 숫자만 입력').fill('01012345678');

  await page.getByRole('button', { name: '계속' }).click();

  await expect(page.getByRole('heading', { name: '프로젝트 정보 입력' })).toBeVisible();

  await page.screenshot({ path: 'project-info-form.png' });
});
