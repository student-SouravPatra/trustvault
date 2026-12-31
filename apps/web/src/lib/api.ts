export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("tv_access_token");
}

export function saveSession(accessToken: string, refreshToken: string, user: Record<string, unknown>) {
  if (typeof window === "undefined") return;
  localStorage.setItem("tv_access_token", accessToken);
  localStorage.setItem("tv_refresh_token", refreshToken);
  localStorage.setItem("tv_user", JSON.stringify(user));
}

export function clearSession() {
  if (typeof window === "undefined") return;
  localStorage.removeItem("tv_access_token");
  localStorage.removeItem("tv_refresh_token");
  localStorage.removeItem("tv_user");
}

export function getCachedUser(): Record<string, unknown> | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem("tv_user");
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export async function apiFetch<T = unknown>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getAccessToken();
  const headers = new Headers(options.headers || {});
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const resp = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });
  if (!resp.ok) {
    let msg = `Request failed (${resp.status})`;
    try {
      const err = await resp.json();
      msg = err.detail || err.error?.message || msg;
    } catch {
      // ignore json parse error
    }
    throw new Error(msg);
  }
  return resp.json() as Promise<T>;
}
