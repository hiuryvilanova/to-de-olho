"use client";

import { useMemo } from "react";

import type { V3GrafoEdge, V3GrafoNode } from "@/lib/api";
import { traduzirGrafoTipo } from "@/lib/labels";

type NetworkGraphProps = {
  nodes: V3GrafoNode[];
  edges: V3GrafoEdge[];
};

const NODE_COLORS: Record<string, string> = {
  pessoa: "#6366f1",
  noticia: "#22d3ee",
  fonte: "#34d399",
  tema: "#fbbf24",
};

type PositionedNode = V3GrafoNode & { x: number; y: number; r: number };

function layoutNodes(nodes: V3GrafoNode[], width: number, height: number): PositionedNode[] {
  const groups: Record<string, V3GrafoNode[]> = {
    pessoa: [],
    noticia: [],
    fonte: [],
    tema: [],
  };
  for (const n of nodes) {
    (groups[n.tipo] ?? groups.tema).push(n);
  }

  const cx = width / 2;
  const cy = height / 2;
  const result: PositionedNode[] = [];

  groups.pessoa.forEach((n, i) => {
    const angle = (i / Math.max(groups.pessoa.length, 1)) * Math.PI * 2;
    result.push({
      ...n,
      x: cx + Math.cos(angle) * 40,
      y: cy + Math.sin(angle) * 40,
      r: 14,
    });
  });

  const rings: Array<[V3GrafoNode[], number, number]> = [
    [groups.noticia, 90, 6],
    [groups.fonte, 130, 5],
    [groups.tema, 170, 5],
  ];

  for (const [group, radius, nodeR] of rings) {
    group.slice(0, 24).forEach((n, i) => {
      const angle = (i / Math.max(group.length, 1)) * Math.PI * 2 - Math.PI / 2;
      result.push({
        ...n,
        x: cx + Math.cos(angle) * radius,
        y: cy + Math.sin(angle) * radius,
        r: nodeR,
      });
    });
  }

  return result;
}

export function NetworkGraph({ nodes, edges }: NetworkGraphProps) {
  const width = 520;
  const height = 400;

  const positioned = useMemo(() => layoutNodes(nodes, width, height), [nodes]);
  const posMap = useMemo(
    () => Object.fromEntries(positioned.map((n) => [n.id, n])),
    [positioned],
  );

  if (nodes.length === 0) {
    return <div className="chartEmpty">Grafo vazio — execute uma análise</div>;
  }

  return (
    <div className="networkGraphWrap">
      <svg viewBox={`0 0 ${width} ${height}`} className="networkGraph">
        {edges.slice(0, 80).map((edge, i) => {
          const s = posMap[edge.source];
          const t = posMap[edge.target];
          if (!s || !t) return null;
          return (
            <line
              key={`${edge.source}-${edge.target}-${i}`}
              x1={s.x}
              y1={s.y}
              x2={t.x}
              y2={t.y}
              stroke="rgba(148,163,184,0.15)"
              strokeWidth={Math.min(edge.weight, 3)}
            />
          );
        })}
        {positioned.map((node) => (
          <g key={node.id}>
            <circle
              cx={node.x}
              cy={node.y}
              r={node.r}
              fill={NODE_COLORS[node.tipo] ?? "#6366f1"}
              opacity={0.85}
            />
            {node.tipo === "pessoa" ? (
              <text
                x={node.x}
                y={node.y + node.r + 14}
                textAnchor="middle"
                fill="#94a3b8"
                fontSize="10"
              >
                {node.label.length > 16 ? node.label.slice(0, 16) + "…" : node.label}
              </text>
            ) : null}
          </g>
        ))}
      </svg>
      <div className="networkLegend">
        {Object.entries(NODE_COLORS).map(([tipo, cor]) => (
          <span key={tipo}>
            <i style={{ background: cor }} />
            {traduzirGrafoTipo(tipo)}
          </span>
        ))}
      </div>
    </div>
  );
}
