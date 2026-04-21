import { useMemo } from "react";
import type { AgentTurn, SynergyScore } from "../lib/types";

interface Props {
  turns: AgentTurn[];
  synergy: SynergyScore | null;
}

// Triangle vertices: Health (top), Taste (bottom-right), Ease (bottom-left).
// Mood is rendered as a ring around the triangle's centroid.
const SIZE = 240;
const CX = SIZE / 2;
const CY = SIZE / 2 + 10;
const R = 82;
const V_HEALTH: [number, number] = [CX, CY - R];
const V_TASTE: [number, number] = [CX + R * Math.cos(Math.PI / 6), CY + R * Math.sin(Math.PI / 6)];
const V_EASE: [number, number] = [CX - R * Math.cos(Math.PI / 6), CY + R * Math.sin(Math.PI / 6)];

export function SynergyGauge({ turns, synergy }: Props) {
  const trail = useMemo(() => {
    // A 'point' per Proposal/Synthesis/Concession turn, so the user sees
    // the debate drift on each axis.
    return turns
      .filter((t) => t.kind !== "opening")
      .map((t) => triPoint(t.priority_scores.health, t.priority_scores.taste, t.priority_scores.ease));
  }, [turns]);

  const final = synergy
    ? triPoint(synergy.health / 100, synergy.taste / 100, synergy.ease / 100)
    : null;

  return (
    <section
      className="glass rounded-2xl p-5"
      aria-labelledby="synergy-heading"
    >
      <header className="mb-3 flex items-center justify-between">
        <h2 id="synergy-heading" className="font-display text-lg font-semibold">
          Synergy Gauge
        </h2>
        <span className="text-[10px] uppercase tracking-wider text-slate-500">
          Health · Taste · Ease · Mood
        </span>
      </header>

      <svg
        viewBox={`0 0 ${SIZE} ${SIZE + 30}`}
        className="w-full max-w-[280px] mx-auto"
        role="img"
        aria-label={
          synergy
            ? `Synergy scores: health ${synergy.health}, taste ${synergy.taste}, ease ${synergy.ease}, mood ${synergy.mood}`
            : "Synergy gauge awaiting negotiation"
        }
      >
        {/* Mood ring (around centroid) */}
        <circle
          cx={CX}
          cy={CY + 10}
          r={R - 6}
          fill="none"
          stroke="rgba(167,139,250,0.25)"
          strokeWidth={1}
          strokeDasharray="3 4"
        />
        {synergy && (
          <circle
            cx={CX}
            cy={CY + 10}
            r={((R - 6) * synergy.mood) / 100}
            fill="rgba(167,139,250,0.15)"
            stroke="rgba(167,139,250,0.6)"
            strokeWidth={1.5}
          />
        )}

        {/* Triangle */}
        <polygon
          points={`${V_HEALTH.join(",")} ${V_TASTE.join(",")} ${V_EASE.join(",")}`}
          fill="rgba(34,211,238,0.04)"
          stroke="rgba(34,211,238,0.35)"
          strokeWidth={1.2}
        />

        {/* Axis labels */}
        <AxisLabel xy={[CX, CY - R - 12]} text="Health" value={synergy?.health} color="#60a5fa" />
        <AxisLabel xy={[V_TASTE[0] + 10, V_TASTE[1] + 14]} text="Taste" value={synergy?.taste} color="#f97316" anchor="start" />
        <AxisLabel xy={[V_EASE[0] - 10, V_EASE[1] + 14]} text="Ease" value={synergy?.ease} color="#a78bfa" anchor="end" />

        {/* Debate trail */}
        {trail.map((p, i) => (
          <circle
            key={i}
            cx={p[0]}
            cy={p[1]}
            r={3}
            fill="rgba(34,211,238,0.25)"
            stroke="rgba(34,211,238,0.5)"
          />
        ))}

        {/* Final centroid point */}
        {final && (
          <g>
            <circle cx={final[0]} cy={final[1]} r={10} fill="rgba(34,211,238,0.15)" />
            <circle cx={final[0]} cy={final[1]} r={5} fill="#22d3ee" />
          </g>
        )}
      </svg>

      {synergy && (
        <dl className="mt-3 grid grid-cols-4 gap-2 text-center text-[11px] text-slate-300">
          {(["health", "taste", "ease", "mood"] as const).map((k) => (
            <div
              key={k}
              className="rounded-lg border border-white/10 bg-slate-900/50 px-2 py-2"
            >
              <dt className="uppercase tracking-wider text-[9px] text-slate-500">{k}</dt>
              <dd className="mono text-sm text-cyan-300">{synergy[k]}</dd>
            </div>
          ))}
        </dl>
      )}
    </section>
  );
}

function triPoint(h: number, t: number, e: number): [number, number] {
  // Convert three axis weights into barycentric coordinates on the triangle.
  const sum = h + t + e || 1;
  const wh = h / sum;
  const wt = t / sum;
  const we = e / sum;
  return [
    wh * V_HEALTH[0] + wt * V_TASTE[0] + we * V_EASE[0],
    wh * V_HEALTH[1] + wt * V_TASTE[1] + we * V_EASE[1],
  ];
}

function AxisLabel({
  xy,
  text,
  value,
  color,
  anchor = "middle",
}: {
  xy: [number, number];
  text: string;
  value?: number;
  color: string;
  anchor?: "start" | "middle" | "end";
}) {
  return (
    <g>
      <text x={xy[0]} y={xy[1]} fontSize={11} fill={color} textAnchor={anchor} fontWeight={600}>
        {text}
      </text>
      {typeof value === "number" && (
        <text
          x={xy[0]}
          y={xy[1] + 12}
          fontSize={10}
          fill="#94a3b8"
          textAnchor={anchor}
          className="mono"
        >
          {value}
        </text>
      )}
    </g>
  );
}
