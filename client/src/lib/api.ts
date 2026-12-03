export const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"
).replace(/\/+$/, "");

export type AuthUser = {
  id: number;
  email: string;
  created_at: string;
};

export type AuthSession = {
  access_token: string;
  token_type: "bearer";
  user: AuthUser;
};

let accessToken: string | null = null;
let refreshRequest: Promise<AuthSession | null> | null = null;

function isAuthSession(value: unknown): value is AuthSession {
  if (typeof value !== "object" || value === null || !("user" in value)) {
    return false;
  }

  const user = value.user;
  return (
    "access_token" in value &&
    typeof value.access_token === "string" &&
    "token_type" in value &&
    value.token_type === "bearer" &&
    typeof user === "object" &&
    user !== null &&
    "id" in user &&
    typeof user.id === "number" &&
    "email" in user &&
    typeof user.email === "string" &&
    "created_at" in user &&
    typeof user.created_at === "string"
  );
}

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

export async function refreshSession(): Promise<AuthSession | null> {
  if (!refreshRequest) {
    refreshRequest = (async () => {
      const response = await fetch(`${API_BASE_URL}/api/v1/auth/refresh`, {
        method: "POST",
        credentials: "include",
      });

      if (response.status === 401) {
        return null;
      }
      if (!response.ok) {
        throw new Error(`Session refresh failed (${response.status}).`);
      }

      const result: unknown = await response.json();
      if (!isAuthSession(result)) {
        throw new Error("The API returned an invalid session.");
      }
      return result;
    })().finally(() => {
      refreshRequest = null;
    });
  }

  return refreshRequest;
}

export async function authenticatedFetch(
  path: string,
  options: RequestInit = {},
  onUnauthorized?: () => void,
): Promise<Response> {
  const send = (token: string) => {
    const headers = new Headers(options.headers);
    headers.set("Authorization", `Bearer ${token}`);

    return fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers,
      credentials: "include",
    });
  };

  if (!accessToken) {
    throw new Error("Please sign in to continue.");
  }

  let response = await send(accessToken);
  if (response.status !== 401) {
    return response;
  }

  const session = await refreshSession();
  if (!session) {
    accessToken = null;
    onUnauthorized?.();
    return response;
  }

  accessToken = session.access_token;
  response = await send(accessToken);
  if (response.status === 401) {
    accessToken = null;
    onUnauthorized?.();
  }
  return response;
}
