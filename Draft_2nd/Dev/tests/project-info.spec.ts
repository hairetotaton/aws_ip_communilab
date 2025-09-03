import { test, expect } from '@playwright/test';

test('fill and submit project info form', async ({ page }) => {
  page.on('console', msg => console.log(msg.text()));
  page.on('dialog', dialog => dialog.accept());
  await page.goto('/');

  // Sign up first
  await page.getByPlaceholder('Name').fill('Test User');
  await page.getByPlaceholder('회사명').fill('Test Company');
  await page.getByPlaceholder('직함').fill('Tester');
  const uniqueEmail = `test-${Date.now()}@example.com`;
  await page.getByPlaceholder('Email address').fill(uniqueEmail);
  await page.getByPlaceholder('휴대폰 번호 숫자만 입력').fill('01012345678');
  await page.getByRole('button', { name: '계속' }).click();

  // Wait for the project info form to be visible
  await expect(page.getByRole('heading', { name: '프로젝트 정보 입력' })).toBeVisible();

  // Fill the project info form
  await page.getByRole('button', { name: '(선택)' }).first().click();
  await page.getByRole('button', { name: '국제회의' }).click();
  await page.locator('input[type="date"]').fill('2025-12-31');
  await page.getByPlaceholder(' (숫자만 입력)').fill('2');
  await page.getByText('순차통역').click();
  await page.getByText('영어').click();
  await page.locator('label:has-text("업계분야") + div > button').click();
  await page.getByRole('button', { name: '법률/규제/행정' }).click();
  await page.locator('body').click(); // Close the dropdown

  await page.getByText('3~5년').click();
  await page.getByText('4시간(반나절)').click();

  await page.locator('label:has-text("대기시간") + div button').click();
  await page.getByRole('button', { name: '1시간 전' }).click();

  await page.locator('label:has-text("우선순위") + div button').click();
  await page.getByText('전문성(Expertise) : 주제 지식 및 전문 용어 이해도').click();
  await page.locator('body').click(); // Close the dropdown
  await page.getByPlaceholder('추가 요청사항을 입력해주세요...').fill('Test additional requests');

  await page.getByRole('button', { name: '제출하기' }).click();

  // Check for success message
  await page.waitForSelector('button:has-text("계속")');
  await expect(page.getByRole('button', { name: '계속' })).toBeVisible();
});
