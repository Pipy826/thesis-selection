type JsonBody = Record<string, unknown> | unknown[];

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

function getToken() {
  return window.localStorage.getItem('auth_token') || '';
}

function normalizeDetail(detail: unknown) {
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => (typeof item === 'object' && item && 'msg' in item ? String(item.msg) : String(item))).join('；');
  }
  return '请求失败，请稍后重试';
}

export async function request<T>(path: string, options: RequestInit & { json?: JsonBody } = {}): Promise<T> {
  const headers = new Headers(options.headers);
  const token = getToken();
  let body = options.body;

  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  if (options.json !== undefined) {
    headers.set('Content-Type', 'application/json');
    body = JSON.stringify(options.json);
  }

  const response = await fetch(`/api${path}`, {
    ...options,
    headers,
    body
  });

  if (!response.ok) {
    let message = response.statusText || '请求失败';
    try {
      const data = await response.json();
      message = normalizeDetail(data.detail);
    } catch {
      // 保留 HTTP 状态文本
    }
    if (response.status === 401) {
      window.localStorage.removeItem('auth_token');
      window.localStorage.removeItem('auth_user');
    }
    throw new ApiError(message, response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}
