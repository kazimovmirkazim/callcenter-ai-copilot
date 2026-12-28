# Phased rollout plan for the corporate AI platform

| Phase | Weeks | Scope | Exit criteria |
|---|---|---|---|
| 0. Prepare | 1–3 | Policy approved, roles and quotas defined, knowledge base owners named, vendor shortlisted | Policy signed; eval test set of 50+ questions ready |
| 1. Pilot | 4–7 | Call center, 10 users, knowledge-base answers only | Fact recall ≥ 90%, zero PII leaks, weekly feedback |
| 2. Extend | 8–12 | Sales and service; call summary and objection coaching prompts | Adoption ≥ 60% of pilot users weekly; L1 tickets falling |
| 3. Integrate | 13–20 | CRM, email and calendar integrations; SSO roles | Integration tests pass; audit log complete |
| 4. Scale | 21+ | All departments; quarterly reporting; cost optimisation | Quarterly report to management; cost per answered request on target |

## Roles
- AI platform lead: plan, architecture, vendors, budget, reporting.
- Junior AI specialist: prompt library, test sets, L2 tickets, dashboard refresh.
- Department knowledge owners: approve FAQ answers and documents.
- IT security / DPO: policy, access reviews, incident handling.

## Risks and controls
| Risk | Control |
|---|---|
| Wrong answers | answer only from approved sources; regression eval before every change |
| Personal data leakage | automatic masking; leak test in CI; masked logs |
| Low adoption | champions per team; prompt library; short training |
| Cost growth | quotas per role; routing to a smaller model; RAG tuned to send less context |
