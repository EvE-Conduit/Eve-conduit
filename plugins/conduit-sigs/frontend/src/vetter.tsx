// The vetters' side: the queue of their programs only, and one request with its checks panel, votes and vouches.
import {
  api, Avatar, Badge, Button, Card, CardBody, CardHeader, date, Dialog, EmptyState, Field, num, PageHeader, SearchInput, Segmented,
  Select, Skeleton, Table, Td, Textarea, Th, THead, timeAgo, toast, Tr,
} from "@conduit/sdk";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type ReactNode, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";

import { CandidateRequest } from "./candidate";
import { Alert as AlertIcon, Back, Check, External, Flag, Plus, Refresh, Shield, Users, X } from "./icons";
import { Answer, Checklist, Conversation, endReason, StatusBadge } from "./shared";
import { BASE, type Checks, type Choice, HOME, type RequestInfo, type UserRef } from "./types";

interface Queue {
  items: RequestInfo[];
  counts: Record<string, number>;
  programs: { id: number; name: string; slug: string; invite_only: boolean }[];
  flags: { program: { id: number; name: string }; user: UserRef; failing: string[]; flagged_at: string | null; stage: string }[];
}

const FILTERS = [
  { value: "todo", label: "Needs my vote" },
  { value: "open", label: "Open" },
  { value: "approved", label: "Approved" },
  { value: "rejected", label: "Not approved" },
  { value: "withdrawn", label: "Withdrawn" },
  { value: "expired", label: "Ended" },
];

