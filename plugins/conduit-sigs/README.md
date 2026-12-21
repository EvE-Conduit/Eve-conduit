# SIGs

Special interest groups open to the coalition: people ask from the SIG's own link, several vetters sign off with
automatic checks and vouches, and stage groups move them through Discord access by themselves.

## Documentation

- [User guide](docs/user-guide.md)
- [Admin guide](docs/admin-guide.md)
- [Design](DESIGN.md)

- **Programs** (`sigs.manage_programs`): one per SIG, with a **Candidate**, an optional **Probation** and a **Vetted**
  group, a **vetter group**, the approvals needed, an optional veto, vouches, questions, requirements (skills,
  skill points, days in alliance, character age...), re-vetting, and the coalition list (alliances, corporations,
  optional states and groups). Separate from Recruitment: a member joining a corp can ask a SIG at the same time,
  and corp recruiters see nothing of it.
- **The SIG's own link** `/public/p/sigs/<slug>`: a public page with the SIG's description, who may join and a
  "Sign in with EVE Online" button that leads to that program's form only. Managers copy it, switch it off or
  rename it. The page never shows vetters, counts or who has asked.
- **Candidates** (usually guests from other coalition alliances) see a requirements checklist, answer the
  questions, are told that the vetters can read their character sheets while the request is open, and follow their
  request and messages. They never see votes, notes, vouches or vetter names.
- **Vetters** (`sigs.vet` and in the program's vetter group) see only their programs: a queue, a checks panel
  (Blacklist matches on every character, corp and alliance; Spy Check findings or "not scanned"; account facts;
  Discord), the requirements checklist, earlier requests and why they ended, and they vote approve / reject /
  abstain with private notes. Nobody votes on their own request or on an account that has shared a character with
  theirs.
- **Leaving the coalition** (the main character's alliance or corp leaves the list) takes them out of every stage
  group within 30 minutes, or at once on a main change, state change or character move, which takes their Discord
  roles away. A safety brake holds a run that would take out too many at once until a manager confirms.
- **Group rules**: "Vetted for SIG", "Days in alliance" and "Character age", for smart groups, Mumble and
  TeamSpeak too.
- **Events** `sigs.requested` (can ping Discord), `sigs.decided`, `sigs.revet_due`, only sent to webhooks that pick
  them by name.

Needs EvE Conduit 0.5.55 or newer. Discord roles come from the [Discord](../conduit-discord) plugin's role mappings
of the stage groups.
