# Incident response — draft procedure
1. Contain: stop affected operations, isolate compromised components and restrict access. Do not execute untrusted tasks or publish sensitive logs. Revoke exposed credentials through the authorized owner; do not make account changes without authority.
2. Preserve: record detection time, scope, affected versions, evidence, actions and responsible persons in restricted storage. Avoid copying raw personal data unnecessarily. Preserve evidence and do not destroy logs subject to legal obligations.
3. Assess: determine whether personal data were affected, controller/processor roles, type and volume, possible impact, mitigation and whether the incident may cause relevant risk or harm to individuals. Operators promptly inform the relevant controller.
4. Notify: if applicable, the controller communicates to ANPD and affected data subjects within three business days of knowledge that personal data were affected, under ANPD Resolution 15/2024, subject to specific applicable deadlines/exceptions. Document the assessment and decision even when communication is not required. Consult the applicable regulation and legal counsel; do not wait for full forensic certainty when a deadline applies.
5. Recover: correct root cause, test, review permissions and restore only trusted components. Document corrective actions and lessons learned; disclose vulnerabilities responsibly without leaking personal data.
6. Keep incident records for at least five years where required by Resolution 15/2024; apply restricted access, retention and secure disposal. Establish a private reporting channel before public release.

Official guidance: https://www.gov.br/anpd/pt-br/canais_atendimento/agente-de-tratamento/comunicado-de-incidente-de-seguranca-cis
This procedure is not a notification system and has not been tested against a real incident.