export function QueuePage() {
  const navigate = useNavigate();
  const [status, setStatus] = useState("todo");
  const [program, setProgram] = useState("");
  const [q, setQ] = useState("");
  const [search, setSearch] = useState("");
  const [inviting, setInviting] = useState(false);
  useEffect(() => {
    const t = setTimeout(() => setSearch(q.trim()), 300);
    return () => clearTimeout(t);
  }, [q]);
  const { data, isLoading, error } = useQuery({
    queryKey: ["sigs", "queue", status, program, search],
    queryFn: () => api.get<Queue>(`${BASE}/queue?status=${status}&q=${encodeURIComponent(search)}${program ? `&program=${program}` : ""}`),
    refetchInterval: 60_000,
    retry: false,
  });
  if (error) return <EmptyState icon={<Users />} title="You don't vet any SIG" description="Vetters are the members of a program's vetter group who hold the Vet permission." />;
  return (
    <>
      <PageHeader
        eyebrow="SIGs"
        title="Vetting queue"
        icon={<Users />}
        description="Requests in the programs you vet. Open one to see the checks, vote and talk to the candidate."
        actions={data && data.programs.length > 0 ? <Button onClick={() => setInviting(true)}><Plus /> Open a request for someone</Button> : undefined}
      />
      {data && data.flags.length > 0 && (
        <Card className="mb-6">
          <CardHeader title={<span className="inline-flex items-center gap-2"><Flag /> No longer meet the requirements</span>} description="Flagged by the daily check. Nobody is removed for this: look at them and decide." />
          <ul className="divide-y divide-border">
            {data.flags.map((f) => (
              <li key={`${f.program.id}-${f.user.id}`} className="flex items-start gap-3 px-card py-3 text-sm">
                <Avatar src={f.user.portrait} name={f.user.name} size="sm" />
                <div className="flex-1">
                  <div className="font-medium">{f.user.name} <span className="text-xs text-muted">· {f.program.name}</span></div>
                  <ul className="mt-1 list-disc pl-5 text-xs text-muted">{f.failing.map((t) => <li key={t}>{t}</li>)}</ul>
                </div>
              </li>
            ))}
          </ul>
        </Card>
      )}
      <Card>
        <div className="flex flex-wrap items-center gap-3 border-b border-border px-card py-3">
          <div className="flex flex-wrap gap-1">
            {FILTERS.map((f) => (
              <button
                key={f.value}
                type="button"
                onClick={() => setStatus(f.value)}
                className={`inline-flex items-center gap-2 px-3 py-1.5 text-sm transition-colors ${status === f.value ? "bg-accent-soft text-text" : "text-muted hover:bg-hover hover:text-text"}`}
              >
                {f.label}
                {data && <span className="font-mono text-[11px] text-subtle">{data.counts[f.value] ?? 0}</span>}
              </button>
            ))}
          </div>
          {data && data.programs.length > 1 && (
            <Select value={program} onChange={(e) => setProgram(e.target.value)} className="w-48" aria-label="Program">
              <option value="">Every program</option>
              {data.programs.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </Select>
          )}
          <SearchInput value={q} onChange={(e) => setQ(e.target.value)} placeholder="Find a pilot" className="ml-auto w-56" aria-label="Search requests" />
        </div>
        {isLoading || !data ? (
          <div className="p-card"><Skeleton className="h-40" /></div>
        ) : data.items.length === 0 ? (
          <EmptyState icon={<Users />} title="Nothing here" description={status === "todo" ? "You've voted on every open request." : undefined} />
        ) : (
          <Table>
            <THead>
              <tr>
                <Th>Candidate</Th>
                <Th>Program</Th>
                <Th>Status</Th>
                <Th>Votes</Th>
                <Th align="right">Asked</Th>
              </tr>
            </THead>
            <tbody>
              {data.items.map((r) => (
                <Tr key={r.id} interactive onClick={() => navigate(`${HOME}/requests/${r.id}`)}>
                  <Td>
                    <div className="flex items-center gap-3">
                      <Avatar src={r.user!.portrait} name={r.user!.name} size="sm" />
                      <span className="font-medium">{r.user!.name}</span>
                      {r.kind === "revet" && <Badge>re-vet</Badge>}
                    </div>
                  </Td>
                  <Td className="text-muted">{r.program.name}</Td>
                  <Td><StatusBadge status={r.status} /></Td>
                  <Td className="font-mono text-xs">
                    <span className="text-success-fg">{r.tally!.approve}</span>/{r.tally!.approvals_needed}
                    {r.tally!.reject > 0 && <span className="ml-2 text-danger-fg">{r.tally!.reject} no</span>}
                    {r.my_vote && <span className="ml-2 text-subtle">you: {r.my_vote}</span>}
                  </Td>
                  <Td align="right" className="text-xs text-muted">{timeAgo(r.created_at)}</Td>
                </Tr>
              ))}
            </tbody>
          </Table>
        )}
      </Card>
      {inviting && data && <InviteDialog programs={data.programs} onClose={() => setInviting(false)} />}
    </>
  );
}

function InviteDialog({ programs, onClose }: { programs: Queue["programs"]; onClose: () => void }) {
  const navigate = useNavigate();
  const [program, setProgram] = useState(String(programs[0]?.id ?? ""));
  const [q, setQ] = useState("");
  const { data: people = [] } = useQuery({
    queryKey: ["sigs", "people", program, q],
    queryFn: () => api.get<(UserRef & { corporation: string | null; alliance: string | null })[]>(`${BASE}/programs/${program}/people?q=${encodeURIComponent(q)}`),
    enabled: !!program && q.trim().length >= 3,
  });
  const invite = useMutation({
    mutationFn: (userId: number) => api.post<RequestInfo>(`${BASE}/programs/${program}/invite`, { user_id: userId }),
    onSuccess: (r) => {
      toast.success("Request opened; they've been told");
      onClose();
      navigate(`${HOME}/requests/${r.id}`);
    },
    onError: (e: Error) => toast.error(e.message),
  });
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()} title="Open a request for someone" description="For invite-only programs, or to start vetting someone you have in mind. They're told, and can answer the questions on their request.">
      <div className="space-y-4">
        <Field label="Program">
          <Select value={program} onChange={(e) => setProgram(e.target.value)}>
            {programs.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </Select>
        </Field>
        <Field label="Pilot" hint="Their main character's name, at least three letters. They must have signed in here once.">
          <SearchInput value={q} onChange={(e) => setQ(e.target.value)} placeholder="Character name" />
        </Field>
        <ul className="divide-y divide-border border border-border">
          {people.map((u) => (
            <li key={u.id} className="flex items-center gap-3 px-3 py-2 text-sm">
              <Avatar src={u.portrait} name={u.name} size="sm" />
              <span className="flex-1">{u.name}<span className="block text-xs text-muted">{[u.corporation, u.alliance].filter(Boolean).join(" · ")}</span></span>
              <Button size="sm" loading={invite.isPending} onClick={() => invite.mutate(u.id)}>Open request</Button>
            </li>
          ))}
          {q.trim().length >= 3 && people.length === 0 && <li className="px-3 py-2 text-sm text-muted">Nobody found.</li>}
        </ul>
      </div>
    </Dialog>
  );
}

