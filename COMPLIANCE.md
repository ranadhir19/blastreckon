# IP / legal compliance record — blastreckon

Recorded 2026-12-03, before publication, per the standing compliance
gate for Ranadhir Ghosh's deliverables.

## Name

`blastreckon` is an original name for this project. Collision-checked
**registry-direct** on 2026-12-03, before the build: PyPI 404, npm
404, zero GitHub repositories with the name. Full record:
`NAME_CHECK.md`, including the disclosed adjacency of the unrelated
PyPI package `blast-scope` (a shell-command consequence engine — a
different name and a different layer), which was known when the name
was chosen.

## Originality of code and copy

All code in `blastreckon/` and `selftests/`, the harness
(`validate.py`), the example posture documents, and all
documentation were written for this project. The control patterns it
audits — least-privilege per-task credentials, environment
isolation, deterministic interception with dry-run/plan-before-apply,
compliance-mode WORM retention — are published cloud-security
practice documented in provider guidance and post-incident analyses;
the incident accounts in the README and drafts are factual summaries
of published reporting, cited to their sources, with no third-party
text reproduced. The originating idea came from a social-media reel
about an agent destroying a production database; the reel's story,
dialogue and numbers appear nowhere in this repository (idea only,
per the standing reference rule). The incident that anchors the
material — PocketOS, April 2026 — is drawn from the public incident
record assembled in the project's study, not from the reel.

## License

Original code and documentation are released under the MIT License —
see `LICENSE` at the repository root.

## Dependencies and third-party material

**None.** blastreckon runs on the Python 3.9+ standard library only;
`pyproject.toml` declares an empty dependency list. No third-party
code, data, or assets are bundled or fetched. See
`THIRD_PARTY_NOTICES.md`.

## Safety posture of the tool itself

The tool is an auditor and simulator, not an actuator:

- The fixture cloud is an in-process model. A "destructive" call
  inside it flips a flag on a modelled resource and touches nothing
  else.
- The package contains **no network code** (no HTTP client, socket,
  cloud SDK, or subprocess use) — the self-tests scan the package
  source for those capabilities and fail if any appear.
- It holds no credentials, reads no live account, and calls no cloud
  API. Its inputs are posture documents the operator supplies.
- It ships no capability against any real account: there is no code
  path from a posture document to a real infrastructure operation.

## Asset provenance

- The simulation core grew from the frozen probe of 2026-12-03
  (`PROBE_RECORD_2026-12-03`, verdict PASS on all three prongs;
  design record frozen and hashed before the probe ran). The probe's
  three configurations and 24-intent battery are the tool's
  regression set: the self-tests require the shipped tool to
  reproduce the probe's verdicts exactly (22/24 unprotected, 0
  protected with restore success, leaky refused with 5).
- The example posture documents in `examples/` were authored for
  this repository to encode those three configurations in the
  tool's documented config format.
- Incident facts (PocketOS, April 2026; Replit / SaaStr, July 2025;
  Amazon Kiro, December 2025; Gemini CLI, July 2025) are from the
  published incident record cited in the study
  (`AGENT_BLAST_RADIUS_STUDY_2026-12-03`).

## Secrets scan

No credentials are used by this tool. `validate.py` includes a
secrets scan stage over the publication content (private-key
headers, common token shapes, assigned key/secret literals) and a
reference-integrity scan stage: both run 2026-12-03 with no
candidates found. Results are recorded in the build report.

## Claim discipline

Every report the tool emits carries its claim limit verbatim: the
certificate covers the posture as described, against the fixture
resource model and the generated battery — never a live-cloud
guarantee. The verdict vocabulary is CERTIFIED or REFUSED; a leaky
posture is refused with its failing conditions named, never
softened, and there is no partial certification. The self-tests
verify the claim limit is present in rendered reports.
