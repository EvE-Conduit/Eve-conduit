# SIGs — Admin guide

The SIGs plugin (plugin id `sigs`) vets people for special interest groups open to the coalition. Each SIG is a
**program** with its own public link, a vetter group, stage groups that drive Discord roles, requirements, and
automatic removal of people who leave the coalition. It is separate from Recruitment.

## Requirements

| Requirement | Details |
| --- | --- |
| EvE Conduit | 0.5.55 or newer |
| Other plugins | Optional: [Discord](../../conduit-discord) (stage groups → roles, the Discord check, pings), [Blacklist](../../conduit-blacklist) (its matches in the checks panel), [Spy Check](../../conduit-spycheck) (its findings, counted). Optional rule types from Skill Plans, Doctrines, Capitals and Fleets. |
| ESI scopes | None of its own. "Days in alliance" reads public ESI (`/corporations/{id}/alliancehistory/`) in the background. |

## Install and switch on

1. **Administration → Plugins → Browse**, pick **SIGs** (category HR), install, switch on.
2. Make the groups (Administration → Groups): for each SIG a **Candidate** group, a **Vetted** group, optionally a
   **Probation** group, and a **vetter** group. Make them ordinary groups, not smart groups.
3. Give the permissions below.
4. Under **Discord → Server setup**, map the Candidate group to a role such as `sig-candidate` that only sees an
   interview channel, and Vetted to `sig-member`, which sees the SIG category. Channel visibility is set on those
   roles in Discord itself; the Discord plugin never changes channel settings.
5. **SIGs → Programs → New program**.

The plugin is open to everyone who signs in, guests included: pilots of other coalition alliances sign in with EVE
like any guest. What they may do is decided by `sigs.request` and the program's own coalition list.

## Permissions

| Permission | What it allows | Give it to |
| --- | --- | --- |
| `sigs.request` | Ask to join a SIG (the program's coalition list and requirements still apply) | The states you pick, e.g. Guest and Member. **No state has it until you give it.** |
| `sigs.vet` | Vet, **only** for programs whose vetter group they are in | The vetters |
| `sigs.manage_programs` | Set programs up, links, confirm the safety brake, Discord pings | SIG leads / directors |
| `site.manage_access` (core) | Needed to make a group you don't lead a stage group; always for a group with administrator permissions; lets requirements use every rule type | Administrators |

Being a vetter for one program shows nothing about any other program.

## Programs

- **Link name** (`blops`): the SIG's link is `https://<site>/public/p/sigs/blops`. **Copy link** on the Programs page.
  **Link on/off**: off, the page and the form say the SIG isn't taking requests. **Change** renames it; the old link
  stops working at once.
- **Description** (Markdown): on the public page and above the questions.
- **Stage groups**: Candidate (while a request is open), Probation (optional, for N days), Vetted. Approved people
  leave Candidate and join Probation or Vetted; probation ends by itself (checked hourly).
- **Vetting**: vetter group, approvals needed (default 2), whether one "reject" rejects (veto), whether vetted members
  can vouch and how many vouches are needed.
- **Re-vet every N days** (0: never) and the **grace** period: a re-vet request opens by itself; not approved in time,
  they lose the Vetted group.
- **Invite only**: only vetters open requests (Vetting queue → **Open a request for someone**).
- **Questions**: short or long answer, yes/no, pick one.
- **ESI scopes** the SIG asks for: listed to candidates before they ask (informational).

### Who may ask: the coalition

A program has a list of **alliances and corporations** (and optionally states and groups). A person may ask, and
stays in, while their **main character's** alliance or corporation is on it (or they are in one of the states or
groups). An empty list lets in anyone with `sigs.request`. For an alliance-only SIG list only our alliance; for a
coalition SIG list every coalition alliance. Tip: a **Coalition** state under Administration → States keeps the list
reusable elsewhere.

### Leaving the coalition removes them

Checked every 30 minutes (after the core's affiliation update) and at once on `character.main_changed`,
`character.moved` and `character.removed`. State changes (and a corporation leaving an alliance) wait for the
30-minute check, so the safety brake sees everyone who would go at once. Someone whose main left the list leaves every
stage group (Discord roles go at once), open requests end as "left the coalition", vetted status ends, and both they
and the vetters are told. It is in the audit log. Coming back doesn't put them back.

**Safety brake** (default 25 %, 0 = off): if one run would take out more than that share of a program's people, and
at least 5, it takes out nobody. Managers are notified and see the list on the Programs page with **Take them out**;
the next run looks again and drops the list if it no longer holds.

### Requirements

A rule set like group requirements (meet all / any, "Not"). Program managers may use: skill, total skill points,
completed skill plan, can fly doctrine fit, can fly a capital, number of characters, account age, main in
alliance/corporation, fleet attendance, **Days in alliance** and **Character age** (rule types of plugins that
aren't installed are left out). People with `site.manage_access` may use every rule type. The server checks this
when the program is saved.

- **Days in alliance**: unbroken time up to now that a character has been in any of the chosen alliances, counting
  moves between them, from the synced corporation history and each corporation's public alliance history (fetched in
  the background, kept a day). Until fetched it shows as "not known yet" and fails.
- **Character age**: from the birthday of the main or the oldest character.
- Candidates see the checklist and can't send the form until it passes. The public page lists the requirements in
  words unless **Show the requirements on the public page** is off.
- Every day vetted members are checked again; anyone who no longer meets them is **flagged** to the vetters (Vetting
  queue) and nobody is removed for it.

## Vetting

The **Vetting queue** lists requests of the vetter's programs: needs my vote, open, approved, not approved, withdrawn,
ended. A request shows the answers, the **checks panel** (Blacklist matches on every character, corp and alliance;
Spy Check findings, or "not scanned" for non-members since Spy Check only scans members; character count, oldest
character, skill points, broken logins, corp changes in 12 months; Discord linked and on the server), the
requirements, vouches, votes with private notes, characters, and earlier requests with why they ended. While it is
open, the program's vetters may open the candidate's character sheets; for a request a vetter opened for someone, only
once that person has taken part in it (saved their answers or written to the vetters). Opening blacklist evidence is written to the
audit log; the entry reasons show only to people with `blacklist.view_blacklist`.

Approved: enough approvals (and vouches) and no veto. A vetter can't vote on their own request, or on an account that
has held one of their characters.

## Events, pings and the group rule

`sigs.requested`, `sigs.decided` and `sigs.revet_due` name members, so they only go to webhooks that pick them by
name (Administration → Integrations); they never name vetters. Pings for new requests: **Discord pings** on the
Programs page. Group rules **Vetted for SIG**, **Days in alliance** and **Character age** work in group requirements
and smart groups too.
