import { useState } from "react";
import { Activity, ChefHat, Brain, Send } from "lucide-react";
import type { FitnessGoal, Mood, NegotiationRequest } from "../lib/types";
import { newSessionId } from "../lib/api";

interface Props {
  disabled: boolean;
  onSubmit: (req: NegotiationRequest) => void;
}

const GOALS: FitnessGoal[] = [
  "hypertrophy",
  "fat_loss",
  "focus",
  "endurance",
  "maintenance",
  "recovery",
];

const MOODS: Mood[] = [
  "stressed",
  "tired",
  "celebratory",
  "focused",
  "neutral",
  "anxious",
];

export function ContextForm({ disabled, onSubmit }: Props) {
  const [goal, setGoal] = useState<FitnessGoal>("hypertrophy");
  const [age, setAge] = useState(29);
  const [weight, setWeight] = useState(78);
  const [height, setHeight] = useState(178);
  const [allergies, setAllergies] = useState("peanut");
  const [inventory, setInventory] = useState(
    "chicken breast, spinach, olive oil, quinoa, lemon, eggs"
  );
  const [prep, setPrep] = useState(25);
  const [skill, setSkill] = useState(3);
  const [mood, setMood] = useState<Mood>("stressed");
  const [stress, setStress] = useState(4);
  const [note, setNote] = useState("long day, low energy");

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const payload: NegotiationRequest = {
      session_id: newSessionId(),
      bio: {
        goal,
        age,
        weight_kg: weight,
        height_cm: height,
        conditions: [],
        allergies: allergies.split(",").map((s) => s.trim()).filter(Boolean),
      },
      kitchen: {
        inventory: inventory.split(",").map((s) => s.trim()).filter(Boolean),
        prep_time_minutes: prep,
        skill_level: skill,
      },
      psych: { mood, stress_level: stress, note },
    };
    onSubmit(payload);
  };

  return (
    <form
      onSubmit={submit}
      className="glass rounded-2xl p-6 space-y-6"
      aria-label="Context form for nutrition debate"
    >
      <Section icon={<Activity size={16} />} title="Bio-Profile">
        <Row>
          <Field label="Goal" htmlFor="goal">
            <select
              id="goal"
              value={goal}
              onChange={(e) => setGoal(e.target.value as FitnessGoal)}
              className={inputClass}
            >
              {GOALS.map((g) => (
                <option key={g} value={g}>
                  {g.replace("_", " ")}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Age" htmlFor="age">
            <input
              id="age"
              type="number"
              min={12}
              max={100}
              value={age}
              onChange={(e) => setAge(Number(e.target.value))}
              className={inputClass}
            />
          </Field>
        </Row>
        <Row>
          <Field label="Weight (kg)" htmlFor="weight">
            <input
              id="weight"
              type="number"
              step={0.1}
              min={25}
              max={250}
              value={weight}
              onChange={(e) => setWeight(Number(e.target.value))}
              className={inputClass}
            />
          </Field>
          <Field label="Height (cm)" htmlFor="height">
            <input
              id="height"
              type="number"
              step={0.1}
              min={100}
              max={230}
              value={height}
              onChange={(e) => setHeight(Number(e.target.value))}
              className={inputClass}
            />
          </Field>
        </Row>
        <Field
          label="Allergies"
          htmlFor="allergies"
          help="Comma-separated. The Pathologist will veto matching ingredients."
        >
          <input
            id="allergies"
            type="text"
            value={allergies}
            onChange={(e) => setAllergies(e.target.value)}
            className={inputClass}
            aria-describedby="allergies-help"
          />
        </Field>
      </Section>

      <Section icon={<ChefHat size={16} />} title="Kitchen Context">
        <Field
          label="Inventory"
          htmlFor="inventory"
          help="Comma-separated items currently on hand."
        >
          <textarea
            id="inventory"
            value={inventory}
            onChange={(e) => setInventory(e.target.value)}
            rows={2}
            className={inputClass}
            aria-describedby="inventory-help"
          />
        </Field>
        <Row>
          <Field label="Prep time (min)" htmlFor="prep">
            <input
              id="prep"
              type="number"
              min={5}
              max={240}
              value={prep}
              onChange={(e) => setPrep(Number(e.target.value))}
              className={inputClass}
            />
          </Field>
          <Field label="Skill (1–5)" htmlFor="skill">
            <input
              id="skill"
              type="number"
              min={1}
              max={5}
              value={skill}
              onChange={(e) => setSkill(Number(e.target.value))}
              className={inputClass}
            />
          </Field>
        </Row>
      </Section>

      <Section icon={<Brain size={16} />} title="Psych Context">
        <Row>
          <Field label="Mood" htmlFor="mood">
            <select
              id="mood"
              value={mood}
              onChange={(e) => setMood(e.target.value as Mood)}
              className={inputClass}
            >
              {MOODS.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Stress (1–5)" htmlFor="stress">
            <input
              id="stress"
              type="number"
              min={1}
              max={5}
              value={stress}
              onChange={(e) => setStress(Number(e.target.value))}
              className={inputClass}
            />
          </Field>
        </Row>
        <Field label="Note" htmlFor="note" help="Optional short context (≤240 chars).">
          <input
            id="note"
            type="text"
            maxLength={240}
            value={note}
            onChange={(e) => setNote(e.target.value)}
            className={inputClass}
            aria-describedby="note-help"
          />
        </Field>
      </Section>

      <button
        type="submit"
        disabled={disabled}
        className="group relative inline-flex w-full items-center justify-center gap-2 rounded-xl border border-cyan-400/30 bg-cyan-400/10 px-4 py-3 font-semibold text-cyan-300 transition hover:bg-cyan-400/20 disabled:cursor-not-allowed disabled:opacity-50"
      >
        <Send size={16} aria-hidden="true" />
        {disabled ? "Negotiating…" : "Start negotiation"}
      </button>
    </form>
  );
}

const inputClass =
  "w-full rounded-lg border border-white/10 bg-slate-900/60 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:border-cyan-400/50 focus:outline-none";

function Row({ children }: { children: React.ReactNode }) {
  return <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">{children}</div>;
}

function Section({
  icon,
  title,
  children,
}: {
  icon: React.ReactNode;
  title: string;
  children: React.ReactNode;
}) {
  return (
    <fieldset className="space-y-3">
      <legend className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
        <span aria-hidden="true" className="text-cyan-400">
          {icon}
        </span>
        {title}
      </legend>
      {children}
    </fieldset>
  );
}

function Field({
  label,
  htmlFor,
  help,
  children,
}: {
  label: string;
  htmlFor: string;
  help?: string;
  children: React.ReactNode;
}) {
  return (
    <label htmlFor={htmlFor} className="block">
      <span className="mb-1 block text-xs font-medium text-slate-300">{label}</span>
      {children}
      {help ? (
        <span id={`${htmlFor}-help`} className="mt-1 block text-[11px] text-slate-500">
          {help}
        </span>
      ) : null}
    </label>
  );
}
