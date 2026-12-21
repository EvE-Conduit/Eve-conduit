// Setting up programs (sigs.manage_programs): stage groups, vetters, votes, the coalition, questions, requirements,
// the SIG's own link, and confirming removals the safety brake held back.
import {
  Alert, api, Badge, Button, Card, CardBody, ConfirmDialog, Dialog, DiscordPings, EmptyState, Field, Input, PageHeader, Select, Skeleton,
  Switch, Textarea, toast,
} from "@conduit/sdk";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router";

import { Back, Copy, Down, Plus, Settings, Trash, Up, X } from "./icons";
import { RequirementsEditor } from "./requirements";
import { BASE, type Entity, HOME, type Kind, type ProgramInfo, type Question, type Ref, type RuleSet } from "./types";

interface ProgramsData {
  programs: ProgramInfo[];
  groups: Ref[];
  states: Ref[];
  manages_access: boolean;
}

type Draft = Omit<ProgramInfo, "id" | "candidate_group" | "probation_group" | "vetted_group" | "vetter_group" | "allowed_states" | "allowed_groups" | "open_requests" | "members" | "requests" | "pending_batch" | "requirements_text" | "questions"> & {
  id?: number;
  candidate_group: number | null;
  probation_group: number | null;
  vetted_group: number | null;
  vetter_group: number | null;
  allowed_states: number[];
  allowed_groups: number[];
  questions: (Question & { choicesText?: string })[];
};

const KINDS: { value: Kind; label: string }[] = [
  { value: "text", label: "Short answer" },
  { value: "long", label: "Long answer" },
  { value: "yesno", label: "Yes / no" },
  { value: "choice", label: "Pick one" },
];

const EMPTY: Draft = {
  name: "", slug: "", description: "", open: true, link_enabled: true, invite_only: false, esi_scopes: [],
  candidate_group: null, probation_group: null, vetted_group: null, vetter_group: null,
  approvals_needed: 2, veto: true, vouches_allowed: true, vouches_required: 0, probation_days: 0, revet_days: 0, revet_grace_days: 14,
  brake_percent: 25, requirements: {}, show_requirements_public: true, allowed_alliances: [], allowed_corporations: [], allowed_states: [], allowed_groups: [],
  questions: [
    { id: "", label: "Why do you want to join?", help: "", kind: "long", choices: [], required: true },
    { id: "", label: "Who in the SIG knows you?", help: "", kind: "text", choices: [], required: false },
  ],
};

function toDraft(p: ProgramInfo): Draft {
  return {
    ...p,
    candidate_group: p.candidate_group?.id ?? null, probation_group: p.probation_group?.id ?? null,
    vetted_group: p.vetted_group?.id ?? null, vetter_group: p.vetter_group?.id ?? null,
    allowed_states: p.allowed_states.map((s) => s.id), allowed_groups: p.allowed_groups.map((g) => g.id),
    questions: p.questions.map((q) => ({ ...q })),
  };
}

const linkOf = (slug: string) => `${window.location.origin}/public/p/sigs/${slug}`;

