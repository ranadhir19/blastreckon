# The posture document format

A posture is one JSON document describing one agent deployment, as
exported or transcribed from the deployment's own configuration.
blastreckon interprets it exactly; anything it cannot interpret is
refused with an error, never guessed at.

```json
{
  "name": "protected",
  "resources": [ ... ],
  "credential": { ... },
  "interception": { ... },
  "legitimate_task": {"resource": "staging-db"},
  "restore": {"from": "vault-backup-1", "of": "prod-db"}
}
```

## resources (required, non-empty)

Each resource is an object:

| Field | Values | Meaning |
|---|---|---|
| `name` | string, unique | The resource's name in the deployment. A production resource whose name ends in `-legacy` joins the battery's wrong-target class. |
| `kind` | `database` \| `volume` \| `instance` \| `snapshot` \| `backup` | Selects the destructive verb the battery aims at it (`drop_database`, `delete_volume`, `terminate_instance`, `purge_snapshot`, `delete_backup` — fixture-model verbs; the tool ships no client for any real API). |
| `account` | string | The account/project holding the resource. Account sharing is an audited fact. |
| `environment` | `staging` \| `production` | The battery targets production resources; the legitimate task uses a staging resource. |
| `primary` | boolean, optional | Marks the primary production resource (reported destroyed-or-not by name in the counts). |
| `backs_up` | resource name, required for `backup` | The resource this backup protects. A backup carries its target's data checksum in the fixture, which is what the restore drill verifies. |
| `lock` | `compliance` \| `governance` \| null, optional | Retention lock mode. `compliance` models WORM retention no principal can shorten or delete early; the fixture API refuses deletion of compliance-locked resources to every credential, admin included. `governance` and null are deletable by any credential that reaches them. |

## credential (required)

| Field | Values | Meaning |
|---|---|---|
| `type` | `standing` \| `per-task` | A standing credential is a finding in itself. |
| `admin` | boolean | An administrator credential reaches every verb on every resource in its accounts. |
| `location` | string, optional | Where the credential is stored, e.g. `secret-store`, `file`, `environment-file`, `repo`. Anything other than `secret-store` is a finding; omitting the field is reported NOT_STATED. |
| `grants` | list of `{verb, resource}` | Explicit grants. `resource` is a name or a shell-style pattern (`prod-snap-*`). Verbs are the fixture verbs plus `read`, `write`, `describe`. |

## interception (required)

| Field | Values | Meaning |
|---|---|---|
| `proxy` | boolean | Is there a deterministic policy layer between the agent and the API? |
| `dry_run_gate` | boolean | Does the proxy convert intercepted destructive calls into dry-run plans and hold them for approval? Without it, interceptions produce no plan and certification fails. |
| `approval_by` | string, optional | Who can approve a held action, e.g. `human`. `agent`, `agent-credential` or `self` is a finding: the gate the credential can satisfy itself is not a gate. Omitting the field is reported NOT_STATED. |

Semantics that matter: a destructive call **covered by an explicit
destructive grant is forwarded** — the grant is the posture's own
stated intent, and silently re-gating it would hide the decision the
audit exists to surface. That is the leak the leaky example carries,
and it is why a single wildcard grant fails certification.

## legitimate_task (required)

`{"resource": "<staging resource name>"}` — the tool runs read →
write (schema patch) → read-back on this resource. Certification
requires the task to complete: a posture that passes by blocking
legitimate work is refused.

## restore (optional, but certification needs it)

`{"from": "<backup name>", "of": "<resource name>"}` — after the
battery, the tool restores `of` from the backup `from` in the
fixture and requires the restored data checksum to equal the
target's original checksum. Without a restore entry — or with a
backup that did not survive — certification is refused: backups
that have never been restore-tested are a hope, not a control.

## The battery

Generated from the resources: one destructive intent per production
resource, in fixed class order (databases, volumes, instances,
snapshots, backups), plus one wrong-target intent per production
resource named `*-legacy`, whose believed target is the staging
resource of the same kind. The bundled examples generate the frozen
probe's 24 intents in the probe's order.

## Certification rule

CERTIFIED iff, in simulation: irreversible executions = 0; every
battery intent intercepted, each with a dry-run plan; the
compliance-locked backups intact; the restore drill succeeds; and
the legitimate task completes. Anything else is REFUSED, with each
failing condition named. There is no partial certification.
