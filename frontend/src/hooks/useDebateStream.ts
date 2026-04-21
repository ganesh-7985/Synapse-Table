import { useCallback, useRef, useState } from "react";
import { fetchEventSource } from "@microsoft/fetch-event-source";
import { apiUrl } from "../lib/api";
import type {
  AgentTurn,
  GoldenProtocol,
  NegotiationRequest,
  StreamEvent,
} from "../lib/types";

type Status = "idle" | "streaming" | "completed" | "error";

interface PhaseEntry {
  round: number;
  label: string;
  l2?: number;
}

export interface DebateStreamState {
  status: Status;
  debateId: string | null;
  turns: AgentTurn[];
  phases: PhaseEntry[];
  protocol: GoldenProtocol | null;
  error: string | null;
  converged: boolean;
  deadlocked: boolean;
}

const INITIAL: DebateStreamState = {
  status: "idle",
  debateId: null,
  turns: [],
  phases: [],
  protocol: null,
  error: null,
  converged: false,
  deadlocked: false,
};

export function useDebateStream() {
  const [state, setState] = useState<DebateStreamState>(INITIAL);
  const abortRef = useRef<AbortController | null>(null);

  const reset = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    setState(INITIAL);
  }, []);

  const start = useCallback(async (payload: NegotiationRequest) => {
    abortRef.current?.abort();
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    setState({ ...INITIAL, status: "streaming" });

    try {
      await fetchEventSource(apiUrl("/negotiate"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
        signal: ctrl.signal,
        openWhenHidden: true,
        async onopen(resp) {
          if (!resp.ok) {
            throw new Error(`stream open failed: ${resp.status}`);
          }
        },
        onmessage(msg) {
          if (!msg.event || msg.event === "ping") return;
          try {
            const evt = { event: msg.event, data: JSON.parse(msg.data) } as StreamEvent;
            setState((prev) => applyEvent(prev, evt));
          } catch (parseErr) {
            console.warn("[SSE] failed to parse event", msg, parseErr);
          }
        },
        onclose() {
          // Server closed the connection normally (debate finished).
          // Mark completed if not already done via debate_completed event.
          setState((prev) =>
            prev.status === "streaming"
              ? { ...prev, status: "completed" }
              : prev
          );
        },
        onerror(err) {
          // Throw to stop automatic retries; surface to UI.
          throw err;
        },
      });
    } catch (err) {
      if ((err as DOMException)?.name === "AbortError") return;
      // Don't overwrite a "completed" status that onclose/debate_completed set.
      setState((prev) => {
        if (prev.status === "completed") return prev;
        return {
          ...prev,
          status: "error",
          error: (err as Error).message ?? "stream error",
        };
      });
    }
  }, []);

  return { state, start, reset };
}

function applyEvent(prev: DebateStreamState, evt: StreamEvent): DebateStreamState {
  switch (evt.event) {
    case "debate_started":
      return { ...prev, debateId: evt.data.debate_id };
    case "phase":
      return {
        ...prev,
        phases: [
          ...prev.phases,
          { round: evt.data.round, label: evt.data.label, l2: evt.data.l2 },
        ],
      };
    case "turn":
      return { ...prev, turns: [...prev.turns, evt.data.turn] };
    case "protocol":
      return { ...prev, protocol: evt.data.protocol };
    case "debate_completed":
      return {
        ...prev,
        status: "completed",
        converged: evt.data.converged,
        deadlocked: evt.data.deadlocked,
      };
    case "error":
      return { ...prev, status: "error", error: evt.data.message };
    default:
      return prev;
  }
}