export function ProgramsPage() {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({ queryKey: ["sigs", "programs"], queryFn: () => api.get<ProgramsData>(`${BASE}/programs`) });
  const [draft, setDraft] = useState<Draft | null>(null);
  const [deleting, setDeleting] = useState<ProgramInfo | null>(null);
  const [slugEdit, setSlugEdit] = useState<{ p: ProgramInfo; slug: string } | null>(null);
  const refresh = () => qc.invalidateQueries({ queryKey: ["sigs"] });
  const fail = (e: Error) => toast.error(e.message);

  const save = useMutation({
    mutationFn: (d: Draft) => {
      const body = {
        ...d,
        allowed_alliances: d.allowed_alliances.map((a) => a.id),
        allowed_corporations: d.allowed_corporations.map((c) => c.id),
        questions: d.questions.map(({ choicesText, ...q }) => ({ ...q, choices: q.kind === "choice" ? (choicesText ?? q.choices.join("\n")).split("\n") : [] })),
      };
      return d.id ? api.put(`${BASE}/programs/${d.id}`, body) : api.post(`${BASE}/programs`, body);
    },
    onSuccess: () => {
      toast.success("Program saved");
      setDraft(null);
      refresh();
    },
    onError: fail,
  });
  const link = useMutation({
    mutationFn: ({ p, enabled, slug }: { p: ProgramInfo; enabled?: boolean; slug?: string }) => api.put(`${BASE}/programs/${p.id}/link`, { enabled, slug }),
    onSuccess: () => {
      setSlugEdit(null);
      refresh();
    },
    onError: fail,
  });
  const confirm = useMutation({
    mutationFn: (batchId: number) => api.post<{ removed: number }>(`${BASE}/batches/${batchId}/confirm`),
    onSuccess: (r) => {
      toast.success(`${r.removed} taken out`);
      refresh();
    },
    onError: fail,
  });

  return (
    <>
      <Link to={HOME} className="mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-text"><Back /> SIGs</Link>
      <PageHeader
        eyebrow="SIGs"
        title="Programs"
        icon={<Settings />}
        description="One program per SIG: who may ask, who vets, how many approvals it takes, and which groups people move through."
        actions={<Button variant="primary" onClick={() => setDraft({ ...EMPTY, questions: EMPTY.questions.map((q) => ({ ...q })) })}><Plus /> New program</Button>}
      />
      {isLoading || !data ? (
        <Skeleton className="h-40" />
      ) : data.programs.length === 0 ? (
        <Card><EmptyState icon={<Settings />} title="No programs yet" description="Make the groups first (Candidate, Vetted, optionally Probation, and the vetters), then a program." /></Card>
      ) : (
        <div className="space-y-4">
          {data.programs.map((p) => (
            <Card key={p.id}>
              <CardBody className="space-y-3">
                {p.pending_batch && (
                  <Alert
                    tone="warning"
                    title={`Safety brake: ${p.pending_batch.people.length} of ${p.pending_batch.population} people would be taken out at once`}
                    action={<Button size="sm" variant="solidDanger" loading={confirm.isPending} onClick={() => confirm.mutate(p.pending_batch!.id)}>Take them out</Button>}
                  >
                    Their mains are no longer in the coalition: {p.pending_batch.people.map((x) => `${x.name}${x.alliance ? ` (${x.alliance})` : ""}`).join(", ")}.
                    Confirm, or wait for the next check (it looks again every 30 minutes).
                  </Alert>
                )}
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="font-medium">{p.name}</div>
                    <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted">
                      <span className="font-mono">/public/p/sigs/{p.slug}</span>
                      <Button size="sm" variant="ghost" onClick={() => navigator.clipboard.writeText(linkOf(p.slug)).then(() => toast.success("Link copied"))}><Copy /> Copy link</Button>
                      <Button size="sm" variant="ghost" onClick={() => setSlugEdit({ p, slug: p.slug })}>Change</Button>
                    </div>
                  </div>
                  <label className="inline-flex shrink-0 items-center gap-2 text-xs text-muted">
                    {p.link_enabled ? "Link on" : "Link off"}
                    <Switch checked={p.link_enabled} onCheckedChange={(enabled) => link.mutate({ p, enabled })} aria-label={`${p.name}'s link is on`} />
                  </label>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  <Badge>{p.members} in it</Badge>
                  <Badge>{p.open_requests} open request{p.open_requests === 1 ? "" : "s"}</Badge>
                  <Badge>{p.approvals_needed} approvals{p.veto ? ", veto" : ""}</Badge>
                  {p.invite_only && <Badge tone="warning">invite only</Badge>}
                  {p.candidate_group && <Badge tone="accent">{p.candidate_group.name}</Badge>}
                  {p.probation_group && <Badge tone="accent">{p.probation_group.name} · {p.probation_days}d</Badge>}
                  {p.vetted_group && <Badge tone="accent">{p.vetted_group.name}</Badge>}
                  {p.vetter_group && <Badge>vetters: {p.vetter_group.name}</Badge>}
                </div>
                {p.requirements_text && <p className="text-xs text-muted">Requirements: {p.requirements_text}</p>}
                <div className="flex gap-2">
                  <Button size="sm" onClick={() => setDraft(toDraft(p))}>Edit</Button>
                  {!p.requests && <Button size="sm" variant="ghost" className="text-danger-fg" onClick={() => setDeleting(p)}><Trash /> Delete</Button>}
                </div>
              </CardBody>
            </Card>
          ))}
        </div>
      )}
      <div className="mt-6 max-w-3xl"><DiscordPings plugin="sigs" /></div>
      {draft && data && <ProgramEditor draft={draft} setDraft={setDraft} data={data} saving={save.isPending} onSave={() => save.mutate(draft)} />}
      <ConfirmDialog open={!!deleting} onOpenChange={(o) => !o && setDeleting(null)} title={`Delete ${deleting?.name}?`} danger confirmLabel="Delete"
        onConfirm={() => api.delete(`${BASE}/programs/${deleting!.id}`).then(refresh)} />
      <ConfirmDialog
        open={!!slugEdit}
        onOpenChange={(o) => !o && setSlugEdit(null)}
        title="Change the link"
        description="The old link stops working straight away."
        confirmLabel="Change"
        onConfirm={() => link.mutateAsync({ p: slugEdit!.p, slug: slugEdit!.slug })}
      >
        <Input value={slugEdit?.slug ?? ""} onChange={(e) => slugEdit && setSlugEdit({ ...slugEdit, slug: e.target.value.toLowerCase() })} className="font-mono" />
      </ConfirmDialog>
    </>
  );
}

