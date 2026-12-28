# Quarterly AI usage report (synthetic data)

- Requests: 4,529 from 7 users; 93% answered from approved sources.
- Support tickets: 238 Level 1 (no approved source, quota) and 67 Level 2 (policy).
- Risky operations logged for review: 50 (bulk export, credential, external tool requests).
- Personal values masked before reaching a model: 1,205. Leaks found in evaluation: 0.
- Model cost this quarter: $0.0 (offline baseline; see config/models.json for paid-model scenarios).

## Recommendations

1. Add approved answers for the top escalated topics (see reports/faq_for_voice_agent.md).
2. Review the risky operations list with the department heads.
3. Re-run eval/run_eval.py before every prompt or model change.