/** /p/sigs/requests/:id: the candidate's own view, or the vetter's. The server decides which it sends. */
export function RequestPage() {
  const { id } = useParams();
  const qc = useQueryClient();
  const key = ["sigs", "request", id];
  const { data, isLoading, error } = useQuery({ queryKey: key, queryFn: () => api.get<RequestInfo>(`${BASE}/requests/${id}`), retry: false });
  const set = (d: RequestInfo) => {
    qc.setQueryData(key, d);
    qc.invalidateQueries({ queryKey: ["sigs", "queue"] });
    qc.invalidateQueries({ queryKey: ["sigs", "me"] });
  };
  if (error) return <EmptyState icon={<Shield />} title="Request not found" action={<Link to={HOME}><Button>Back</Button></Link>} />;
  if (isLoading || !data) return <Skeleton className="h-96" />;
  return data.user ? <VetterRequest data={data} onChange={set} /> : <CandidateRequest data={data} onChange={set} />;
}

function ChecksPanel({ data, onChange }: { data: RequestInfo; onChange: (d: RequestInfo) => void }) {
  const c: Checks = data.checks ?? {};
  const [evidence, setEvidence] = useState<{ items: { character: string; entry: string; kind: string; severity: string; reason: string | null }[] } | null>(null);
  const rerun = useMutation({ mutationFn: () => api.post<RequestInfo>(`${BASE}/requests/${data.id}/checks`), onSuccess: onChange, onError: (e: Error) => toast.error(e.message) });
  const open = ["open", "checks", "voting"].includes(data.status);
  const row = (label: string, value: ReactNode, tone?: "ok" | "bad" | "muted") => (
    <div className="flex items-start justify-between gap-3 py-1.5 text-sm">
      <span className="text-muted">{label}</span>
      <span className={tone === "bad" ? "text-danger-fg" : tone === "ok" ? "text-success-fg" : tone === "muted" ? "text-subtle" : ""}>{value}</span>
    </div>
  );
  return (
    <Card>
      <CardHeader
        title="Checks"
        description={`They only report; they never decide.${data.checks_at ? ` Run ${timeAgo(data.checks_at)}.` : ""}`}
        actions={open ? <Button size="sm" variant="ghost" loading={rerun.isPending} onClick={() => rerun.mutate()}>{!rerun.isPending && <Refresh />} Run again</Button> : undefined}
      />
      <CardBody className="divide-y divide-border">
        {c.blacklist?.available
          ? row("Blacklist (characters, corps, alliances)",
              c.blacklist.matches ? (
                <button type="button" className="underline" onClick={() => api.get<typeof evidence>(`${BASE}/requests/${data.id}/checks/blacklist`).then(setEvidence, (e: Error) => toast.error(e.message))}>
                  {c.blacklist.matches} match{c.blacklist.matches === 1 ? "" : "es"}{c.blacklist.banned ? `, ${c.blacklist.banned} banned` : ""} · open
                </button>
              ) : "No matches",
              c.blacklist.matches ? "bad" : "ok")
          : row("Blacklist", "Plugin off", "muted")}
        {c.spycheck?.available
          ? row("Spy Check", c.spycheck.scanned ? (c.spycheck.findings ? `${c.spycheck.findings} finding${c.spycheck.findings === 1 ? "" : "s"}` : "No findings") : "Not scanned (not a member here)",
              !c.spycheck.scanned ? "muted" : c.spycheck.findings ? "bad" : "ok")
          : row("Spy Check", "Plugin off", "muted")}
        {c.account && (
          <>
            {row("Characters", num(c.account.characters))}
            {row("Oldest character", c.account.oldest_days != null ? `${(c.account.oldest_days / 365.25).toFixed(1)} years` : "Unknown")}
            {row("Total skill points", c.account.total_sp != null ? `${(c.account.total_sp / 1e6).toFixed(1)}M` : "Unknown")}
            {row("Logins", c.account.logins_broken.length ? `Broken: ${c.account.logins_broken.join(", ")}` : "All working", c.account.logins_broken.length ? "bad" : "ok")}
            {row("Corp changes, last 12 months", num(c.account.corp_changes_12m), c.account.corp_changes_12m >= 4 ? "bad" : undefined)}
          </>
        )}
        {c.discord?.available
          ? row("Discord", c.discord.linked ? (c.discord.on_server ? "Linked, on the server" : "Linked, not on the server") : "Not linked", c.discord.linked && c.discord.on_server ? "ok" : "bad")
          : row("Discord", "Plugin off", "muted")}
      </CardBody>
      <Dialog open={!!evidence} onOpenChange={(o) => !o && setEvidence(null)} title="Blacklist matches" description="Opening this was written to the audit log.">
        <ul className="space-y-2 text-sm">
          {evidence?.items.map((i, n) => (
            <li key={n} className="border border-border p-2">
              <span className="font-medium">{i.character}</span> matches {i.kind} <span className="font-medium">{i.entry}</span> <Badge tone={i.severity === "banned" ? "danger" : "warning"}>{i.severity}</Badge>
              {i.reason && <p className="mt-1 text-xs text-muted">{i.reason}</p>}
            </li>
          ))}
        </ul>
      </Dialog>
    </Card>
  );
}

