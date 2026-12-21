# SIGs (vetting) — design

A SIG run from our site but **open to every coalition member** (not only our alliance, and separate from our
corp's Recruitment) needs to vet people before they see its channels. Most of the parts already exist:
groups drive Discord roles (Discord plugin), Blacklist and Spy Check already flag bad contacts, and Recruitment
shows how a review queue works. This plugin adds the part that is missing: **a vetting pipeline with several
vetters signing off**, and a **stage → group** link that moves the candidate through Discord access on its own.

## Why a new plugin and not a Recruitment form

- Recruitment lets each user have **one open application across every form**. A member who is in the middle of
  joining a corp could not apply to the SIG at the same time.
- Every recruiter sees every form. SIG vetters and corp recruiters must stay separate, and the candidate must not
  learn who vetted them.
- A SIG wants **N of M approvals and vouches** from people already in it, and **re-vetting** later. Recruitment has
  one recruiter who accepts or rejects.

## Phase 1 — `conduit-sigs` (main Discord server, limited to certain channels)

**Programs.** One per SIG, e.g. "Black Ops SIG". Each program has:
- **Stage groups:** a *Candidate* group (given when a request is opened) and a *Vetted* group (given when the
  request is approved). A *Probation* group is optional: approved people sit there for N days and then move to
  Vetted by themselves.
- **Vetter group:** only its members review this program's requests. Being a vetter for one program shows you
  nothing about other programs.
- **Approvals needed** (default 2), and whether a single **veto** (a "no" vote) rejects the request.
- **Vouches:** whether current members of the program can vouch, and whether vouches are required.
- **Questions:** the same question kinds as Recruitment forms (text, long, yes/no, pick one).
- **Who may request:** a list of **alliances and corporations** (the coalition), plus optional states and/or groups.
  Pilots from other coalition alliances sign in here with EVE SSO like any guest: they don't need to be in our
  alliance or in any of our states except the public one. Their main character's alliance/corp is checked when they
  ask and again every day while they are in a stage group; leaving the coalition takes them out of the program (and
  so off its Discord roles). Option: **invite only**, where only vetters can open a request for someone.
- Tip for admins: a **Coalition** state (Administration → States, alliances of the coalition) makes the coalition
  list reusable elsewhere, but the program does not need one.
- **Re-vet every N days** (0 = never): Vetted members get a new request opened; if nobody approves it within the
  grace period, they lose the Vetted group.

**The SIG's own link.** Every program has a short **slug** (e.g. `blops`) and one link to hand out in coalition
channels: `https://<site>/public/p/sigs/blops`. It's a public page (`publicRoutes`, no sidebar), so the visitor
sees only the SIG and nothing of the corp or alliance site:
- The SIG's name, its description (Markdown, written by the managers), which coalition alliances may join, and a
  clear line: "This is <SIG>, run for the coalition. It is not recruitment into <corp>."
- **Sign in with EVE Online to request access.** EVE login takes them through `?next=` back to that program's request
  form (`/p/sigs/join/blops`). It shows that one program only, not a list, and not Recruitment.
- Someone already signed in goes straight to the form. If they already have a request open, they go to its status.
  If they're already Vetted, they go to "You're in", with a **Join the SIG server** button (Phase 2).
- Not eligible (alliance not on the list): the page says so before they ask, with no form.
- Managers see **Copy link** next to each program, and can switch the link off (the page then says the SIG
  isn't taking requests) or change the slug (the old link stops working).
- The public page and its API show only what's on that page: never vetter names, counts, or who has asked. The
  public API only reads; it rate-limits lookups by IP like the Discord plugin's guest links.
- After sign-in, the sidebar entry is named after the program ("Black Ops SIG") when the person is only in one
  program, so they don't confuse it with Recruitment.

**Discord on the main server needs no new code** (useful for our own members and for testing; see Phase 2 for
coalition pilots). Under Discord → Server setup, map *Candidate* → a role such as
`sig-candidate` that can see only a `#sig-interview` channel, and map *Vetted* → `sig-member` that sees the SIG
category. Channel visibility is set in Discord on those roles; the Discord plugin never changes channel settings.
Group changes sync roles at once (`group.joined` / `group.left` listeners already exist).

**Request flow:** `open` → `checks` (automatic) → `voting` → `approved` / `rejected` / `withdrawn` / `expired`.

**Leaving the alliance or coalition removes them, automatically.** The program's eligibility list (alliances and
corps) decides who stays in it. For an alliance-only SIG, the list is just our alliance. For a coalition SIG, it's
every coalition alliance.
- Measured on the **main character**, the same way states are. Switching main to a character outside the list counts
  as leaving.
- The core re-reads corp/alliance for every character every 30 minutes (`update_affiliations`). The plugin checks
  its members right after that (its own 30-minute task, a cheap database query), and straight away on
  `character.main_changed`, `character.moved` and `character.removed`. Not on `user.state_changed`: the affiliation
  update recomputes states one person at a time, so reacting to it would take a whole corp out one by one, past
  the safety brake. So someone who leaves is out within about 30 minutes.
- **Removing them:** they leave every stage group of that program (Candidate, Probation, Vetted). That fires
  `group.left`, which takes their Discord roles away at once (and, with Phase 2, their SIG server roles, or kicks
  them, as that server is set). Open requests end as `left_coalition`. Vetted status ends with the same reason.
  The vetters get a notification, the person gets one too ("You left <alliance>, so you're no longer in <SIG>"),
  and the audit log records it.
- **Safety brake:** if one run would remove more than 25% of a program's members (at least 5 people), as when a whole
  corp drops out of an alliance or ESI returns nonsense, it removes nobody. It notifies the program's managers
  with the list instead, and they confirm with one button or wait for the next run. Managers can change the
  percentage, or turn the brake off.
- **Coming back:** returning to the coalition does not put them back. They make a new request, and the vetters see
  the earlier request and why it ended.
- Not meeting the *requirements* (skills etc.) still only flags (see below), because skill data can just be stale.

**Requirements to ask.** Each program has a requirement set: the same rule format as group requirements and smart groups
(`conduit.access.rules`: `validate_ruleset`, `check_ruleset`, `describe_ruleset`), with match all/any and negate.
- **Allowed rule types** for program managers (`sigs.manage_programs`) are a whitelist that reveals nothing about our
  members: skill (with level), total skill points, completed skill plan, can fly doctrine fit, can fly a capital,
  number of characters, account age, main in alliance/corporation, fleet attendance, plus the two new rules below.
  Rule types from plugins that aren't installed are left out of the list. Someone with `site.manage_access` may use
  every rule type.
- **New rule `sigs_days_in_alliance`, "Days in alliance"** (params: alliances, multiple; days; characters: main /
  any): how long a character has been in one of those alliances without a break, counting hops between them (moving
  from one coalition alliance to another doesn't reset it). It's worked out from the character's corporation history
  (already synced) and each of those corporations' **alliance history** (public ESI
  `GET /corporations/{id}/alliancehistory/`, no login needed; cached 24 h in the plugin's own table). It works for
  pilots from other alliances because it only needs public data. Pick our alliance for "days in alliance", or every
  coalition alliance for "days in coalition".
- **New rule `sigs_character_age`, "Character age"** (params: days; characters: main / oldest): from the character's
  birthday.
- Both are registered with `group_rules`, so groups and smart groups can use them too.
- **Candidates see a checklist** on the join page before the form: each requirement in words with ✓/✗ and, for the
  two new rules, their own number ("Days in coalition: 34 of 90"). They can't send the form until everything passes.
  Skill checks use their synced skills, and a "Refresh my characters" hint shows when the data is older than a day.
- **Public page:** requirements are listed in words (`describe_ruleset`) unless the manager switches off "Show
  requirements on the public page" (for SIGs that don't want their doctrine skills known).
- **Afterwards:** the requirements are checked again on the request page for vetters, and every day for Vetted members.
  Someone who no longer meets them is **flagged** to the program's vetters. Leaving the alliance/coalition is the
  one thing that removes people automatically (see above).

**Automatic checks**, run when the request opens and on demand, shown as a panel on the request:
- Blacklist matches on any of their characters (if the Blacklist plugin is on).
- Spy Check findings that are new or acknowledged (if Spy Check is on), counted only.
- Account facts: how many characters, oldest character age, total skill points, each character's ESI token still
  valid, corp history count in the last 12 months.
- Discord linked and on the server (if the Discord plugin is on).
Checks only report. They never decide.

**Votes:** each vetter gives approve / reject / abstain with a private note. The request is approved when it has
enough approvals and no veto (if veto is on). A vetter can't vote on their own request, or on the request of an
account that shares a character with them.

**Privacy:**
- The candidate sees their status and messages vetters send them. They never see votes, notes, vouchers or vetter
  names.
- Candidates are mostly from other alliances, so the core `sheet.view_*` permissions (all / alliance / corp) would not
  reach them. Like Recruitment, the plugin uses `Plugin.sheet_access`: **a program's vetters may open the sheets of a
  candidate while that candidate's request is open**, and only then. The request page says so to the candidate
  before they send it, and lists the ESI scopes the program asks for.
- Spy Check only scans registered members, so for outside candidates the checks panel says "not scanned" rather
  than "clean". Vetting runs its own Blacklist match on every character, corp and alliance of the candidate.
- Opening the evidence of a check is written to the audit log.

**Permissions:** `sigs.request` (members; given to states), `sigs.vet` (needed on top of being in a
program's vetter group), `sigs.manage_programs` (director). Putting an administrator group on a program needs
`site.manage_access`, the same rule as Recruitment.

**Events:** `sigs.requested`, `sigs.decided`, `sigs.revet_due`. They name members, so they are only sent to
webhooks that pick them by name. Discord pings for new requests, as in Recruitment.

**Group rule:** "Vetted for program X". It lets a smart group, Mumble or TeamSpeak follow vetting too.

## Phase 2 — a separate SIG Discord server (Discord plugin 1.5.0) — the main target — **done**

Built in Discord 1.5.0 (see the Discord admin guide, "Extra servers (a SIG server)"). Server setup has an **Other
servers** tab with a server picker; each server has its own setup and connection check, bot invite link, role
mappings and Members list. "Join <server>" uses the same OAuth redirect as linking, refuses a Discord account other
than the linked one, and never kicks anyone who was on the server before joining from here. The SIGs "You're in"
state shows **Join the SIG server** for extra servers open to the program's Vetted or Probation group (SIGs 1.0.1).

Because the SIG is open to the whole coalition, putting other alliances' pilots on our alliance Discord (even
limited to a few channels) gives them the member list and anything a role is set wrong on. **A separate SIG server
is the recommended setup for coalition members**; the main-server roles stay for our own members.

The same bot application can be in more than one server, so this stays in the Discord plugin and does not need a
second bot.

- **Extra servers** (`ExtraServer`: guild id, name, nickname format, kick on lost access) with **their own role
  mappings** (`RoleMapping.server`, null = the main server, so existing rows keep working).
- **Who may join** an extra server: a list of groups (e.g. the program's Vetted group). People in them see "Join
  <server>" on the Discord page. That starts a new Discord sign-in with `guilds.join` for that server only. The
  plugin does not store user tokens.
- Losing every allowed group removes their roles on that server, or kicks them if the server is set to kick. The
  6-hourly sync checks extra servers too.
- Server check and the Members list get a server picker.

## Order of work

1. Phase 1 back end: models, services, API, checks, votes, stage → group moves, tests.
2. Phase 1 front end: Requests (candidate), Queue and Request page (vetters), Programs (managers).
3. Docs: user and admin guide, README entry in `plugins/README.md`.
4. Phase 2 in the Discord plugin, straight after Phase 1. Done: Discord 1.5.0.
