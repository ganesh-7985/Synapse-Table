import { Sparkles, Clock, Flame, CheckCircle2 } from "lucide-react";
import type { GoldenProtocol as GP } from "../lib/types";

interface Props {
  protocol: GP;
  converged: boolean;
  deadlocked: boolean;
}

export function GoldenProtocol({ protocol, converged, deadlocked }: Props) {
  return (
    <section
      className="glass rounded-2xl p-6 border-cyan-400/30"
      aria-labelledby="protocol-heading"
    >
      <header className="mb-4 flex items-center justify-between gap-3">
        <h2
          id="protocol-heading"
          className="flex items-center gap-2 font-display text-xl font-semibold text-cyan-300"
        >
          <Sparkles size={20} aria-hidden="true" />
          The Golden Protocol
        </h2>
        <StatusBadge converged={converged} deadlocked={deadlocked} />
      </header>

      <p className="mb-5 text-sm leading-relaxed text-slate-200">{protocol.rationale}</p>

      <div className="mb-5 flex flex-wrap items-center gap-3 text-xs">
        <Pill icon={<Clock size={12} />} label={`${protocol.prep_time_minutes} min total`} />
        <Pill icon={<Flame size={12} />} label={`${totalCalories(protocol)} kcal`} />
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {protocol.meal_plan.map((m, i) => (
          <article
            key={i}
            className="rounded-xl border border-white/10 bg-slate-900/40 p-4"
          >
            <h3 className="mb-2 font-display text-base font-semibold text-slate-100">
              {m.name}
            </h3>
            <div className="mb-3 flex flex-wrap items-center gap-3 text-[11px] text-slate-400">
              <span className="mono">{m.prep_time_minutes} min</span>
              <span className="mono">{m.approx_calories} kcal</span>
              {Object.entries(m.macros).map(([k, v]) => (
                <span key={k} className="mono">
                  {k.replace("_g", "")}: {Math.round(v)}g
                </span>
              ))}
            </div>
            <div className="mb-3">
              <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                Ingredients
              </div>
              <ul className="flex flex-wrap gap-1.5 text-[11px]">
                {m.ingredients.map((ing, j) => (
                  <li
                    key={j}
                    className="rounded-full border border-white/10 bg-slate-900/60 px-2 py-0.5 text-slate-300"
                  >
                    {ing}
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                Steps
              </div>
              <ol className="list-decimal space-y-1 pl-5 text-[12px] text-slate-300">
                {m.steps.map((s, j) => (
                  <li key={j}>{s}</li>
                ))}
              </ol>
            </div>
          </article>
        ))}
      </div>

      {protocol.conceded_points.length > 0 && (
        <section className="mt-5 rounded-xl border border-white/10 bg-slate-900/40 p-4">
          <h3 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Trade-offs (transparent trail)
          </h3>
          <ul className="space-y-1 text-xs text-slate-300">
            {protocol.conceded_points.map((c, i) => (
              <li key={i} className="flex items-start gap-2">
                <CheckCircle2
                  size={12}
                  className="mt-0.5 flex-shrink-0 text-cyan-400/80"
                  aria-hidden="true"
                />
                <span>{c}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </section>
  );
}

function StatusBadge({ converged, deadlocked }: { converged: boolean; deadlocked: boolean }) {
  if (deadlocked) {
    return (
      <span className="rounded-full border border-orange-400/40 bg-orange-400/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-orange-300">
        best-effort (deadlock)
      </span>
    );
  }
  if (converged) {
    return (
      <span className="rounded-full border border-emerald-400/40 bg-emerald-400/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-emerald-300">
        converged
      </span>
    );
  }
  return (
    <span className="rounded-full border border-cyan-400/30 bg-cyan-400/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-cyan-300">
      synthesized
    </span>
  );
}

function Pill({ icon, label }: { icon: React.ReactNode; label: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-slate-900/60 px-2.5 py-1 text-slate-200">
      <span className="text-cyan-400" aria-hidden="true">
        {icon}
      </span>
      {label}
    </span>
  );
}

function totalCalories(p: GP): number {
  return p.meal_plan.reduce((sum, m) => sum + (m.approx_calories ?? 0), 0);
}
