import { Stethoscope, ChefHat, HeartPulse, Compass, MessageSquareQuote, Ban, HandshakeIcon, Lightbulb, ShieldAlert, Sparkles } from "lucide-react";
import clsx from "clsx";
import type { AgentRole, AgentTurn, TurnKind } from "../lib/types";

interface Props {
  turn: AgentTurn;
}

const ROLE_META: Record<AgentRole, { label: string; color: string; icon: React.ReactNode; pattern: string }> = {
  pathologist: {
    label: "The Pathologist",
    color: "text-role-pathologist border-role-pathologist/40",
    icon: <Stethoscope size={16} aria-hidden="true" />,
    pattern: "◆", // non-color signal
  },
  chef: {
    label: "The Executive Chef",
    color: "text-role-chef border-role-chef/40",
    icon: <ChefHat size={16} aria-hidden="true" />,
    pattern: "▲",
  },
  anchor: {
    label: "The Behavioral Anchor",
    color: "text-role-anchor border-role-anchor/40",
    icon: <HeartPulse size={16} aria-hidden="true" />,
    pattern: "●",
  },
  consensus_lead: {
    label: "The Consensus Lead",
    color: "text-role-lead border-role-lead/40",
    icon: <Compass size={16} aria-hidden="true" />,
    pattern: "✦",
  },
};

const KIND_META: Record<TurnKind, { label: string; icon: React.ReactNode }> = {
  opening: { label: "Opening", icon: <MessageSquareQuote size={12} aria-hidden="true" /> },
  rebuttal: { label: "Rebuttal", icon: <ShieldAlert size={12} aria-hidden="true" /> },
  concession: { label: "Concession", icon: <HandshakeIcon size={12} aria-hidden="true" /> },
  proposal: { label: "Proposal", icon: <Lightbulb size={12} aria-hidden="true" /> },
  veto: { label: "Veto", icon: <Ban size={12} aria-hidden="true" /> },
  synthesis: { label: "Synthesis", icon: <Sparkles size={12} aria-hidden="true" /> },
};

export function AgentCard({ turn }: Props) {
  const meta = ROLE_META[turn.role];
  const kind = KIND_META[turn.kind];
  return (
    <article
      className={clsx(
        "glass rounded-xl p-4 shadow-glass border-l-2 animate-[fadeIn_.25s_ease-out]",
        meta.color
      )}
      aria-label={`${meta.label} — ${kind.label}`}
    >
      <header className="mb-2 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-xs font-semibold">
          <span aria-hidden="true" className="mono opacity-80">
            {meta.pattern}
          </span>
          <span className={clsx("flex items-center gap-1", meta.color.split(" ")[0])}>
            {meta.icon}
            {meta.label}
          </span>
        </div>
        <span className="inline-flex items-center gap-1 rounded-full border border-white/10 bg-slate-900/70 px-2 py-0.5 text-[10px] uppercase tracking-wider text-slate-300">
          {kind.icon}
          {kind.label}
        </span>
      </header>

      <p className="text-sm leading-relaxed text-slate-100">{turn.claim}</p>

      {turn.evidence.length > 0 && (
        <ul className="mt-3 space-y-1 text-xs text-slate-400" aria-label="evidence">
          {turn.evidence.map((e, i) => (
            <li key={i} className="flex gap-2">
              <span aria-hidden="true" className="text-cyan-400/70">›</span>
              <span>{e}</span>
            </li>
          ))}
        </ul>
      )}

      <footer className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-slate-500">
        <span className="mono">round {turn.round}</span>
        <span aria-label={`confidence ${Math.round(turn.confidence * 100)} percent`}>
          conf {(turn.confidence * 100).toFixed(0)}%
        </span>
        <span aria-hidden="true" className="mono opacity-70">
          H{(turn.priority_scores.health * 100).toFixed(0)} · T
          {(turn.priority_scores.taste * 100).toFixed(0)} · E
          {(turn.priority_scores.ease * 100).toFixed(0)} · M
          {(turn.priority_scores.mood * 100).toFixed(0)}
        </span>
        {turn.addressed_to && (
          <span className="text-slate-400">→ {turn.addressed_to.replace("_", " ")}</span>
        )}
      </footer>
    </article>
  );
}
