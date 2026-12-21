// The candidate's side: a SIG's join page (from its link), their requests, and vouching for others.
import {
  Alert, api, Avatar, Badge, Button, Card, CardBody, CardHeader, ConfirmDialog, date, EmptyState, PageHeader, Skeleton, Textarea, toast,
} from "@conduit/sdk";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useParams } from "react-router";

import { Eye, Hand, Send, Shield, Users, X } from "./icons";
import { Markdown } from "./markdown";
import { Answer, Checklist, Conversation, endReason, QuestionField, StatusBadge } from "./shared";
import { BASE, HOME, type JoinState, type MembershipInfo, type RequestInfo, type UserRef } from "./types";

interface Me {
  requests: RequestInfo[];
  memberships: MembershipInfo[];
  vets: { id: number; name: string }[];
  is_vetter: boolean;
  vouchable: { id: number; program: string; user: UserRef; vouched: boolean }[];
}

/** Their SIGs and requests. Each SIG is joined from its own link, so there's no list of programs to pick from. */
export function HomePage() {
  const { data, isLoading } = useQuery({ queryKey: ["sigs", "me"], queryFn: () => api.get<Me>(`${BASE}/me`) });
  if (isLoading || !data) return <Skeleton className="h-64" />;
  const active = data.memberships.filter((m) => m.stage !== "ended");
  const openReqs = data.requests.filter((r) => ["open", "checks", "voting"].includes(r.status));
  const single = active.length === 1 ? active[0]!.program.name : null;
  return (
    <>
      <PageHeader
        eyebrow="SIGs"
        title={single ?? "Your SIGs"}
        icon={<Shield />}
        description="Special interest groups you're in or have asked to join. Each SIG has its own link to ask from."
        actions={data.is_vetter ? <Link to={`${HOME}/queue`}><Button variant="primary"><Users /> Vetting queue</Button></Link> : undefined}
      />
      <div className="grid gap-6 xl:grid-cols-2">
        <Card>
          <CardHeader title="Your SIGs" />
          {active.length === 0 ? (
            <CardBody className="text-sm text-muted">You aren't in a SIG yet. Ask a SIG for its link to request access.</CardBody>
          ) : (
            <ul className="divide-y divide-border">
              {active.map((m) => (
                <li key={m.program.id} className="flex items-center justify-between gap-3 px-card py-3 text-sm">
                  <span className="font-medium">{m.program.name}</span>
                  <span className="text-xs text-muted">
                    {m.stage === "probation" ? `On probation until ${date(m.probation_until!)}` : `Vetted since ${date(m.since)}`}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card>
          <CardHeader title="Your requests" />
          {data.requests.length === 0 ? (
            <CardBody className="text-sm text-muted">No requests yet.</CardBody>
          ) : (
            <ul className="divide-y divide-border">
              {data.requests.map((r) => (
                <li key={r.id}>
                  <Link to={`${HOME}/requests/${r.id}`} className="flex items-center justify-between gap-3 px-card py-3 text-sm hover:bg-hover">
                    <span>
                      {r.program.name}
                      {r.kind === "revet" && <span className="ml-2 text-xs text-muted">re-vet</span>}
                    </span>
                    <span className="flex items-center gap-3 text-xs text-muted">{date(r.created_at)} <StatusBadge status={r.status} /></span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>
        {data.vouchable.length > 0 && <Vouching items={data.vouchable} />}
      </div>
      {openReqs.some((r) => r.kind === "revet") && (
        <Alert tone="info" title="Time to be vetted again" className="mt-6">The vetters are looking at your account again. Nothing to do unless they write to you.</Alert>
      )}
    </>
  );
}

function Vouching({ items }: { items: Me["vouchable"] }) {
  const qc = useQueryClient();
  const [target, setTarget] = useState<Me["vouchable"][number] | null>(null);
  const [note, setNote] = useState("");
  const vouch = useMutation({
    mutationFn: () => api.post(`${BASE}/requests/${target!.id}/vouch`, { note }),
    onSuccess: () => {
      toast.success(`You vouched for ${target!.user.name}. Only the vetters see it.`);
      setTarget(null);
      setNote("");
      qc.invalidateQueries({ queryKey: ["sigs", "me"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });
  return (
    <Card>
      <CardHeader title="Vouch for someone" description="People asking to join your SIGs. Vouch only for pilots you know; only the vetters see it." />
      <ul className="divide-y divide-border">
        {items.map((v) => (
          <li key={v.id} className="flex items-center gap-3 px-card py-3 text-sm">
            <Avatar src={v.user.portrait} name={v.user.name} size="sm" />
            <span className="flex-1">
              <span className="font-medium">{v.user.name}</span>
              <span className="block text-xs text-muted">{v.program}</span>
            </span>
            {v.vouched ? <Badge tone="success">Vouched</Badge> : <Button size="sm" onClick={() => setTarget(v)}><Hand /> Vouch</Button>}
          </li>
        ))}
      </ul>
      <ConfirmDialog
        open={!!target}
        onOpenChange={(o) => !o && setTarget(null)}
        title={`Vouch for ${target?.user.name}?`}
        confirmLabel="Vouch"
        onConfirm={() => vouch.mutateAsync()}
      >
        <Textarea rows={3} value={note} onChange={(e) => setNote(e.target.value)} placeholder="How do you know them? (for the vetters)" />
      </ConfirmDialog>
    </Card>
  );
}

/** /p/sigs/join/:slug, where a SIG's public link sends people after they sign in. One program only. */
export function JoinPage() {
  const { slug } = useParams();
  const qc = useQueryClient();
  const key = ["sigs", "join", slug];
  const { data, isLoading, error } = useQuery({ queryKey: key, queryFn: () => api.get<JoinState>(`${BASE}/join/${slug}`), retry: false });
  const [values, setValues] = useState<Record<string, string | boolean | null>>({});
  const send = useMutation({
    mutationFn: () => api.post<RequestInfo>(`${BASE}/join/${slug}`, { answers: values }),
    onSuccess: () => {
      toast.success("Request sent. The vetters have been told.");
      qc.invalidateQueries({ queryKey: key });
      qc.invalidateQueries({ queryKey: ["sigs", "me"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  if (error) return <EmptyState icon={<Shield />} title="This SIG isn't taking requests" description="The link may be old, or switched off. Ask the SIG for its current link." />;
  if (isLoading || !data) return <Skeleton className="h-96" />;
  const p = data.program;
  return (
    <>
      <PageHeader eyebrow={`SIG · run for the coalition, not recruitment into ${p.site}`} title={p.name} icon={<Shield />} />
      <div className="grid gap-6 xl:grid-cols-[1fr_380px]">
        <div className="space-y-6">
          {p.description && (
            <Card>
              <CardBody><Markdown text={p.description} linkBase={HOME} /></CardBody>
            </Card>
          )}
          {data.state === "member" && (
            <Alert tone="success" title="You're in">
              {data.membership!.stage === "probation"
                ? `You're on probation until ${date(data.membership!.probation_until!)}, then fully vetted.`
                : `You've been vetted for ${p.name} since ${date(data.membership!.since)}.`}
              {data.discord_servers?.map((srv) => (
                <div key={srv.id} className="mt-3 flex flex-wrap items-center gap-2">
                  {srv.joined ? (
                    <a href={srv.url} target="_blank" rel="noreferrer"><Button size="sm">Open {srv.name} on Discord</Button></a>
                  ) : (
                    <Link to={srv.join_page}><Button size="sm" variant="primary">Join the SIG server ({srv.name})</Button></Link>
                  )}
                  {!srv.joined && !srv.linked && <span className="text-xs text-muted">Link your Discord account first; the Discord page walks you through it.</span>}
                </div>
              ))}
            </Alert>
          )}
          {data.state === "requested" && (
            <Card>
              <CardHeader title="Your request" actions={<StatusBadge status={data.request!.status} />} />
              <CardBody className="space-y-3 text-sm">
                <p>Sent {date(data.request!.created_at)}. The vetters are looking at it.</p>
                <Link to={`${HOME}/requests/${data.request!.id}`}><Button>Open your request</Button></Link>
              </CardBody>
            </Card>
          )}
          {data.state === "not_eligible" && <Alert tone="warning" title="You can't ask to join">{data.reason}</Alert>}
          {data.state === "form" && (
            <Card>
              <CardHeader title="Ask to join" />
              <CardBody className="space-y-5">
                {!data.requirements_met && <Alert tone="warning" title="Not yet">You can send this once you meet every requirement listed on the right.</Alert>}
                {p.questions.map((q) => (
                  <QuestionField key={q.id} q={q} value={values[q.id]} onChange={(v) => setValues({ ...values, [q.id]: v })} />
                ))}
                <Alert tone="info" title="What the vetters can see">
                  <span className="flex items-start gap-2">
                    <Eye className="mt-0.5 size-4 shrink-0" />
                    <span>
                      While your request is open, this SIG's vetters can open the character sheets of every character on your
                      account (skills, assets, wallet and the rest your logins allow). It stops when the request is decided.
                      {p.esi_scopes.length > 0 && <> The SIG asks your characters to have granted: <span className="font-mono text-xs">{p.esi_scopes.join(", ")}</span>.</>}
                    </span>
                  </span>
                </Alert>
                <Button variant="primary" loading={send.isPending} disabled={!data.requirements_met} onClick={() => send.mutate()}>
                  {!send.isPending && <Send />} Send request
                </Button>
              </CardBody>
            </Card>
          )}
        </div>
        <div className="space-y-6">
          {data.checklist && data.checklist.length > 0 && (
            <Card>
              <CardHeader title="Requirements" />
              <CardBody className="space-y-3">
                <Checklist items={data.checklist} />
                {data.data_stale && (
                  <p className="text-xs text-muted">
                    Your synced skills are more than a day old. <Link to="/characters" className="underline">Refresh my characters</Link> and look again.
                  </p>
                )}
              </CardBody>
            </Card>
          )}
          {(p.alliances.length > 0 || p.corporations.length > 0) && (
            <Card>
              <CardHeader title="Open to" />
              <CardBody className="flex flex-wrap gap-1.5">
                {[...p.alliances, ...p.corporations].map((e) => <Badge key={e.id}>{e.name}{e.ticker ? ` [${e.ticker}]` : ""}</Badge>)}
              </CardBody>
            </Card>
          )}
        </div>
      </div>
    </>
  );
}

/** The candidate's own request: status, answers, messages. Never votes, notes, vouches or vetter names. */
export function CandidateRequest({ data, onChange }: { data: RequestInfo; onChange: (d: RequestInfo) => void }) {
  const open = ["open", "checks", "voting"].includes(data.status);
  const [withdrawing, setWithdrawing] = useState(false);
  const [values, setValues] = useState<Record<string, string | boolean | null>>(
    Object.fromEntries((data.questions ?? []).map((q) => [q.id, q.answer])),
  );
  const save = useMutation({
    mutationFn: () => api.put<RequestInfo>(`${BASE}/requests/${data.id}/answers`, { answers: values }),
    onSuccess: (d) => {
      onChange(d);
      toast.success("Answers saved");
    },
    onError: (e: Error) => toast.error(e.message),
  });
  return (
    <>
      <Link to={HOME} className="mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-text">Your SIGs</Link>
      <PageHeader
        eyebrow={data.kind === "revet" ? "Re-vet" : "Your request"}
        title={data.program.name}
        icon={<Shield />}
        description={`Sent ${date(data.created_at)}${data.end_reason ? ` · ended: ${endReason(data.end_reason)}` : ""}`}
        actions={
          <div className="flex items-center gap-2">
            <StatusBadge status={data.status} />
            {open && data.kind === "new" && <Button variant="ghost" onClick={() => setWithdrawing(true)}><X /> Withdraw</Button>}
          </div>
        }
      />
      <div className="grid gap-6 xl:grid-cols-[1fr_380px]">
        <div className="space-y-6">
          {open && <Alert tone="info" title="While this is open">The SIG's vetters can open your characters' sheets. That stops when it's decided.</Alert>}
          <Card>
            <CardHeader title="Messages" description="Between you and the vetters." />
            <CardBody>
              <Conversation
                messages={data.messages ?? []}
                vetter={false}
                disabled={!open}
                onSend={(text) => api.post<RequestInfo>(`${BASE}/requests/${data.id}/messages`, { text, internal: false }).then(onChange)}
              />
            </CardBody>
          </Card>
        </div>
        <Card>
          <CardHeader title="Your answers" />
          <CardBody className="space-y-4 text-sm">
            {(data.questions ?? []).length === 0 && <p className="text-muted">No questions.</p>}
            {open
              ? (data.questions ?? []).map((q) => <QuestionField key={q.id} q={q} value={values[q.id]} onChange={(v) => setValues({ ...values, [q.id]: v })} />)
              : (data.questions ?? []).map((q) => (
                  <div key={q.id}>
                    <div className="text-xs font-medium uppercase tracking-wider text-subtle">{q.label}</div>
                    <div className="mt-1"><Answer value={q.answer} /></div>
                  </div>
                ))}
            {open && (data.questions ?? []).length > 0 && <Button loading={save.isPending} onClick={() => save.mutate()}>Save answers</Button>}
          </CardBody>
        </Card>
      </div>
      <ConfirmDialog
        open={withdrawing}
        onOpenChange={setWithdrawing}
        title="Withdraw your request?"
        danger
        confirmLabel="Withdraw"
        onConfirm={() => api.post<RequestInfo>(`${BASE}/requests/${data.id}/withdraw`).then(onChange)}
      />
    </>
  );
}
