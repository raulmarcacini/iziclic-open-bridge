# Security policy

This is an early development prototype. Do not use with sensitive data or untrusted code. Only registered built-in arithmetic and aggregate sales operations are supported. Use synthetic data in this prototype. The operator and any process with access to the state database are trusted; approval is not a separately authenticated human identity.

Review every task and explicitly approve its full digest; keep the local state database in an operator-controlled directory, do not commit databases, credentials or operational logs. No automatic approval of remote input. The digest is not authentication. Report suspected vulnerabilities privately using this repository's Security > Advisories > Report a vulnerability feature. Do not report vulnerabilities in public issues. Do not include credentials or customer data in reports.

Release checks include secret scanning and dependency/license review. Independent security review and applicable OpenSSF Scorecard checks remain recommended. These checks do not certify security.
