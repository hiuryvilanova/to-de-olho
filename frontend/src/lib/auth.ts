const USER_KEY = "to_de_olho_user";
export const AUTH_COOKIE = "tdo_authenticated";

export type AuthUser = {
  id: number;
  nome: string;
  email: string;
  papel: string;
  organizacao_id?: number | null;
};

/** @deprecated Token lives in httpOnly cookie; use cookie auth via apiFetch */
export function getToken(): string | null {
  return null;
}

export function setAuth(_token: string | null, user: AuthUser): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(USER_KEY, JSON.stringify(user));
  document.cookie = `${AUTH_COOKIE}=1; path=/; max-age=${60 * 60 * 24 * 7}; SameSite=Lax`;
}

export function getAuthUser(): AuthUser | null {
  if (typeof window === "undefined") return null;
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AuthUser;
  } catch {
    return null;
  }
}

export function isAuthenticated(): boolean {
  return getAuthUser() !== null;
}

export function clearAuth(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem(USER_KEY);
  document.cookie = `${AUTH_COOKIE}=; path=/; max-age=0`;
}

export function canWrite(user: AuthUser | null): boolean {
  return user?.papel === "admin" || user?.papel === "analista";
}
