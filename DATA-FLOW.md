# Data flow — 0.2.0-dev
## Offline path (implemented and tested)
Local synthetic JSON -> strict schema and size validation -> preview with complete task digest -> explicit local approval -> SQLite transaction -> registered deterministic calculation -> receipt and result digest -> local display. Replay returns the verified stored receipt. The demo uses temporary state and cleans it up. Ordinary runs use an operator-chosen persistent database with no automatic retention or encryption. No external model, remote computation or telemetry is invoked.

## Optional GitHub path (offline fixture and mocked HTTP tests only)
Operator supplies exact repository, comment, issue and expected author ID -> optional HTTPS GET to api.github.com -> bounded response in memory -> checks source identifiers, edit timestamp and single task block -> preview envelope with source metadata, payload and digest. Response fields not used for validation are discarded from application processing; raw API response is not deliberately stored by the code. GitHub, proxies and OS may retain network metadata. Terminal output is not private by default. No automatic state import, approval or remote write. Fixture output is not proof of a real author.

## Stored data and trust
SQLite: task ID, canonical payload, hash, state, attempts, receipt. No separately persisted GitHub author ID in current state schema. Source metadata may appear in user-saved previews. No centralized collection. Local operator controls database folder and environment; anyone with write access can manipulate state. Hashes verify content, not identity or authorization of a human. Do not treat product identifiers as automatically anonymous. No credentials or sensitive personal information are needed.

## Future path (not implemented)
Agent proposes a structured task -> local review -> independent approval -> authorized execution adapter -> result and audit. Any cloud or model transfer needs a separate data-flow assessment, minimization, lawful basis and provider agreement/terms. No live model or remote compute is claimed.