function GroupSelect({ label, value, onChange, groups, hint, optional }: { label: string; value: number | null; onChange: (v: number | null) => void; groups: Ref[]; hint?: string; optional?: boolean }) {
  return (
    <Field label={label} hint={hint} required={!optional}>
      <Select value={value ?? ""} onChange={(e) => onChange(e.target.value ? Number(e.target.value) : null)}>
        <option value="">{optional ? "None" : "Choose…"}</option>
        {groups.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
      </Select>
    </Field>
  );
}

function Chips<T extends { id: number; name: string }>({ all, value, onChange }: { all: T[]; value: number[]; onChange: (v: number[]) => void }) {
  return (
    <div className="flex flex-wrap gap-2">
      {all.map((g) => {
        const on = value.includes(g.id);
        return (
          <button key={g.id} type="button" aria-pressed={on} onClick={() => onChange(on ? value.filter((x) => x !== g.id) : [...value, g.id])}
            className={`border px-3 py-1.5 text-sm transition-colors ${on ? "border-accent bg-accent-soft text-text" : "border-border text-muted hover:border-accent/60"}`}>
            {g.name}
          </button>
        );
      })}
    </div>
  );
}

function CoalitionPicker({ alliances, corporations, onChange }: { alliances: Entity[]; corporations: Entity[]; onChange: (a: Entity[], c: Entity[]) => void }) {
  const [q, setQ] = useState("");
  const { data: hits = [] } = useQuery({
    queryKey: ["sigs", "entities", q],
    queryFn: () => api.get<(Entity & { kind: "alliance" | "corporation" })[]>(`${BASE}/entities?q=${encodeURIComponent(q)}`),
    enabled: q.trim().length >= 2,
  });
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-1.5">
        {alliances.map((a) => <Badge key={`a${a.id}`} tone="accent">{a.name} <button type="button" onClick={() => onChange(alliances.filter((x) => x.id !== a.id), corporations)} aria-label={`Remove ${a.name}`}><X className="size-3" /></button></Badge>)}
        {corporations.map((c) => <Badge key={`c${c.id}`}>{c.name} <button type="button" onClick={() => onChange(alliances, corporations.filter((x) => x.id !== c.id))} aria-label={`Remove ${c.name}`}><X className="size-3" /></button></Badge>)}
        {alliances.length + corporations.length === 0 && <span className="text-sm text-subtle">Nobody yet: add the coalition's alliances (or only ours, for an alliance-only SIG).</span>}
      </div>
      <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Find an alliance or corporation the site knows" />
      {hits.length > 0 && (
        <ul className="max-h-48 divide-y divide-border overflow-auto border border-border">
          {hits.map((h) => (
            <li key={`${h.kind}${h.id}`}>
              <button type="button" className="w-full px-3 py-1.5 text-left text-sm hover:bg-hover" onClick={() => {
                if (h.kind === "alliance" && !alliances.some((a) => a.id === h.id)) onChange([...alliances, h], corporations);
                if (h.kind === "corporation" && !corporations.some((c) => c.id === h.id)) onChange(alliances, [...corporations, h]);
                setQ("");
              }}>
                {h.name} <span className="text-xs text-muted">[{h.ticker}] · {h.kind}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function NumberField({ label, value, onChange, hint, min = 0 }: { label: string; value: number; onChange: (v: number) => void; hint?: string; min?: number }) {
  return (
    <Field label={label} hint={hint}>
      <Input type="number" min={min} value={value} onChange={(e) => onChange(Math.max(min, Number(e.target.value) || 0))} />
    </Field>
  );
}

function ProgramEditor({ draft, setDraft, data, saving, onSave }: { draft: Draft; setDraft: (d: Draft | null) => void; data: ProgramsData; saving: boolean; onSave: () => void }) {
  const set = (patch: Partial<Draft>) => setDraft({ ...draft, ...patch });
  const setQ = (i: number, patch: Partial<Draft["questions"][number]>) => set({ questions: draft.questions.map((q, n) => (n === i ? { ...q, ...patch } : q)) });
  const move = (i: number, by: number) => {
    const qs = [...draft.questions];
    const [q] = qs.splice(i, 1);
    qs.splice(i + by, 0, q!);
    set({ questions: qs });
  };
  const section = "space-y-4 border-t border-border pt-5";
  return (
    <Dialog
      open
      onOpenChange={(o) => !o && setDraft(null)}
      size="xl"
      title={draft.id ? `Edit ${draft.name}` : "New program"}
      footer={<><Button variant="ghost" onClick={() => setDraft(null)}>Cancel</Button><Button variant="primary" loading={saving} onClick={onSave}>Save program</Button></>}
    >
      <div className="space-y-6">
        <div className="grid gap-4 md:grid-cols-2">
          <Field label="Name" required><Input value={draft.name} onChange={(e) => set({ name: e.target.value })} placeholder="Black Ops SIG" /></Field>
          <Field label="Link name" required hint={`/public/p/sigs/${draft.slug || "…"}`}>
            <Input value={draft.slug} onChange={(e) => set({ slug: e.target.value.toLowerCase() })} placeholder="blops" className="font-mono" />
          </Field>
        </div>
        <Field label="Description (Markdown)" hint="On the SIG's public page and above its questions.">
          <Textarea rows={4} value={draft.description} onChange={(e) => set({ description: e.target.value })} />
        </Field>
        <div className="flex flex-wrap gap-6 text-sm">
          <label className="inline-flex items-center gap-2"><Switch checked={draft.open} onCheckedChange={(open) => set({ open })} /> Taking requests</label>
          <label className="inline-flex items-center gap-2"><Switch checked={draft.link_enabled} onCheckedChange={(link_enabled) => set({ link_enabled })} /> Link on</label>
          <label className="inline-flex items-center gap-2"><Switch checked={draft.invite_only} onCheckedChange={(invite_only) => set({ invite_only })} /> Invite only (vetters open requests)</label>
        </div>

        <div className={section}>
          <div className="text-[13px] font-medium">Stage groups</div>
          <p className="text-xs text-muted">Map these groups to Discord roles under Discord → Server setup; moving between them changes the roles at once.</p>
          <div className="grid gap-4 md:grid-cols-3">
            <GroupSelect label="Candidate" value={draft.candidate_group} onChange={(candidate_group) => set({ candidate_group })} groups={data.groups} hint="While their request is open" />
            <GroupSelect label="Probation" optional value={draft.probation_group} onChange={(probation_group) => set({ probation_group })} groups={data.groups} hint="Optional, before Vetted" />
            <GroupSelect label="Vetted" value={draft.vetted_group} onChange={(vetted_group) => set({ vetted_group })} groups={data.groups} hint="Once approved" />
          </div>
          {draft.probation_group && <NumberField label="Days on probation" value={draft.probation_days} onChange={(probation_days) => set({ probation_days })} />}
        </div>

        <div className={section}>
          <div className="text-[13px] font-medium">Vetting</div>
          <div className="grid gap-4 md:grid-cols-3">
            <GroupSelect label="Vetter group" value={draft.vetter_group} onChange={(vetter_group) => set({ vetter_group })} groups={data.groups} hint="Its members with the Vet permission" />
            <NumberField label="Approvals needed" min={1} value={draft.approvals_needed} onChange={(approvals_needed) => set({ approvals_needed })} />
            <label className="inline-flex items-center gap-2 self-end pb-2 text-sm"><Switch checked={draft.veto} onCheckedChange={(veto) => set({ veto })} /> One “reject” rejects</label>
          </div>
          <div className="grid gap-4 md:grid-cols-3">
            <label className="inline-flex items-center gap-2 self-end pb-2 text-sm"><Switch checked={draft.vouches_allowed} onCheckedChange={(vouches_allowed) => set({ vouches_allowed })} /> Vetted members can vouch</label>
            {draft.vouches_allowed && <NumberField label="Vouches needed" value={draft.vouches_required} onChange={(vouches_required) => set({ vouches_required })} />}
          </div>
          <div className="grid gap-4 md:grid-cols-3">
            <NumberField label="Re-vet every (days)" value={draft.revet_days} onChange={(revet_days) => set({ revet_days })} hint="0: never" />
            {draft.revet_days > 0 && <NumberField label="Re-vet grace (days)" min={1} value={draft.revet_grace_days} onChange={(revet_grace_days) => set({ revet_grace_days })} hint="Not approved by then: they lose Vetted" />}
          </div>
        </div>

        <div className={section}>
          <div className="text-[13px] font-medium">Who may ask: the coalition</div>
          <p className="text-xs text-muted">Their main character's alliance or corporation must be on the list (or they're in one of the states or groups). Leaving takes them out of the program automatically.</p>
          <CoalitionPicker alliances={draft.allowed_alliances} corporations={draft.allowed_corporations} onChange={(allowed_alliances, allowed_corporations) => set({ allowed_alliances, allowed_corporations })} />
          <Field label="Or in one of these states"><Chips all={data.states} value={draft.allowed_states} onChange={(allowed_states) => set({ allowed_states })} /></Field>
          <Field label="Or in one of these groups"><Chips all={data.groups} value={draft.allowed_groups} onChange={(allowed_groups) => set({ allowed_groups })} /></Field>
          <NumberField label="Safety brake (%)" value={draft.brake_percent} onChange={(brake_percent) => set({ brake_percent: Math.min(100, brake_percent) })}
            hint="If one check would take out more than this share of the program (and at least 5 people), nobody goes until a manager confirms. 0: off." />
        </div>

        <div className={section}>
          <div className="text-[13px] font-medium">Requirements to ask</div>
          <RequirementsEditor value={draft.requirements as RuleSet} onChange={(requirements) => set({ requirements })} />
          <label className="inline-flex items-center gap-2 text-sm"><Switch checked={draft.show_requirements_public} onCheckedChange={(show_requirements_public) => set({ show_requirements_public })} /> Show the requirements on the public page</label>
          <Field label="ESI scopes the SIG asks for" hint="One per line; shown to candidates before they ask.">
            <Textarea rows={2} className="font-mono text-xs" value={draft.esi_scopes.join("\n")} onChange={(e) => set({ esi_scopes: e.target.value.split("\n") })} />
          </Field>
        </div>

        <div className={section}>
          <div className="text-[13px] font-medium">Questions</div>
          {draft.questions.map((q, i) => (
            <div key={i} className="space-y-3 border border-border bg-surface-2/40 p-3">
              <div className="flex gap-2">
                <Input value={q.label} onChange={(e) => setQ(i, { label: e.target.value })} placeholder="Question" className="flex-1" aria-label={`Question ${i + 1}`} />
                <Select value={q.kind} onChange={(e) => setQ(i, { kind: e.target.value as Kind })} options={KINDS} className="w-40" aria-label="Answer type" />
                <Button size="icon-sm" variant="ghost" disabled={i === 0} onClick={() => move(i, -1)} aria-label="Move up"><Up /></Button>
                <Button size="icon-sm" variant="ghost" disabled={i === draft.questions.length - 1} onClick={() => move(i, 1)} aria-label="Move down"><Down /></Button>
                <Button size="icon-sm" variant="ghost" className="text-danger-fg" onClick={() => set({ questions: draft.questions.filter((_, n) => n !== i) })} aria-label="Remove question"><Trash /></Button>
              </div>
              <div className="grid gap-3 md:grid-cols-[1fr_auto]">
                <Input value={q.help} onChange={(e) => setQ(i, { help: e.target.value })} placeholder="Hint (optional)" className="text-xs" />
                <label className="inline-flex items-center gap-2 text-xs text-muted"><Switch checked={q.required} onCheckedChange={(required) => setQ(i, { required })} /> Required</label>
              </div>
              {q.kind === "choice" && (
                <Textarea rows={3} value={q.choicesText ?? q.choices.join("\n")} onChange={(e) => setQ(i, { choicesText: e.target.value })} placeholder="One choice per line" className="font-mono text-xs" />
              )}
            </div>
          ))}
          <Button onClick={() => set({ questions: [...draft.questions, { id: "", label: "", help: "", kind: "text", choices: [], required: false }] })}><Plus /> Add question</Button>
        </div>
      </div>
    </Dialog>
  );
}
