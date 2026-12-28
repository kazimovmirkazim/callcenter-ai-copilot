# AI usage policy (template)

Applies to every employee who uses AI tools for company work. Enforced technically by the gateway (`copilot/gateway.py`, `config/policy.json`).

## 1. Approved tools only
Company information may be entered only into AI tools on the approved list. Public chatbots and browser extensions are not approved. A new tool is approved through the procedure in `TOOL_PROCUREMENT.md`.

## 2. Data classes
| Class | Examples | Allowed in the approved assistant |
|---|---|---|
| Public | brochures, published prices | yes |
| Internal | scripts, playbooks, FAQ | yes |
| Confidential personal | names, phones, FIN codes, card numbers | only masked automatically, never stored unmasked in logs |
| Restricted | passwords, API keys, full customer exports | never |

## 3. Personal data
The gateway masks personal data before any request leaves the company and restores it only on the user's screen. Logs keep only the masked text.

## 4. Prohibited uses
Bulk export of customer data, handling credentials, promising prices or interest rates, and moving company content to non-approved tools. Such requests are blocked, logged as risky and reviewed weekly.

## 5. Human responsibility
AI output is a draft. The employee remains responsible for what is sent to a customer.

## 6. Monitoring
Usage, blocked requests and risky operations are monitored on the dashboard and reported quarterly to management (`reports/quarterly_report.md`).

## 7. NDA
Employees and vendors sign an NDA. Vendors receive only masked or synthetic data during testing.
