# mcp-playwright를 활용한 Playwright 테스트 자동화 방안

## 1. 개요

`mcp-playwright`는 Playwright 테스트 프레임워크를 위한 Manager Control Plane으로, 테스트 설정 및 실행을 중앙에서 관리하고 간소화하는 데 목적이 있습니다. `executeautomation`에서 개발한 이 라이브러리는 Playwright의 기본 기능을 확장하여, 보다 유연하고 효율적인 테스트 자동화 환경을 구축할 수 있도록 돕습니다.

## 2. 주요 기능

*   **중앙 집중식 설정 관리**: `mcp-playwright.json` 파일을 통해 재시도 횟수, 타임아웃, 리포터, 워커 수 등 Playwright 테스트의 다양한 설정을 한 곳에서 관리할 수 있습니다.
*   **Playwright 기본 객체 오버라이드**: `mcp-playwright`에서 제공하는 `test` 및 `expect` 객체를 사용하여, 기존 Playwright 테스트 코드를 최소한의 변경으로 `mcp-playwright`의 관리하에 둘 수 있습니다.
*   **간소화된 테스트 실행**: 복잡한 명령줄 인자 없이 설정 파일만으로 테스트 실행 환경을 제어할 수 있습니다.

## 3. 설치 방법

`mcp-playwright`를 사용하기 전에 Playwright가 프로젝트에 설치되어 있어야 합니다.

1.  **Playwright 설치 (아직 설치되지 않았다면):**
    ```bash
    npm init playwright@latest
    ```

2.  **`@mcp-playwright/core` 설치:**
    ```bash
    npm install @mcp-playwright/core --save-dev
    ```

## 4. 설정 (Configuration)

프로젝트의 루트 디렉토리에 `mcp-playwright.json` 파일을 생성하여 테스트 설정을 정의합니다.

**`mcp-playwright.json` 예시:**

```json
{
  "retries": 2,
  "timeout": 60000,
  "reporter": "list",
  "workers": 4,
  "use": {
    "baseURL": "http://localhost:3000"
  }
}
```
*   `retries`: 테스트 실패 시 재시도 횟수.
*   `timeout`: 각 테스트의 최대 실행 시간 (밀리초).
*   `reporter`: 테스트 결과 보고 방식 (예: "list", "html", "json").
*   `workers`: 병렬로 실행될 워커(worker) 수.
*   `use`: Playwright 설정 파일의 `use` 옵션과 동일하게 `baseURL` 등을 정의할 수 있습니다.

## 5. 사용법 (Usage)

기존 Playwright 테스트 파일에서 `test` 및 `expect` 객체를 `@playwright/test` 대신 `@mcp-playwright/core`에서 임포트하도록 변경합니다.

**기존 Playwright 테스트 파일 (예시):**

```typescript
// my-test.spec.ts
import { test, expect } from '@playwright/test';

test('기본 페이지 타이틀 확인', async ({ page }) => {
  await page.goto('https://playwright.dev/');
  await expect(page).toHaveTitle(/Playwright/);
});
```

**`mcp-playwright` 적용 후:**

```typescript
// my-test.spec.ts
import { test, expect } from '@mcp-playwright/core'; // 변경된 부분

test('기본 페이지 타이틀 확인', async ({ page }) => {
  await page.goto('https://playwright.dev/');
  await expect(page).toHaveTitle(/Playwright/);
});
```

## 6. 테스트 실행

`mcp-playwright`를 적용한 후에도 테스트 실행 명령어는 Playwright의 표준 명령어를 사용합니다. `mcp-playwright` 라이브러리가 실행 시점에 `mcp-playwright.json` 파일의 설정을 자동으로 로드하여 적용합니다.

```bash
npx playwright test
```

## 7. 결론

`mcp-playwright`는 Playwright 테스트 스위트의 설정을 중앙 집중화하고 관리하는 데 매우 유용한 도구입니다. 특히 대규모 프로젝트나 여러 환경에서 동일한 테스트를 다른 설정으로 실행해야 할 때, 설정 파일 하나로 모든 것을 제어할 수 있어 테스트 관리의 복잡성을 크게 줄일 수 있습니다. 이를 통해 테스트 코드 자체는 비즈니스 로직에 집중하고, 실행 환경 관련 설정은 `mcp-playwright.json`을 통해 분리하여 관리 효율성을 높일 수 있습니다.