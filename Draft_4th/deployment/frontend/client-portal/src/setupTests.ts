import '@testing-library/jest-dom/vitest';
import { vi } from 'vitest';

// 기본 Amplify 설정 모킹 - 테스트 중 외부 네트워크 호출을 방지
vi.mock('aws-amplify', () => {
  return {
    Auth: {
      signIn: vi.fn(),
      signOut: vi.fn(),
      currentAuthenticatedUser: vi.fn(),
      currentSession: vi.fn()
    },
    configure: vi.fn()
  };
});

// Window.matchMedia 모킹 (Radix UI 등에서 필요)
if (!window.matchMedia) {
  Object.defineProperty(window, 'matchMedia', {
    writable: true,
    value: vi.fn().mockImplementation((query: string) => ({
      matches: false,
      media: query,
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn()
    }))
  });
}
