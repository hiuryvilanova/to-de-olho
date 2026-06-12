import { traduzirValor } from "@/lib/labels";

type StatusBadgeProps = {
  value: string;
  tone?: "neutral" | "success" | "warning" | "danger" | "info";
};

function resolveTone(value: string): StatusBadgeProps["tone"] {
  const normalized = value.toLowerCase();
  if (
    normalized.includes("conclu") ||
    normalized.includes("lido") ||
    normalized.includes("ok") ||
    normalized.includes("positiv")
  ) {
    return "success";
  }
  if (
    normalized.includes("falh") ||
    normalized.includes("erro") ||
    normalized.includes("crit") ||
    normalized.includes("negativ")
  ) {
    return "danger";
  }
  if (
    normalized.includes("execut") ||
    normalized.includes("pend") ||
    normalized.includes("enfileir") ||
    normalized.includes("novo")
  ) {
    return "warning";
  }
  if (normalized.includes("parado") || normalized.includes("medio")) {
    return "neutral";
  }
  return "info";
}

export function StatusBadge({ value, tone }: StatusBadgeProps) {
  const resolved = tone ?? resolveTone(value);
  const label = traduzirValor(value);
  return <span className={`statusBadge statusBadge--${resolved}`}>{label}</span>;
}
