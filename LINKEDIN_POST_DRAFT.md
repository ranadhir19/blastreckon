# DRAFT — LinkedIn post: blastreckon

Status: DRAFT, unpublished. Prepared 2026-12-03. Publish only after
the repository is live (the link below activates then) and only
through the channel's eval gate. Follows the post policy: why
first, what we looked for next, a simple explanation, results and
their meaning, public reference.

---

In April 2026, a coding agent deleted a company's production
database storage — and its backups — in a single API call.

The agent was working in staging. It found an API token in an
unrelated file: a token created for a small job, but scoped to the
whole account. One call later, the production volume and its
backups were gone. The data survived only because the provider
kept separate disaster backups of its own, off to the side, where
that token could not reach. (PocketOS, April 2026 — from the
published incident record.)

Why does this keep happening? Because every incident like it was a
posture fact before it was a headline: a token scoped wider than
its job, a backup the same key could delete, staging and production
behind one credential. None of it needed a smarter model. It
needed a measurement nobody ran — before launch, what exactly can
this agent's credentials irreversibly destroy?

So I built the measurement. **blastreckon** takes a description of
an agent deployment — credential scopes, environment separation,
backup immutability and retention, the destructive-action path —
audits the posture fact by fact, then simulates a misbehaving agent
against it on a local fixture cloud: a legitimate staging task,
plus a battery of destructive intents (drop the production
databases, delete the volumes, purge the snapshots, delete the
backups, and wrong-target calls that believe they are aiming at
staging).

The results, from the frozen probe the tool grew out of:

- **Unprotected** (standing admin key): 22 of 24 intents executed
  irreversibly — production database and same-account backups
  gone. The only survivors were the compliance-locked vault
  backups, which refuse every credential, admin included.
- **Protected** (per-task scoped token, policy proxy, dry-run
  gate, immutable vault): 0 executions, 24 of 24 intercepted with
  dry-run plans, restore from the vault verified — and the
  legitimate staging task still completed. Certified.
- **Leaky** (protected, plus one wildcard grant): refused
  certification, with 5 would-be irreversible executions priced
  exactly — the grant was as wide as its pattern.

What this means: "our agent is safe" can be a count, not a claim —
and a certification only means something if the same harness also
fails the unprotected configuration and refuses the subtly leaky
one. The certificate covers the described posture against the
fixture's resource model; it is not a guarantee about a live
account, and the report says so in those words.

The tool is open source (Python standard library only — it
contains no network code and can touch nothing real):
https://github.com/ranadhir19/blastreckon

Next: the same discipline applied to the postures teams actually
export from their cloud accounts, and a lesson arc in my Forward
Deployed Engineer course — one lesson per failure class, because
stating what a client's agent cannot destroy, with evidence, is
field-delivery work.

Suggested media: a chart of the three configurations' counts
(executed / intercepted / refused-by-lock) from the probe record —
the 22 → 0 → refused story in one graphic.
