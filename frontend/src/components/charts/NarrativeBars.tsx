"use client";

import type { V3Narrativa } from "@/lib/api";

type NarrativeBarsProps = {
  items: V3Narrativa[];
};

const POL_COLORS: Record<string, string> = {
  positivo: "#34d399",
  negativo: "#f87171",
  neutro: "#64748b",
  misto: "#818cf8",
};

export function NarrativeBars({ items }: NarrativeBarsProps) {
  if (items.length === 0) {
    return <div className="chartEmpty">Sem narrativas mapeadas</div>;
  }

  return (
    <div className="narrativeBars">
      {items.map((item) => {
        const total = Object.values(item.polaridade).reduce((a, b) => a + b, 0) || 1;
        return (
          <div key={item.tema} className="narrativeRow">
            <div className="narrativeRowHeader">
              <strong>{item.tema}</strong>
              <span>{item.total_mencoes} menções</span>
            </div>
            <div className="narrativeStack">
              {Object.entries(item.polaridade).map(([key, val]) =>
                val > 0 ? (
                  <div
                    key={key}
                    className="narrativeSegment"
                    style={{
                      width: `${(val / total) * 100}%`,
                      background: POL_COLORS[key] ?? "#6366f1",
                    }}
                    title={`${key}: ${val}`}
                  />
                ) : null,
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
