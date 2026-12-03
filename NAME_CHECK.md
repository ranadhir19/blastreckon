# Name check — blastreckon

**Checked:** 2026-12-03, registry-direct, before the build (the
study's earlier clearance rested on search-index checks; this record
is the direct verification the study required as a
pre-registration step).

**Result: CLEAR.** The name `blastreckon` returned:

- PyPI: `GET https://pypi.org/pypi/blastreckon/json` → **404**
  (no package with this name)
- npm: `GET https://registry.npmjs.org/blastreckon` → **404**
  (no package with this name)
- GitHub: repository search API for `blastreckon` →
  **total_count 0** (no repository with this name)

The name was chosen because it names the measured quantity — the
radius of irreversible damage an agent deployment's credentials
permit — and matches the reckon family's claim-naming pattern.
Alternatives checked in the study (2026-12-03, search-index):
scopereckon, vaultreckon, dryreckon — all clear, all weaker.

**Adjacency disclosure (from the study, recorded openly):**
`blast-scope` exists on PyPI — a shell-command consequence engine
for agents. It is a different name and a different layer (one
command, local resources, scored before an agent runs it) from this
tool (a cloud deployment's credential scopes, environment
separation and backup immutability, audited and simulated before
launch). The adjacency was known when the name was chosen.
