// Pieces used by the candidates' and the vetters' pages.
import { Avatar, Badge, Button, cn, Input, Segmented, Select, Switch, Textarea, timeAgo, toast } from "@conduit/sdk";
import { useState } from "react";

import { Check, Lock, Send, X } from "./icons";
import { type ChecklistItem, END_REASONS, type Message, type Question, STATUS, type Status } from "./types";

export function StatusBadge({ status }: { status: Status }) {
  return <Badge tone={STATUS[status].tone}>{STATUS[status].label}</Badge>;
}

export function endReason(reason: string) {
  return END_REASONS[reason] ?? reason;
}

/** One answer field per question. */
export function QuestionField({ q, value, onChange }: { q: Question; value: string | boolean | null | undefined; onChange: (v: string | boolean | null) => void }) {
  let control;
  if (q.kind === "long") control = <Textarea rows={4} value={(value as string) ?? ""} onChange={(e) => onChange(e.target.value)} />;
  else if (q.kind === "yesno")
    control = (
      <Segmented<"yes" | "no" | "">
        value={value === true ? "yes" : value === false ? "no" : ""}
        onChange={(v) => onChange(v === "yes" ? true : v === "no" ? false : null)}
        options={[{ value: "yes", label: "Yes" }, { value: "no", label: "No" }]}
        aria-label={q.label}
      />
    );
  else if (q.kind === "choice")
    control = (
      <Select value={(value as string) ?? ""} onChange={(e) => onChange(e.target.value)} className="max-w-xs">
        <option value="">Choose…</option>
        {q.choices.map((c) => (
          <option key={c} value={c}>{c}</option>
        ))}
      </Select>
    );
  else control = <Input value={(value as string) ?? ""} onChange={(e) => onChange(e.target.value)} />;
  return (
    <div className="space-y-1.5">
      <span className="block text-[13px] font-medium text-text">
        {q.label}
        {q.required && <span className="ml-0.5 text-danger-fg">*</span>}
      </span>
      {q.help && <p className="text-xs text-muted">{q.help}</p>}
      <div>{control}</div>
    </div>
  );
}

export function Answer({ value }: { value: string | boolean | null | undefined }) {
  if (value === true) return <span>Yes</span>;
  if (value === false) return <span>No</span>;
  if (value === null || value === undefined || value === "") return <span className="text-subtle">No answer</span>;
  return <span className="whitespace-pre-line">{value}</span>;
}

/** Requirements in words with a tick or a cross, and the person's own number where there is one. */
export function Checklist({ items }: { items: ChecklistItem[] }) {
  if (!items.length) return <p className="text-sm text-muted">No requirements.</p>;
  return (
    <ul className="space-y-2 text-sm">
      {items.map((c, i) => (
        <li key={i} className="flex items-start gap-2">
          <span className={cn("mt-0.5 shrink-0", c.ok ? "text-success-fg" : "text-danger-fg")}>{c.ok ? <Check /> : <X />}</span>
          <span>
            {c.text}
            {c.value && <span className="block text-xs text-muted">{c.value}</span>}
          </span>
        </li>
      ))}
    </ul>
  );
}

const EVENTS: Record<string, string> = { approved: "approved", rejected: "not approved", withdrawn: "withdrawn" };

/** The conversation on a request. Vetters can also write internal notes the candidate never sees. */
export function Conversation({ messages, vetter, onSend, disabled }: { messages: Message[]; vetter: boolean; onSend: (text: string, internal: boolean) => Promise<unknown>; disabled?: boolean }) {
  const [text, setText] = useState("");
  const [internal, setInternal] = useState(vetter);
  const [busy, setBusy] = useState(false);
  const send = async () => {
    if (!text.trim()) return;
    setBusy(true);
    try {
      await onSend(text, internal);
      setText("");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Couldn't send");
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="space-y-4">
      {messages.length === 0 ? (
        <p className="text-sm text-muted">{vetter ? "No notes or messages yet." : "No messages yet. The vetters may write to you here."}</p>
      ) : (
        <ol className="space-y-3">
          {messages.map((m) =>
            m.event && EVENTS[m.event] ? (
              <li key={m.id} className="flex items-center gap-2 text-xs text-muted">
                <span className="h-px flex-1 bg-border" />
                <span>Request {EVENTS[m.event]} · {timeAgo(m.created_at)}</span>
                <span className="h-px flex-1 bg-border" />
              </li>
            ) : (
              <li key={m.id} className={cn("flex gap-3 border p-3", m.internal ? "border-warning/30 bg-warning-soft/60" : "border-border bg-surface-2/60")}>
                <Avatar src={m.portrait} name={m.author} size="sm" />
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    <span className="font-medium text-text">{m.author}</span>
                    <span className="text-subtle">{timeAgo(m.created_at)}</span>
                    {m.internal && (
                      <Badge tone="warning">
                        <Lock className="size-3" /> vetters only
                      </Badge>
                    )}
                  </div>
                  <p className="mt-1 whitespace-pre-line text-sm">{m.text}</p>
                </div>
              </li>
            ),
          )}
        </ol>
      )}
      {!disabled && (
        <div className="space-y-2">
          <Textarea
            rows={3}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder={vetter ? (internal ? "A note for the other vetters…" : "A message to the candidate (they won't see your name)…") : "Write to the vetters…"}
            onKeyDown={(e) => {
              if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) send();
            }}
          />
          <div className="flex flex-wrap items-center justify-between gap-3">
            {vetter ? (
              <label className="inline-flex items-center gap-2 text-sm text-muted">
                <Switch checked={internal} onCheckedChange={setInternal} />
                {internal ? "Internal note: only vetters see it" : "Message: the candidate sees it, signed “Vetters”"}
              </label>
            ) : (
              <span className="text-xs text-subtle">Ctrl+Enter sends</span>
            )}
            <Button variant={internal ? "secondary" : "primary"} loading={busy} disabled={!text.trim()} onClick={send}>
              {!busy && (internal ? <Lock /> : <Send />)} {internal ? "Add note" : "Send"}
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
