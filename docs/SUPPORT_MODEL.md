# Support and escalation model

| Level | Who | Handles | Target response |
|---|---|---|---|
| L1 | Team leads / AI champions | how-to questions, prompts, missing answers, quota increases | 4 working hours |
| L2 | AI platform team | wrong answers, access and roles, integrations, policy blocks | 1 working day |
| Vendor | Model / platform vendor | outages, model defects | per SLA |

The gateway opens tickets automatically: `L1-...` when no approved source answers or the quota is reached, `L2-...` when a policy rule blocks a request. Each ticket carries the masked question and the reason, so it can be triaged without seeing personal data.

## Weekly routine
1. Review risky operations (`reports/policy_violations.csv`) with department heads.
2. Turn frequent L1 "no source" topics into approved FAQ answers.
3. Check the dashboard: adoption, answered share, latency, cost.
