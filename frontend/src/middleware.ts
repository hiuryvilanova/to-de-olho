import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

const PROTECTED = [
  "/dashboard",
  "/pessoas",
  "/alertas",
  "/noticias",
  "/v3",
  "/fontes",
  "/configuracoes",
  "/regras-alerta",
  "/curadoria",
  "/geo",
  "/comparativo",
];

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const isProtected = PROTECTED.some((p) => pathname === p || pathname.startsWith(`${p}/`));
  if (!isProtected) return NextResponse.next();

  const hasSession = Boolean(request.cookies.get("tdo_token")?.value);
  if (!hasSession) {
    const login = new URL("/login", request.url);
    login.searchParams.set("next", pathname);
    return NextResponse.redirect(login);
  }
  return NextResponse.next();
}

export const config = {
  matcher: [
    "/dashboard/:path*",
    "/pessoas/:path*",
    "/alertas/:path*",
    "/noticias/:path*",
    "/v3/:path*",
    "/fontes/:path*",
    "/configuracoes/:path*",
    "/regras-alerta/:path*",
    "/curadoria/:path*",
    "/geo/:path*",
    "/comparativo/:path*",
  ],
};
