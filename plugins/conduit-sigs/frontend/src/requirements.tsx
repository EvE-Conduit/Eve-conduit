// A small rule set editor for program requirements. The site's own editor reads the full list of rule types, which is
// for people who manage access; this one reads only the types a program manager may use (GET /rule-types), and the
// server checks the same list again when the program is saved.
import { api, Badge, Button, Input, Segmented, Select, Switch } from "@conduit/sdk";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { Trash, X } from "./icons";
import { BASE, type RuleSet } from "./types";

interface ParamSpec {
  name: string;
  type: string;
  label: string;
  multiple: boolean;
  choices: { value: string; label: string }[];
  default: unknown;
  min: number | null;
  max: number | null;
  help: string;
}

interface TypeSpec {
  key: string;
  label: string;
  description: string;
  category: string;
  params: ParamSpec[];
}

type Rule = NonNullable<RuleSet["rules"]>[number];

function defaults(spec: TypeSpec): Record<string, unknown> {
  return Object.fromEntries(spec.params.map((p) => [p.name, p.default ?? (p.multiple ? [] : p.type === "bool" ? false : p.type === "choice" ? p.choices[0]?.value : "")]));
}

const LOOKUP = new Set(["skill", "corporation", "alliance", "ship", "ship_group", "item"]);

export function RequirementsEditor({ value, onChange }: { value: RuleSet; onChange: (v: RuleSet) => void }) {
  const { data: types = [] } = useQuery({ queryKey: ["sigs", "rule-types"], queryFn: () => api.get<TypeSpec[]>(`${BASE}/rule-types`), staleTime: 300_000 });
  const rules = value.rules ?? [];
  const match = value.match ?? "all";
  const set = (next: Rule[], m = match) => onChange(next.length ? { match: m, rules: next } : {});
  const byKey = Object.fromEntries(types.map((t) => [t.key, t]));
  return (
    <div className="space-y-3">
      {rules.length > 1 && (
        <Segmented<"all" | "any"> value={match} onChange={(m) => set(rules, m)} options={[{ value: "all", label: "Meet all" }, { value: "any", label: "Meet any" }]} aria-label="Match" />
      )}
      {rules.length === 0 && <p className="text-sm text-subtle">No requirements: anyone in the coalition may ask.</p>}
      {rules.map((r, i) => {
        const spec = byKey[r.type];
        return (
          <div key={i} className="space-y-2 border border-border bg-surface-2/40 p-3">
            <div className="flex items-center gap-2">
              <span className="flex-1 text-sm font-medium">{spec?.label ?? r.type}</span>
              <label className="inline-flex items-center gap-1.5 text-xs text-muted"><Switch checked={!!r.negate} onCheckedChange={(negate) => set(rules.map((x, n) => (n === i ? { ...x, negate } : x)))} /> Not</label>
              <Button size="icon-sm" variant="ghost" className="text-danger-fg" onClick={() => set(rules.filter((_, n) => n !== i))} aria-label="Remove requirement"><Trash /></Button>
            </div>
            {!spec && <p className="text-xs text-warning-fg">Only someone who manages access can change this one.</p>}
            {spec?.params.map((p) => (
              <ParamInput key={p.name} spec={p} value={r.params[p.name]} onChange={(v) => set(rules.map((x, n) => (n === i ? { ...x, params: { ...x.params, [p.name]: v } } : x)))} />
            ))}
          </div>
        );
      })}
      <Select value="" onChange={(e) => { const t = byKey[e.target.value]; if (t) set([...rules, { type: t.key, params: defaults(t), negate: false }]); }} className="max-w-sm" aria-label="Add a requirement">
        <option value="">+ Add a requirement…</option>
        {types.map((t) => <option key={t.key} value={t.key}>{t.category}: {t.label}</option>)}
      </Select>
    </div>
  );
}

function ParamInput({ spec, value, onChange }: { spec: ParamSpec; value: unknown; onChange: (v: unknown) => void }) {
  if (spec.type === "bool") return <label className="inline-flex items-center gap-2 text-xs"><Switch checked={!!value} onCheckedChange={onChange} /> {spec.label}</label>;
  if (spec.type === "choice")
    return (
      <label className="block text-xs text-muted">{spec.label}
        <Select value={String(value ?? "")} onChange={(e) => onChange(e.target.value)} className="mt-1 max-w-sm">
          {spec.choices.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
        </Select>
      </label>
    );
  if (LOOKUP.has(spec.type)) return <Lookup spec={spec} value={value} onChange={onChange} />;
  return (
    <label className="block text-xs text-muted">{spec.label}
      <Input type={spec.type === "int" ? "number" : "text"} value={String(value ?? "")} min={spec.min ?? undefined} max={spec.max ?? undefined}
        onChange={(e) => onChange(spec.type === "int" ? Number(e.target.value) : e.target.value)} className="mt-1 max-w-xs" />
      {spec.help && <span className="mt-1 block text-subtle">{spec.help}</span>}
    </label>
  );
}

function Lookup({ spec, value, onChange }: { spec: ParamSpec; value: unknown; onChange: (v: unknown) => void }) {
  const ids = (Array.isArray(value) ? value : value ? [value] : []).map(Number);
  const [q, setQ] = useState("");
  const { data: picked = [] } = useQuery({
    queryKey: ["sigs", "rule-options", spec.type, ids.join(",")],
    queryFn: () => api.get<{ id: number; name: string; hint: string }[]>(`${BASE}/rule-options?type=${spec.type}&ids=${ids.join(",")}`),
    enabled: ids.length > 0,
  });
  const { data: hits = [] } = useQuery({
    queryKey: ["sigs", "rule-options", spec.type, "q", q],
    queryFn: () => api.get<{ id: number; name: string; hint: string }[]>(`${BASE}/rule-options?type=${spec.type}&q=${encodeURIComponent(q)}`),
    enabled: q.trim().length >= 2,
  });
  const add = (id: number) => {
    onChange(spec.multiple ? [...new Set([...ids, id])] : id);
    setQ("");
  };
  return (
    <div className="space-y-1.5 text-xs text-muted">
      <div>{spec.label}</div>
      <div className="flex flex-wrap gap-1.5">
        {picked.map((o) => (
          <Badge key={o.id} tone="accent">{o.name}
            <button type="button" aria-label={`Remove ${o.name}`} onClick={() => onChange(spec.multiple ? ids.filter((x) => x !== o.id) : null)}><X className="size-3" /></button>
          </Badge>
        ))}
      </div>
      {(spec.multiple || ids.length === 0) && <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search…" className="max-w-sm" />}
      {hits.length > 0 && (
        <ul className="max-h-40 max-w-sm divide-y divide-border overflow-auto border border-border">
          {hits.map((h) => <li key={h.id}><button type="button" className="w-full px-2 py-1 text-left hover:bg-hover" onClick={() => add(h.id)}>{h.name} <span className="text-subtle">{h.hint}</span></button></li>)}
        </ul>
      )}
      {spec.help && <span className="block text-subtle">{spec.help}</span>}
    </div>
  );
}
