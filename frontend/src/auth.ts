import type { AuthSession } from './types';

const STORAGE_KEY = 'aoneng-charging-auth-v1';

export const DEFAULT_SESSION: AuthSession = {
  user: {
    id: 1,
    username: 'aoneng',
    email: 'aoneng@example.com',
    displayName: '奥能车主',
  },
};

export function readSession(): AuthSession | null {
  try {
    const value = window.localStorage.getItem(STORAGE_KEY);
    return value ? (JSON.parse(value) as AuthSession) : null;
  } catch {
    window.localStorage.removeItem(STORAGE_KEY);
    return null;
  }
}

export function saveSession(session: AuthSession): void {
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
}

export function clearSession(): void {
  window.localStorage.removeItem(STORAGE_KEY);
}
