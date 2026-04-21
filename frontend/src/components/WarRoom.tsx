import { useMemo } from "react";
import clsx from "clsx";
import type { AgentRole, AgentTurn } from "../lib/types";
import { AgentCard } from "./AgentCard";

interface Props {
  turns: AgentTurn[];
  streaming: boolean;
  currentSpeaker: AgentRole | null;
}

const LANES: { role: AgentRole; title: string; tone: string }[] = [
  { role: "pathologist", title: "Pathologist", tone: "text-role-pathologist" },
  { role: "chef", title: "Executive Chef", tone: "text-role-chef" },
  { role: "anchor", title: "Behavioral Anchor", tone: "text-role-anchor" },
  { role: "consensus_lead", title: "Consensus Lead", tone: "text-role-lead" },
];

export function WarRoom({ turns, streaming, currentSpeaker }: Props) {
  const byRole = useMemo(() => {
    const m: Record<AgentRole, AgentTurn[]> = {
      pathologist: [],
      chef: [],
      anchor: [],
      consensus_lead: [],
    };
    for (const t of turns) m[t.role].push(t);
    return m;
  }, [turns]);

  return (
    <section
      className="glass rounded-2xl p-5"
      aria-labelledby="warroom-heading"
    >
      <header className="mb-4 flex items-center justify-between">
        <h2 id="warroom-heading" className="font-display text-lg font-semibold">
          The War Room
        </h2>
        <StreamPulse streaming={streaming} />
      </header>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2 xl:grid-cols-4">
        {LANES.map((lane) => {
          const lane_turns = byRole[lane.role];
          const isTyping = streaming && currentSpeaker === lane.role;
          return (
            <div
              key={lane.role}
              className="flex flex-col gap-3"
              role="log"
              aria-live="polite"
              aria-label={`${lane.title} turns`}
            >
              <div
                className={clsx(
                  "flex items-center justify-between rounded-lg border border-white/10 bg-slate-900/40 px-3 py-2 text-xs font-semibold",
                  lane.tone
                )}
              >
                <span>{lane.title}</span>
                <span className="text-slate-500 mono">{lane_turns.length} turn{lane_turns.length === 1 ? "" : "s"}</span>
              </div>
              <div className="flex flex-col gap-3 min-h-[120px]">
                {lane_turns.map((t) => (
                  <AgentCard key={t.turn_id} turn={t} />
                ))}
                {isTyping && <TypingIndicator />}
                {lane_turns.length === 0 && !isTyping && (
                  <div className="rounded-lg border border-dashed border-white/10 p-4 text-center text-[11px] text-slate-600">
                    awaiting first turn…
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}

function StreamPulse({ streaming }: { streaming: boolean }) {
  return (
    <div
      className="flex items-center gap-2 text-xs text-slate-400"
      aria-live="off"
    >
      <span
        className={clsx(
          "inline-block h-2 w-2 rounded-full",
          streaming ? "bg-cyan-400 animate-pulse" : "bg-slate-600"
        )}
        aria-hidden="true"
      />
      {streaming ? "debate live" : "standby"}
    </div>
  );
}

function TypingIndicator() {
  return (
    <div className="glass rounded-lg px-3 py-2 text-xs text-slate-400" aria-label="agent is composing">
      <span className="inline-flex gap-1">
        <Dot delay={0} />
        <Dot delay={0.15} />
        <Dot delay={0.3} />
      </span>
      <span className="ml-2">composing…</span>
    </div>
  );
}

function Dot({ delay }: { delay: number }) {
  return (
    <span
      aria-hidden="true"
      className="inline-block h-1.5 w-1.5 rounded-full bg-cyan-400"
      style={{
        animation: "bounce 1s infinite",
        animationDelay: `${delay}s`,
      }}
    />
  );
}
