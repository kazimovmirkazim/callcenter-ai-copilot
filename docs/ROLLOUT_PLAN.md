# AI development strategy and phased implementation plan

## Project proposal in short
- **Goal**: one approved corporate AI platform instead of personal accounts in public tools.
- **First value**: call center agents answer customer questions from approved sources in seconds; sales and service follow.
- **Guardrails from day one**: roles and quotas, AI usage policy, PII masking, audit log, regression tests before every change.
- **Measure of success**: share of requests answered from approved sources, L1/L2 tickets per 100 requests, risky operations, cost per answered request.

## Phases

| Phase | Weeks | Scope | Exit criteria |
|---|---|---|---|
| 0. Prepare | 1–3 | Policy approved, roles and quotas defined, knowledge base owners named, vendor shortlisted | Policy signed; eval test set of 50+ questions ready |
| 1. Pilot | 4–7 | Call center, 10 users, knowledge-base answers only | Fact recall ≥ 90%, zero PII leaks, weekly feedback |
| 2. Extend | 8–12 | Sales and service; call summary and objection coaching prompts | Adoption ≥ 60% of pilot users weekly; L1 tickets falling |
| 3. Integrate | 13–20 | CRM, ERP, email and calendar integrations; SSO roles | Integration tests pass; audit log complete |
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

## Budget estimate (assumption-based)

Token use comes from the simulated quarter (`logs/usage.jsonl`): on average 147 input and 45 output tokens per answered request.
Prices are the example values in `config/models.json`; replace them with the vendor quote before approval.

| Item | Assumption | Year 1 |
|---|---|---|
| Model usage | 120 users x 15 requests x 250 days = 450,000 requests; 80% small model, 20% large | about 300 USD |
| Hosting of gateway, search index and logs | 1 virtual server + backup | per IT price list |
| Platform licences | per vendor quote after the procurement test (`TOOL_PROCUREMENT.md`) | per quote |
| Training and champions | 2 hours per user, 1 champion per team | internal time |

Model usage is the smallest line: with RAG sending 100 context words instead of 240, the cost per request stays low even when usage grows. The real budget items are licences, hosting and people.
