"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import {
  IconBell,
  IconBrain,
  IconDashboard,
  IconEye,
  IconNews,
  IconUsers,
} from "@/components/Icons";
import { logoutApi } from "@/lib/api";
import { clearAuth, canWrite } from "@/lib/auth";
import { useAuth } from "@/components/AuthProvider";
import { traduzirPapel } from "@/lib/labels";

type AppShellProps = {
  children: ReactNode;
  title: string;
  subtitle?: string;
  badge?: string;
  alertCount?: number;
  headerActions?: ReactNode;
  onLogout?: () => void;
};

const navItems = [
  { href: "/dashboard", label: "Painel", Icon: IconDashboard },
  { href: "/pessoas", label: "Pessoas", Icon: IconUsers },
  { href: "/alertas", label: "Alertas", Icon: IconBell, showBadge: true },
  { href: "/noticias", label: "Notícias", Icon: IconNews },
  { href: "/fontes", label: "Fontes", Icon: IconNews },
  { href: "/curadoria", label: "Curadoria", Icon: IconBell, writeOnly: true },
  { href: "/geo", label: "Geográfico", Icon: IconDashboard },
  { href: "/comparativo", label: "Comparativo", Icon: IconBrain },
  { href: "/v3", label: "Inteligência V3", Icon: IconBrain },
  { href: "/regras-alerta", label: "Regras", Icon: IconBell, writeOnly: true },
  { href: "/configuracoes", label: "Conta", Icon: IconUsers },
];

export function AppShell({
  children,
  title,
  subtitle,
  badge,
  alertCount = 0,
  headerActions,
  onLogout,
}: AppShellProps) {
  const pathname = usePathname();
  const { user } = useAuth();
  const showWriteNav = canWrite(user);

  async function handleLogout() {
    try {
      await logoutApi();
    } catch {
      // ignore network errors on logout
    }
    clearAuth();
    onLogout?.();
  }

  function isActive(href: string) {
    if (href === "/dashboard") return pathname === href;
    return pathname.startsWith(href);
  }

  return (
    <div className="appShell">
      <aside className="sidebar">
        <Link href="/dashboard" className="sidebarBrand">
          <span className="brandMark">
            <IconEye />
          </span>
          <div>
            <strong>Tô de Olho</strong>
            <span>Reputação pública</span>
          </div>
        </Link>

        <nav className="sidebarNav">
          {navItems.map(({ href, label, Icon, showBadge, writeOnly }) => {
            if (writeOnly && !showWriteNav) return null;
            const active = isActive(href);
            return (
              <Link
                key={href}
                href={href}
                className={`sidebarLink${active ? " active" : ""}`}
              >
                <span className="sidebarLinkIcon">
                  <Icon />
                </span>
                {label}
                {showBadge && alertCount > 0 ? (
                  <span className="navBadge">{alertCount > 99 ? "99+" : alertCount}</span>
                ) : null}
              </Link>
            );
          })}
        </nav>

        {user ? (
          <div className="sidebarUser">
            <div className="avatar">{user.nome.charAt(0).toUpperCase()}</div>
            <div className="sidebarUserInfo">
              <strong>{user.nome}</strong>
              <span>{traduzirPapel(user.papel)}</span>
            </div>
          </div>
        ) : null}
      </aside>

      <div className="appMain">
        <header className="pageHeader">
          <div>
            {badge ? <p className="badge">{badge}</p> : null}
            <h1>{title}</h1>
            {subtitle ? <p className="mutedText">{subtitle}</p> : null}
          </div>
          <div className="actionsInline">
            {headerActions}
            <button className="btnGhost" type="button" onClick={handleLogout}>
              Sair
            </button>
          </div>
        </header>

        <div className="pageContent">{children}</div>
      </div>
    </div>
  );
}
