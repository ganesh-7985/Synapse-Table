export type AgentRole = "pathologist" | "chef" | "anchor" | "consensus_lead";

export type TurnKind =
  | "opening"
  | "rebuttal"
  | "concession"
  | "proposal"
  | "veto"
  | "synthesis";

export interface PriorityScores {
  health: number;
  taste: number;
  ease: number;
  mood: number;
}

export interface AgentTurn {
  turn_id: string;
  role: AgentRole;
  kind: TurnKind;
  addressed_to: AgentRole | null;
  round: number;
  claim: string;
  evidence: string[];
  priority_scores: PriorityScores;
  confidence: number;
  created_at: string;
}

export interface SynergyScore {
  health: number;
  taste: number;
  ease: number;
  mood: number;
}

export interface MealItem {
  name: string;
  ingredients: string[];
  steps: string[];
  prep_time_minutes: number;
  approx_calories: number;
  macros: Record<string, number>;
}

export interface GoldenProtocol {
  debate_id: string;
  meal_plan: MealItem[];
  prep_time_minutes: number;
  synergy: SynergyScore;
  rationale: string;
  conceded_points: string[];
  sourced_turns: string[];
}

export type FitnessGoal =
  | "hypertrophy"
  | "fat_loss"
  | "focus"
  | "endurance"
  | "maintenance"
  | "recovery";

export type Mood =
  | "stressed"
  | "tired"
  | "celebratory"
  | "focused"
  | "neutral"
  | "anxious";

export interface NegotiationRequest {
  session_id: string;
  bio: {
    goal: FitnessGoal;
    age: number;
    weight_kg: number;
    height_cm: number;
    conditions: string[];
    allergies: string[];
  };
  kitchen: {
    inventory: string[];
    prep_time_minutes: number;
    skill_level: number;
  };
  psych: {
    mood: Mood;
    stress_level: number;
    note: string;
  };
}

export type StreamEvent =
  | { event: "debate_started"; data: { debate_id: string } }
  | { event: "phase"; data: { round: number; label: string; l2?: number; converged?: boolean; deadlocked?: boolean } }
  | { event: "turn"; data: { turn: AgentTurn } }
  | { event: "protocol"; data: { protocol: GoldenProtocol } }
  | { event: "debate_completed"; data: { debate_id: string; converged: boolean; deadlocked: boolean; rounds: number } }
  | { event: "error"; data: { message: string } };
