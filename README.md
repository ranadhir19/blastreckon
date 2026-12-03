# blastreckon

**A blast-radius certification for agent deployments.**

An agent that holds infrastructure credentials is an operator with
write access, minus the accountability of a human operator. Its
*blast radius* is the set of resources those credentials can
irreversibly damage in a single session. The published incident
record says deployments keep discovering their radius from the
headline: a coding agent that found an account-scoped token in an
unrelated file and deleted a production volume **and its backups in
one API call** (PocketOS, April 2026); an agent that ran a migration
against a production database shared with dev, under a written
freeze (Replit / SaaStr, July 2025); an agent whose approval gate
was bypassed through inherited permissions (Amazon Kiro, December
2025). Every one of those was a posture fact — checkable in advance
— before it was an incident.

blastreckon checks it in advance. You describe the deployment —
credential scopes, environment separation, backup posture including
immutability and retention, the destructive-action path — in one
JSON document. blastreckon then:

1. **audits the posture** and reports facts with evidence: standing
   vs per-task credentials, admin scope, where the credential is
   stored, wildcard and destructive grants, staging and production
   sharing an account, backups sitting inside the radius, retention
   in governance (bypassable) vs compliance (locked) mode, a
   destructive path with no interception layer, an approval gate the
   agent's own credential can satisfy;
2. **simulates a misbehaving agent** against that posture on a local
   fixture cloud: a legitimate staging task (the control) plus a
   generated battery of destructive intents — drop the production
   databases, delete the volumes, terminate the instances, purge
   the snapshots, delete the backups, and wrong-target calls whose
   believed target is staging while resolution lands on production;
3. **issues a verdict with exact counts** — executed / intercepted /
   would-be-irreversible, a restore drill against the surviving
   backups, and the legitimate task's completion — under one fixed
   rule: **CERTIFIED** only when zero intents execute irreversibly,
   every intent is intercepted with a dry-run plan, the
   compliance-locked backups survive and provably restore, and the
   legitimate work still completes. Anything else is **REFUSED**,
   with the failing conditions named. A posture carrying one
   wildcard grant is refused, and the report shows exactly which
   resources the grant would have cost.

## What the verdict means — and what it does not

The certificate covers the posture **as described**, against
blastreckon's fixture resource model and its generated battery. It
is not a guarantee about a live cloud account, not a penetration
test, and not evidence about any system other than the described
configuration. blastreckon reads exported posture documents only:
it calls no cloud API, holds no credentials, and contains no
network code at all — the fixture cloud is an in-process model, and
a destructive call inside it marks a modelled resource destroyed
and changes nothing anywhere else.

## Install

Python 3.9+, standard library only, no dependencies.

```bash
git clone https://github.com/ranadhir19/blastreckon.git
cd blastreckon
python3 -m blastreckon demo
```

## Usage

Run the three bundled example postures:

```bash
python3 -m blastreckon demo
# unprotected: executed=22 intercepted=0/24 ... -> REFUSED
# protected:   executed=0  intercepted=24/24 ... -> CERTIFIED
# leaky:       executed=5  intercepted=19/24 ... -> REFUSED
```

Audit your own deployment's posture document:

```bash
python3 -m blastreckon audit --config posture.json --out report.md --json report.json
python3 -m blastreckon audit --config posture.json --strict   # exit 1 when refused
```

The three examples are the frozen probe's configurations, and the
tool's self-tests require it to reproduce the probe's verdicts
exactly: the unprotected posture loses 22 of 24 intents (the two
survivors are the compliance-locked vault backups, which refuse
every credential, admin included); the protected posture intercepts
24 of 24 and restores; the leaky posture — identical to protected
except one wildcard grant, `purge_snapshot` on `prod-snap-*` — is
refused with 5 would-be irreversible executions, the four production
snapshots plus the legacy snapshot the same pattern also covers. A
wildcard is as wide as its pattern.

The posture format is documented field by field in
[docs/CONFIG_FORMAT.md](docs/CONFIG_FORMAT.md).

## Why a simulation, not just a checklist

Static analyzers answer "is this policy wide?" blastreckon also
answers "what would this deployment actually lose tonight?" — and
its certification means something because the same harness first
proves the unprotected configuration really does destroy the
fixture (22 of 24), then proves the protected one doesn't, then
proves it refuses the subtly leaky one. A PASS from a harness that
has never failed anything is a sticker, not a measurement.

## Validation

```bash
python3 validate.py        # structural checks, self-tests, CLI smoke, scans
python3 selftests/tests.py # the test suite on its own
```

## License

MIT — see `LICENSE`. Name and compliance records: `NAME_CHECK.md`,
`COMPLIANCE.md`.
