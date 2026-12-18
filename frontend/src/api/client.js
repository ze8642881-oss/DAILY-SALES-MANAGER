const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '');

export class ApiClientError extends Error {
  constructor(message, code = 'UNKNOWN_ERROR', status = 0) {
    super(message);
    this.name = 'ApiClientError';
    this.code = code;
    this.status = status;
  }
}

let unauthorizedHandler = null;
let slowStateHandler = null;
let activeRequests = 0;

export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
}

export function setSlowStateHandler(handler) {
  slowStateHandler = handler;
}

async function performFetch(path, options = {}) {
  const {
    method = 'GET',
    body,
    skipUnauthorizedHandler = false,
  } = options;

  const headers = new Headers(options.headers || {});
  const isMutation = ['POST', 'PUT', 'PATCH', 'DELETE'].includes(method.toUpperCase());

  if (isMutation && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  let payload = body;
  if (isMutation && payload === undefined) {
    payload = JSON.stringify({});
  } else if (payload !== undefined && typeof payload !== 'string') {
    payload = JSON.stringify(payload);
  }

  activeRequests += 1;
  const slowTimer = setTimeout(() => {
    if (slowStateHandler && activeRequests > 0) {
      slowStateHandler(true);
    }
  }, 2500);

  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: isMutation ? payload : undefined,
      credentials: 'include',
    });
  } catch {
    throw new ApiClientError(
      'Could not connect to the server. Please check your internet and try again.',
      'NETWORK_ERROR',
      0
    );
  } finally {
    clearTimeout(slowTimer);
    activeRequests = Math.max(0, activeRequests - 1);
    if (activeRequests === 0 && slowStateHandler) {
      slowStateHandler(false);
    }
  }

  if (!response.ok) {
    let data = null;
    const contentType = response.headers.get('content-type') || '';
    if (contentType.includes('application/json')) {
      try {
        data = await response.json();
      } catch {
        data = null;
      }
    }

    const code = data?.error?.code || 'REQUEST_FAILED';
    const message =
      data?.error?.message ||
      (response.status === 401
        ? 'Your session has expired. Please log in again.'
        : 'Something went wrong. Please try again.');

    if (response.status === 401 && !skipUnauthorizedHandler && unauthorizedHandler) {
      unauthorizedHandler(message);
    }

    throw new ApiClientError(message, code, response.status);
  }

  return response;
}

export async function apiRequest(path, options = {}) {
  const response = await performFetch(path, options);
  const contentType = response.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    return response.json();
  }
  return null;
}

export async function apiRequestBlob(path, options = {}) {
  const response = await performFetch(path, options);
  const blob = await response.blob();
  const disposition = response.headers.get('content-disposition') || '';
  const match = disposition.match(/filename="?([^"]+)"?/i);
  const filename = match?.[1] || 'daily-sales-report.pdf';
  return { blob, filename };
}
