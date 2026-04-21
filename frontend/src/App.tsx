import { useMemo } from "react";
import { Sparkles } from "lucide-react";
import { ContextForm } from "./components/ContextForm";
import { WarRoom } from "./components/WarRoom";
import { SynergyGauge } from "./components/SynergyGauge";
import { GoldenProtocol } from "./components/GoldenProtocol";
import { useDebateStream } from "./hooks/useDebateStream";
import type { AgentRole } from "./lib/types";

export default function App() {
  const { state, start, reset } = useDebateStream();
  const streaming = state.status === "streaming";

  const currentSpeaker: AgentRole | null = useMemo(() => {
    if (!streaming) return null;
    // Heuristic: after N turns, who's probably next in the Director schedule?
    const order: AgentRole[] = [
      "pathologist",
      "chef",
      "anchor",
      "pathologist", // rebuttal
      "chef",
      "anchor", // mediation
      "pathologist",
      "chef",
      "consensus_lead",
    ];
    return order[state.turns.length] ?? null;
  }, [state.turns.length, streaming]);

  return (
    <div className="mx-auto max-w-[1400px] px-4 py-6 lg:px-8">
      <header className="mb-8 flex flex-col gap-1">
        <div className="flex items-center gap-2">
          <div
            aria-hidden="true"
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-cyan-400/10 text-cyan-300 ring-1 ring-cyan-400/30"
          >
            <Sparkles size={16} />
          </div>
          <h1 className="font-display text-2xl font-semibold tracking-tight">
            Synapse-Table
          </h1>
          <span className="mono ml-2 rounded-full border border-white/10 bg-slate-900/60 px-2 py-0.5 text-[10px] uppercase tracking-wider text-slate-400">
            Multi-Agent Nutrition Negotiator
          </span>
        </div>
        <p className="max-w-2xl text-sm text-slate-400">
          Four AI personas debate your bio, kitchen, and mood context in real time,
          then synthesize one actionable Golden Protocol you can cook right now.
        </p>
      </header>

      <main id="main" className="grid grid-cols-1 gap-6 lg:grid-cols-[380px_1fr]">
        <aside className="flex flex-col gap-6">
          <ContextForm disabled={streaming} onSubmit={start} />
          <SynergyGauge
            turns={state.turns}
            synergy={state.protocol?.synergy ?? null}
          />
          {state.status === "error" && (
            <div
              role="alert"
              className="rounded-xl border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-200"
            >
              <strong className="font-semibold">Error:</strong> {state.error}
              <button
                onClick={reset}
                className="ml-2 underline underline-offset-2 hover:text-white"
              >
                reset
              </button>
            </div>
          )}
          {state.status === "completed" && (
            <button
              onClick={reset}
              className="rounded-xl border border-white/10 bg-slate-900/60 px-4 py-2 text-sm text-slate-300 hover:border-cyan-400/40"
            >
              New negotiation
            </button>
          )}
        </aside>

        <section className="flex flex-col gap-6">
          <WarRoom
            turns={state.turns}
            streaming={streaming}
            currentSpeaker={currentSpeaker}
          />
          {state.protocol && (
            <GoldenProtocol
              protocol={state.protocol}
              converged={state.converged}
              deadlocked={state.deadlocked}
            />
          )}
          {!streaming && !state.protocol && (
            <div className="glass rounded-2xl p-10 text-center text-sm text-slate-500">
              <p className="mb-2 font-display text-lg text-slate-300">Ready.</p>
              <p>Fill the context on the left and start the negotiation.</p>
            </div>
          )}
        </section>
      </main>

      <footer className="mt-10 text-center text-[11px] text-slate-600">
        Vertex AI · Cloud Run · Firestore · asia-south1
      </footer>
    </div>
  );
}
