# Iziclic Open Bridge

Development prototype (0.2.0-dev). MIT-licensed community edition. Early development prototype; not production-ready.

A small, local-first task orchestration core for reviewing a task, explicitly approving its entire canonical payload, executing only registered operations, and recording verifiable results.

## Quick start

Requirements: Python 3.10+ (currently tested on Windows with Python 3.14.5). No third-party packages, accounts, API keys or network access are required for this prototype.

From this directory:

    python -B demo.py
    python -B -m unittest discover -s tests -v

The demo creates an isolated temporary database, checks refusal before approval, executes a synthetic sum-of-squares job, and confirms replay returns the existing receipt. The database is removed when the demo finishes. Expected result: 332833500.

For manual use, run `python bridge.py preview examples/sum-squares.json`, review the exact task and copy its SHA-256 digest. Initialize a database with `python bridge.py init state.sqlite`, then explicitly approve with `python bridge.py approve state.sqlite examples/sum-squares.json --sha256 DIGEST` (replace DIGEST). Run with `python bridge.py run state.sqlite examples/sum-squares.json`. Inspect state with `python bridge.py status state.sqlite demo-001`.

## Design and limits

Strict JSON schema; bounded input; no arbitrary commands; local explicit approval; transactional SQLite state; two explicit attempts; deterministic receipts; repeat requests return the original verified receipt. Preview is read-only and does not check approval. The examples execute built-in arithmetic and sales summaries, not agent-provided code. The demo's automatic approval is ONLY for the known synthetic fixture; do not use it to approve untrusted tasks.

Trust boundary: the local operator, Python runtime, database directory and OS are trusted. SHA-256 is an integrity digest, not a signature or proof of identity; an attacker who controls local storage is outside this prototype's guarantees. Crashes can roll back an attempt; the current operation has no external side effects. External adapters need a separate durable submission/reconciliation design. The project is not a sandbox, remote execution service, or production-ready integration. The read-only public GitHub transport is implemented and tested with synthetic fixtures and mocked HTTP responses. Claude Code project guidance is included in CLAUDE.md, but live model integration is not yet tested. Codex and Kaggle adapters are not yet implemented. No third-party adoption is claimed.

The community edition uses the [MIT License](LICENSE). This license covers only the software and associated documentation in this edition, not unrelated proprietary systems, third-party rights or trademarks. See SECURITY.md for private vulnerability reporting and PRIVACY.md for privacy inquiries.


## GitHub import (preview only)

Offline, using a synthetic response:

    python -B github_transport.py example-owner/example-bridge 123 7 42 --fixture examples/github-comment.json

For a real public repository, supply its exact owner/repo, comment ID, issue number and expected numeric author ID (chosen independently by the operator). The comment must contain only a single JSON task between OPEN_BRIDGE_TASK_V1_BEGIN and OPEN_BRIDGE_TASK_V1_END. Live mode uses unauthenticated HTTPS GET, no redirects, no private repositories. The response is a preview envelope, not an approval. Review source and payload and save only the task object to a local file before following the manual approval flow above. Offline fixtures are explicitly unverified; never treat them as evidence of a real author. Source metadata is not currently persisted in the state database. Public GitHub comments must never contain secrets or sensitive data.

Claude Code users can review CLAUDE.md for project-level guidance; it does not grant any permissions or prove a live model connection.

## Small-business example

    python -B demo_sales.py

This offline demonstration imports a fixed synthetic GitHub comment, refuses execution without approval, approves only the known example, calculates aggregate product revenue in integer cents, verifies the receipt and prevents duplicate execution. Expected: BRL 19,450.00, 250 units, product-b highest revenue. No real business data or model invocation. Sales tasks contain a currency (BRL/USD/EUR) and 1–100 distinct product rows with units and unit price in minor currency units. No customer fields. Do not place sensitive data in public comments or send it to models. The demo is not a production data pipeline.

For Claude Code, open the project directory and review CLAUDE.md. Ask Claude to preview examples/sales-summary.json, explain the proposed operation and stop before approval. An operator can then separately approve the exact digest using bridge.py. The operator must retain control of the approval command and database; a shared OS identity is not a hard security boundary. Live model invocation is pending.

## Responsible use and data protection

See [Privacy](PRIVACY.md), [Acceptable use](ACCEPTABLE-USE.md), [Compliance](COMPLIANCE.md), [Data flow](DATA-FLOW.md), and [Incident response](INCIDENT-RESPONSE.md). The development prototype is for synthetic data only; these documents are not a certification or legal opinion. The usage guidelines do not add restrictions to the MIT copyright license.