function VetterRequest({ data, onChange }: { data: RequestInfo; onChange: (d: RequestInfo) => void }) {
  const [choice, setChoice] = useState<Choice>(data.my_vote ?? "approve");
  const [note, setNote] = useState(data.votes?.find((v) => v.mine)?.note ?? "");
  const vote = useMutation({
    mutationFn: () => api.post<RequestInfo>(`${BASE}/requests/${data.id}/vote`, { choice, note }),
    onSuccess: (d) => {
      onChange(d);
      toast.success(d.status === "approved" ? "Approved: they've been moved into the SIG" : d.status === "rejected" ? "Not approved: they've been told" : "Vote saved");
    },
    onError: (e: Error) => toast.error(e.message),
  });
  const open = ["open", "checks", "voting"].includes(data.status);
  const t = data.tally!;
  const user = data.user!;
  return (
    <>
      <Link to={`${HOME}/queue`} className="mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-text"><Back /> Vetting queue</Link>
      <PageHeader
        eyebrow={`${data.program.name}${data.kind === "revet" ? " · re-vet" : ""}${data.invited ? ` · opened by ${data.opened_by}` : ""}`}
        title={user.name}
        description={`Asked ${date(data.created_at)}${data.due_at ? ` · re-vet due by ${date(data.due_at)}` : ""}${data.end_reason ? ` · ended: ${endReason(data.end_reason)}` : ""}`}
        icon={user.portrait ? <img src={user.portrait} alt="" className="size-full object-cover" /> : <Users />}
        actions={<StatusBadge status={data.status} />}
      />
      <div className="grid gap-6 xl:grid-cols-[1fr_420px]">
        <div className="space-y-6">
          <Card>
            <CardHeader
              title="Votes"
              description={`${t.approve} of ${t.approvals_needed} approvals${t.vouches_required ? ` · ${t.vouches} of ${t.vouches_required} vouches` : ""}${t.veto ? " · one “reject” rejects" : ""}. Only vetters see votes and notes.`}
            />
            <CardBody className="space-y-4">
              {(data.votes ?? []).length === 0 ? <p className="text-sm text-muted">No votes yet.</p> : (
                <ul className="space-y-2">
                  {data.votes!.map((v) => (
                    <li key={v.voter_id} className="flex items-start gap-3 text-sm">
                      <Badge tone={v.choice === "approve" ? "success" : v.choice === "reject" ? "danger" : "neutral"}>{v.choice}</Badge>
                      <span className="flex-1"><span className="font-medium">{v.voter}</span>{v.note && <span className="block text-xs text-muted whitespace-pre-line">{v.note}</span>}</span>
                    </li>
                  ))}
                </ul>
              )}
              {open && (data.vote_refusal ? (
                <p className="text-sm text-muted">{data.vote_refusal}</p>
              ) : (
                <div className="space-y-2 border-t border-border pt-4">
                  <Segmented<Choice>
                    value={choice}
                    onChange={setChoice}
                    options={[{ value: "approve", label: "Approve" }, { value: "reject", label: "Reject" }, { value: "abstain", label: "Abstain" }]}
                    aria-label="Your vote"
                  />
                  <Textarea rows={2} value={note} onChange={(e) => setNote(e.target.value)} placeholder="A private note for the other vetters (optional)" />
                  <Button variant={choice === "reject" ? "solidDanger" : "primary"} loading={vote.isPending} onClick={() => vote.mutate()}>
                    {!vote.isPending && (choice === "reject" ? <X /> : <Check />)} {data.my_vote ? "Change my vote" : "Vote"}
                  </Button>
                </div>
              ))}
            </CardBody>
          </Card>
          <Card>
            <CardHeader title="Answers" />
            <CardBody className="space-y-5 text-sm">
              {(data.questions ?? []).length === 0 && <p className="text-muted">This program has no questions.</p>}
              {(data.questions ?? []).map((q) => (
                <div key={q.id}>
                  <div className="text-xs font-medium uppercase tracking-wider text-subtle">{q.label}</div>
                  <div className="mt-1"><Answer value={q.answer} /></div>
                </div>
              ))}
            </CardBody>
          </Card>
          <Card>
            <CardHeader title="Notes and messages" description="Internal notes stay with the vetters. Messages reach the candidate signed “Vetters”, never with your name." />
            <CardBody>
              <Conversation messages={data.messages ?? []} vetter onSend={(text, internal) => api.post<RequestInfo>(`${BASE}/requests/${data.id}/messages`, { text, internal }).then(onChange)} />
            </CardBody>
          </Card>
        </div>
        <div className="space-y-6">
          {data.took_part === false ? (
            <Card>
              <CardHeader title="Waiting for them to take part" description={user.corporation ? `Main character in ${user.corporation}.` : undefined} />
              <CardBody className="text-sm text-muted">
                They were invited and haven't answered or written yet. Their characters, the checks and the requirements show
                once they do, and only then are they put in the Candidate group and can the request be voted on.
              </CardBody>
            </Card>
          ) : <ChecksPanel data={data} onChange={onChange} />}
          {(data.requirements ?? []).length > 0 && (
            <Card>
              <CardHeader title="Requirements" description="Checked now, against their synced data." />
              <CardBody><Checklist items={data.requirements!} /></CardBody>
            </Card>
          )}
          {(data.vouches ?? []).length > 0 && (
            <Card>
              <CardHeader title={`Vouches · ${data.vouches!.length}`} />
              <ul className="divide-y divide-border">
                {data.vouches!.map((v, i) => (
                  <li key={i} className="px-card py-2.5 text-sm"><span className="font-medium">{v.voucher}</span>{v.note && <span className="block text-xs text-muted">{v.note}</span>}</li>
                ))}
              </ul>
            </Card>
          )}
          {data.took_part !== false && <Card>
            <CardHeader title={open ? `Characters · ${data.characters?.length ?? 0}` : "Characters"} description={open ? "Their character sheets are open to this program's vetters while the request is open." : undefined} />
            {open ? (
              <ul className="divide-y divide-border">
                {(data.characters ?? []).map((c) => (
                  <li key={c.id} className="flex items-center gap-3 px-card py-2.5">
                    <Avatar src={c.portrait} name={c.name} size="sm" />
                    <div className="min-w-0 flex-1 text-sm">
                      <span className="font-medium">{c.name}</span> {c.main && <Badge tone="accent">main</Badge>} {!c.login_ok && <Badge tone="warning">login expired</Badge>}
                      <div className="truncate text-xs text-muted">{[c.corporation, c.alliance].filter(Boolean).join(" · ") || "No corporation"}{c.total_sp != null && ` · ${(c.total_sp / 1e6).toFixed(1)}M SP`}</div>
                    </div>
                    <Link to={`/characters/${c.id}`} target="_blank" className="text-subtle hover:text-text" aria-label={`Open ${c.name}'s character sheet`}><External /></Link>
                  </li>
                ))}
              </ul>
            ) : (
              <CardBody className="text-sm text-muted">Shown only while the request is open, like their character sheets.</CardBody>
            )}
          </Card>}
          {(data.history ?? []).length > 0 && (
            <Card>
              <CardHeader title="Earlier requests" description="And why they ended." />
              <ul className="divide-y divide-border">
                {data.history!.map((h) => (
                  <li key={h.id}>
                    <Link to={`${HOME}/requests/${h.id}`} className="flex items-center justify-between gap-3 px-card py-2.5 text-sm hover:bg-hover">
                      <span>{date(h.created_at)}{h.end_reason && <span className="ml-2 inline-flex items-center gap-1 text-xs text-warning-fg"><AlertIcon className="size-3" /> {endReason(h.end_reason)}</span>}</span>
                      <StatusBadge status={h.status} />
                    </Link>
                  </li>
                ))}
              </ul>
            </Card>
          )}
        </div>
      </div>
    </>
  );
}
