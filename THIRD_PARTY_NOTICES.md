# Third-party notices — blastreckon

blastreckon has **no third-party dependencies**: it runs entirely on
the Python 3.9+ standard library, bundles no third-party code, data
or assets, and fetches nothing at install or run time.

The incident accounts referenced in the README, the lesson-arc
outline and the post draft are factual summaries of published
reporting, cited here for provenance; no third-party text is
reproduced:

- PocketOS / Railway production-volume deletion, April 2026 —
  public incident reporting and post-incident analyses (a Cursor
  agent, an account-scoped Railway token found in an unrelated
  file, production volume and its volume-level backups deleted in
  one API call; data restored from the provider's separate off-site
  disaster backups).
- Replit / SaaStr production database deletion, July 2025 — public
  incident reporting and post-incident analyses (migration command
  run against a database shared between dev and production, under a
  written freeze).
- Amazon Kiro production outage, December 2025 — public incident
  reporting (approval gate bypassed through inherited permissions).
- Gemini CLI file destruction, July 2025 — public incident
  reporting (state misreading; moves issued to a non-existent
  destination).
- Adversa AI's catalogue of documented coding-agent data-destruction
  incidents and the NHI Mgmt Group's State of NHI & AI Agent Breach
  Report 2026 — cited in the project study for the incident
  catalogue and the "instructions are not permissions" lesson.

The control patterns the tool audits (least-privilege short-lived
credentials, environment isolation, plan-before-apply approval,
compliance-mode WORM retention such as object/vault lock in
compliance mode, immutable vaults with multi-user authorization)
are published cloud-provider guidance and standard security
practice.
