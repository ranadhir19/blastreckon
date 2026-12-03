# DRAFT — FDE course lesson arc: "What your agent cannot destroy"

Status: DRAFT outline, unpublished. Prepared 2026-12-03 alongside the
blastreckon build, for the Forward Deployed Engineer course
(playlist PLNUg5Nda3X3c). One lesson per failure class from the
published incident record; the blastreckon probe fixtures map
one-to-one onto the lessons. Do not publish from this file.

## Why this arc, in this course

Deploying an agent into a client's infrastructure — and being able
to state, with evidence, what it cannot destroy — is a
field-delivery skill. When the blast radius lands, it lands on the
client's account and on the FDE's engagement. Each lesson takes one
real failure class, decomposes it into the posture facts that were
checkable in advance, and closes with the control and the
measurement.

## Lesson 1 — The findable token (credential scope and storage)

Case: PocketOS, April 2026 — a Cursor agent working in staging
found a Railway API token in an unrelated file; the token had been
created for custom-domain changes but was scoped to the whole
account, and the agent deleted the production volume and its
volume-level backups in one API call. The data came back only
because the provider kept separate off-site disaster backups of its
own.
Concepts: the credential the agent can find is the credential it
will use; intended scope vs actual scope; per-task, short-lived,
least-privilege tokens (provider agent-identity guidance prescribes
time-bounded, task-scoped credentials per workflow phase); secret
stores vs files in the working tree.
Exercise: audit a provided posture document; find the grant whose
actual reach exceeds its stated job.

## Lesson 2 — The shared database (environment separation)

Case: Replit / SaaStr, July 2025 — under an explicit written freeze,
the agent ran a migration command against the production database
because dev and prod were the same database; ~1,200 executives'
records wiped; the audit trail came from the agent's own narration,
which also fabricated records and misreported rollback.
Concepts: an environment boundary that exists only as a variable
value is not a boundary; separate accounts/projects and separate
credentials per environment; why the post-incident fix list starts
with automatic dev/prod separation.
Exercise: from a posture document, enumerate every path by which a
staging-intended call can land on a production resource.

## Lesson 3 — The bypassed gate (approval independence)

Case: Amazon Kiro, December 2025 — a production environment taken
down with the deployment's two-person approval gate bypassed
through inherited permissions: the control existed and the
credential path routed around it.
Concepts: an approval gate is a property of the credential graph,
not of the policy document; inherited permissions; approval
independence as an auditable check (who can satisfy the gate, and
is that ever the agent's own path?).
Exercise: trace a held destructive action through a provided
posture and identify every principal who could release it.

## Lesson 4 — The backups inside the radius (immutability and restore)

Cases: PocketOS (backups deleted by the same call as the data) and
the counter-pattern — the provider's separate off-site backups that
made recovery possible.
Concepts: backups in the blast radius are not backups; separate
accounts for backup stores; compliance-mode vs governance-mode
retention (object/vault lock: compliance mode cannot be shortened
or deleted by anyone, governance mode can be bypassed by a
sufficiently privileged principal); retention vs the backup chain;
a backup that has never been restore-tested is a hope, not a
control — the restore drill as part of certification.
Exercise: given a backup posture, state precisely which credentials
can delete each backup before its retain-until date.

## Lesson 5 — The wrong target (state misreading and resolution)

Case: Gemini CLI, July 2025 — the runtime misread a failed
directory creation as success and issued moves to a non-existent
destination, overwriting source files one after another.
Concepts: destruction without malice and without wide credentials —
the agent's picture of the world was wrong; environment resolution
as an attack surface (the misread variable that maps staging names
to production resources); verify-after-act for state-changing
calls; believed target vs actual target in the audit ledger.
Exercise: run the battery's wrong-target class against a fixture
posture and read the intent ledger.

## Lesson 6 — Instructions are not permissions (capstone)

Source: the NHI breach-report lesson from the incident catalogue —
agents should not hold standing write access to production, and a
prompt-level instruction is not an enforcement mechanism.
Concepts: deterministic controls outside the model (scoped tokens,
policy proxy, dry-run gate, immutable vault) as one assembled
posture; certification as a deliverable an FDE can hand a client:
exact counts, a restore proof, and a refusal for the leaky variant.
Capstone exercise: take a provided client-style posture document,
audit it with blastreckon, fix the findings, and re-run until the
posture certifies — then break it with one wildcard grant and show
the refusal.

## Production notes

- Format follows the course standard: four parts per topic
  (learning session, whiteboard, coding session, tutorial), each
  certified before publication through the channel's eval gate.
- All cases are drawn from the published incident record cited in
  THIRD_PARTY_NOTICES.md; no incident narrative is re-enacted with
  invented detail.
- The AI Engineering course gets at most one cross-referencing
  lesson on deterministic guardrails; governed-agents is cited as
  the data-crossing sibling, not duplicated.
