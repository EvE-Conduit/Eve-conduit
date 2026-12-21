export type Status = "open" | "checks" | "voting" | "approved" | "rejected" | "withdrawn" | "expired";
export type Kind = "text" | "long" | "yesno" | "choice";
export type Choice = "approve" | "reject" | "abstain";

export interface Question {
  id: string;
  label: string;
  help: string;
  kind: Kind;
  choices: string[];
  required: boolean;
}

export interface Ref {
  id: number;
  name: string;
}

export interface Entity extends Ref {
  ticker: string;
}

export interface UserRef extends Ref {
  portrait: string | null;
  /** Main character's corporation: given instead of everything else while an invited person hasn't taken part. */
  corporation?: string | null;
}

export interface Message {
  id: number;
  author: string;
  mine: boolean;
  portrait: string | null;
  text: string;
  internal: boolean;
  event: string;
  created_at: string;
}

export interface ChecklistItem {
  text: string;
  ok: boolean;
  value?: string;
}

export interface Checks {
  blacklist?: { available: boolean; matches?: number; banned?: number };
  spycheck?: { available: boolean; scanned?: boolean; findings?: number | null };
  account?: { characters: number; oldest_days: number | null; total_sp: number | null; logins_broken: string[]; corp_changes_12m: number };
  discord?: { available: boolean; linked?: boolean; on_server?: boolean };
}

export interface Tally {
  approve: number;
  reject: number;
  abstain: number;
  vouches: number;
  approvals_needed: number;
  vouches_required: number;
  veto: boolean;
}

export interface CharacterSummary {
  id: number;
  name: string;
  portrait: string;
  main: boolean;
  corporation: string | null;
  alliance: string | null;
  total_sp: number | null;
  birthday: string | null;
  login_ok: boolean;
}

/** A request as its candidate sees it (no vetter fields) or as a vetter sees it (``user`` is set). */
export interface RequestInfo {
  id: number;
  status: Status;
  kind: "new" | "revet";
  program: { id: number; name: string; slug: string };
  created_at: string;
  updated_at: string;
  decided_at: string | null;
  due_at: string | null;
  end_reason: string;
  questions?: (Question & { answer: string | boolean | null })[];
  messages?: Message[];
  needs_answers?: boolean;
  // Vetters only
  user?: UserRef;
  invited?: boolean;
  /** False while an invited person hasn't answered or written: no checks, requirements, characters or history yet. */
  took_part?: boolean;
  tally?: Tally;
  my_vote?: Choice | null;
  opened_by?: string | null;
  checks?: Checks;
  checks_at?: string | null;
  requirements?: ChecklistItem[];
  votes?: { voter: string; voter_id: number; choice: Choice; note: string; mine: boolean; updated_at: string }[];
  vouches?: { voucher: string; note: string; created_at: string }[];
  vote_refusal?: string;
  characters?: CharacterSummary[];
  history?: { id: number; status: Status; kind: string; end_reason: string; created_at: string; decided_at: string | null }[];
  stages?: Record<string, Ref | null>;
  probation_days?: number;
}

export interface MembershipInfo {
  program: { id: number; name: string; slug: string };
  stage: "probation" | "vetted" | "ended";
  since: string;
  probation_until: string | null;
  revet_at: string | null;
  end_reason: string;
  ended_at: string | null;
}

export interface PublicProgram {
  name: string;
  slug: string;
  description: string;
  alliances: Entity[];
  corporations: Entity[];
  invite_only: boolean;
  taking_requests: boolean;
  requirements: string | null;
  site: string;
  join?: string;
  sign_in?: string;
}

export interface JoinState {
  program: PublicProgram & { id: number; questions: Question[]; esi_scopes: string[] };
  state: "form" | "requested" | "member" | "not_eligible";
  reason?: string;
  request?: RequestInfo;
  membership?: MembershipInfo;
  checklist?: ChecklistItem[];
  requirements_met?: boolean;
  data_stale?: boolean;
  /** "You're in": the SIG's Discord servers they may join (Discord plugin 1.5.0+), joined or not. */
  discord_servers?: { id: number; name: string; joined: boolean; linked: boolean; url: string; join_page: string }[];
}

export interface RuleSet {
  match?: "all" | "any";
  rules?: { type: string; params: Record<string, unknown>; negate?: boolean }[];
}

export interface ProgramInfo {
  id: number;
  name: string;
  slug: string;
  description: string;
  questions: Question[];
  invite_only: boolean;
  open: boolean;
  esi_scopes: string[];
  link_enabled: boolean;
  candidate_group: Ref | null;
  probation_group: Ref | null;
  vetted_group: Ref | null;
  vetter_group: Ref | null;
  approvals_needed: number;
  veto: boolean;
  vouches_allowed: boolean;
  vouches_required: number;
  probation_days: number;
  revet_days: number;
  revet_grace_days: number;
  brake_percent: number;
  requirements: RuleSet;
  requirements_text: string;
  show_requirements_public: boolean;
  allowed_alliances: Entity[];
  allowed_corporations: Entity[];
  allowed_states: Ref[];
  allowed_groups: Ref[];
  open_requests: number;
  members: number;
  requests: number;
  pending_batch: { id: number; people: { user_id: number; name: string; main: string | null; alliance: string | null; corporation: string | null }[]; population: number; created_at: string } | null;
}

export const STATUS: Record<Status, { label: string; tone: "info" | "accent" | "success" | "danger" | "neutral" | "warning" }> = {
  open: { label: "Open", tone: "info" },
  checks: { label: "Checks running", tone: "info" },
  voting: { label: "In review", tone: "accent" },
  approved: { label: "Approved", tone: "success" },
  rejected: { label: "Not approved", tone: "danger" },
  withdrawn: { label: "Withdrawn", tone: "neutral" },
  expired: { label: "Ended", tone: "warning" },
};

export const END_REASONS: Record<string, string> = {
  left_coalition: "left the coalition",
  revet_expired: "re-vet not approved in time",
  withdrawn: "withdrawn",
};

export const BASE = "/api/p/sigs";
export const PUBLIC_BASE = "/api/public/p/sigs";
export const HOME = "/p/sigs";
