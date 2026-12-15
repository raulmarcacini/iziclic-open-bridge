# Compliance principles and release gates — draft
Review date: 2026-12-15. This is a technical compliance framework, not legal advice, a legal opinion or a declaration of full LGPD compliance.

## Commitments
Security by design; privacy by default; transparent operations; respect for laws, third-party rights and platform terms. No bypass of authentication, limits, billing or permissions. No automatic approval of external requests.

## Brazilian law
- LGPD, Law 13,709/2018: identify processing purposes and roles; assess applicability and lawful basis (arts. 5–7, 11), necessity and transparency, rights and retention (arts. 15–18), records and responsibilities (arts. 37–39), safeguards and incidents (arts. 46–48). Public GitHub identifiers can be personal data. Approval of a task is not consent under the LGPD.
- International transfers: assess LGPD arts. 33–36 and ANPD Resolution 19/2024; determine whether a transfer occurs, its lawful basis and applicable transfer mechanism before enabling providers for personal data. No assumption that a provider is automatically compliant.
- ANPD Resolution 15/2024: incident assessment and communication where applicable; see INCIDENT-RESPONSE.md.
- Software Law 9,609/1998 and copyright Law 9,610/1998: verify ownership, third-party notices and license compatibility. MIT has been selected for the community edition and the owner has confirmed the rights to license it. Independent legal review remains pending. Private software and data are excluded.
- Marco Civil da Internet, Law 12,965/2014: evaluate internet service obligations if a hosted service is introduced; local software does not establish that no obligations apply.
- Penal Code art. 154-A: no unauthorized access or interference. Use only authorized interfaces and scope.

## Platform and program rules
Review current terms before each new integration (including account type, API permissions, rate limits, data use, geography, retention and commercial use). The public GitHub transport is read-only and does not use tokens; no live integration is validated. Claude instructions are project-local documentation; no live Claude model call is implemented or claimed. Never share individual program benefits as an unauthorized service. No submission until real eligibility evidence and owner authorization exist.

## Release and real-data gates
The owner has approved the MIT license, publication, and the privacy contact. Independent legal and security reviews remain recommended. Before any real personal data use: inventory, controller/processor responsibilities, legal basis, documented retention/deletion, rights channel, appropriate access and encryption controls, vendor review, transfer assessment and incident procedure. Evaluate need for an impact report (RIPD). No certification is claimed.

## Official references
- LGPD: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm
- Software Law: https://www.planalto.gov.br/ccivil_03/leis/l9609.htm
- Copyright: https://www.planalto.gov.br/ccivil_03/leis/l9610.htm
- Marco Civil: https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2014/lei/l12965.htm
- ANPD regulations: https://www.gov.br/anpd/pt-br/acesso-a-informacao/institucional/atos-normativos/regulamentacoes_anpd
- GitHub policies: https://docs.github.com/en/site-policy
- Anthropic legal: https://www.anthropic.com/legal
- Program terms: https://www.anthropic.com/claude-for-oss-terms
