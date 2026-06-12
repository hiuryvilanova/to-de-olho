const CSRF_COOKIE = "tdo_csrf";

export function getCsrfToken(): string | null {
  if (typeof document === "undefined") return null;
  const parts = document.cookie.split(";").map((c) => c.trim());
  for (const part of parts) {
    if (part.startsWith(`${CSRF_COOKIE}=`)) {
      return decodeURIComponent(part.slice(CSRF_COOKIE.length + 1));
    }
  }
  return null;
}

export async function fetchCsrf(apiUrl: string): Promise<void> {
  await fetch(`${apiUrl}/api/auth/csrf`, { credentials: "include" });
}
