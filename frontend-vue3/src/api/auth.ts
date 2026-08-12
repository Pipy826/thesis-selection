import { request } from './http';

export interface AuthUserDto {
  id: number;
  username: string;
  role: string;
  display_name: string;
  student_id: number | null;
}

export interface LoginResultDto {
  access_token: string;
  token_type: string;
  user: AuthUserDto;
}

export function login(payload: { username: string; password: string }) {
  return request<LoginResultDto>('/auth/login', {
    method: 'POST',
    json: payload
  });
}

export function getStoredToken() {
  return window.localStorage.getItem('auth_token') || '';
}

export function getStoredUser() {
  const value = window.localStorage.getItem('auth_user');
  if (!value) return null;
  try {
    return JSON.parse(value) as AuthUserDto;
  } catch {
    return null;
  }
}

export function saveAuth(result: LoginResultDto) {
  window.localStorage.setItem('auth_token', result.access_token);
  window.localStorage.setItem('auth_user', JSON.stringify(result.user));
}

export function clearAuth() {
  window.localStorage.removeItem('auth_token');
  window.localStorage.removeItem('auth_user');
}
