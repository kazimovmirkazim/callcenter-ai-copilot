# Procurement, testing and deployment of AI tools

## 1. Request
Department submits a business case: problem, users, data classes involved, expected benefit.

## 2. Technical assignment (template for vendors)
- Use case and volumes (requests per day, languages: Azerbaijani, Russian, English)
- Data classes and where data is processed and stored
- Required integrations (CRM, email, calendar, ERP), SSO and roles
- Logging and audit export, admin console, quotas
- Quality: vendor runs our test set; minimum fact recall and zero PII leak
- Pricing model, SLA, support levels, exit and data deletion terms
- NDA and data processing agreement

## 3. Evaluation
1. Run `eval/run_eval.py --provider <vendor>` on the same test set as the current baseline.
2. Compare quality, latency and cost per 1,000 answered requests.
3. Security review: data residency, retention, training on customer data (must be off).

## 4. Pilot and deployment
Pilot with 10 users for 4 weeks -> go/no-go with metrics -> production behind the gateway -> listed as an approved tool.

## 5. Review
Every approved tool is re-evaluated each quarter and after any model version change.
