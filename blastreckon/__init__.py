"""blastreckon — a blast-radius certification tool for agent deployments.

Audits a described agent deployment posture (credential scopes,
environment separation, backup immutability, destructive-action path)
and simulates a destructive-intent battery against it on a local
fixture cloud, issuing a certification verdict with exact counts.

The fixture cloud is an in-process model. This package contains no
network code, no cloud SDK, no credentials, and no capability against
any real account.
"""

__version__ = "1.0.0"
