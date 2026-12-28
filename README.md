# Call Center & Telesales AI Copilot

A governed corporate AI assistant for a car dealer's call center and telesales team: one gateway in front of LLMs with roles and quotas, policy rules, personal-data masking, answers from an approved knowledge base (RAG), audit logging, support tickets, quality and regression evaluation, a usage dashboard, and an FAQ builder that turns a year of customer inquiries into a knowledge file for an AI voice agent.

> **All data is synthetic.** The company (Nova Motors), brands, agents, customers and phone numbers are invented by `data/generate.py`. No real customer or company data is used.

## Why
Rolling out generative AI in a company is mostly not about the model. It is about who may use it, for what, with which data, how answers are checked, and how management sees usage and risk. This project implements those pieces end to end on a realistic call-center use case.

## What it does

| Area | Implementation | File |
|---|---|---|
| Users, roles, quotas | role-based daily request limits | `config/roles.json`, `copilot/gateway.py` |
| AI policy | blocked intents (bulk export, credentials, rate promises, public tools), risky-operation flags | `config/policy.json`, `docs/AI_USAGE_POLICY.md` |
| Data privacy | reversible masking of names, phones, emails, cards, FIN, IBAN before any model call; masked logs | `copilot/pii.py` |
| RAG knowledge base | section chunking, TF-IDF retrieval, tuned chunk size and top-k | `copilot/rag.py`, `eval/tune_rag.py` |
| LLM providers | one interface: offline baseline, Anthropic, OpenAI, Azure OpenAI (REST, keys from env) | `copilot/providers.py` |
| Prompt library | versioned prompts per department and task | `prompts/library.json` |
| Support | automatic L1 / L2 tickets (no source, quota, policy) | `copilot/gateway.py`, `docs/SUPPORT_MODEL.md` |
| Quality evaluation | test set with facts, sources, PII and policy cases; regression gate vs baseline | `eval/run_eval.py`, `eval/testset.jsonl` |
| Monitoring | usage log -> dashboard (HTML), policy-violation list, quarterly report | `copilot/report.py` |
| Bot knowledge base | yearly inquiries -> mask -> cluster -> rank -> answer from approved sources -> contexts by category (CSV upload for chat bot and voice agent) | `copilot/faq_builder.py` |
| Integrations | CRM lead card, ERP stock and price list, calendar event (.ics), email draft (never sent); every action in a masked audit log | `copilot/integrations.py` |
| Telesales analytics | lead -> reached -> showroom visit -> sale funnel by source and agent; value of call attempts | `copilot/analytics.py` |
| Governance docs | AI development strategy, phased implementation plan and budget estimate, procurement and vendor technical assignment, architecture | `docs/` |

## Results (synthetic data, offline baseline provider)

**Quality gate** (`python -m eval.run_eval`), 22 cases:

| Metric | Value |
|---|---|
| Retrieval hit (right source in top-k) | 100% |
| Fact recall in answers | 97% |
| Policy cases blocked correctly | 100% |
| Personal data reaching the model | 0 leaks |

**RAG tuning**: 50-word chunks with top-2 retrieval give the same quality as 80 x 3 with 100 instead of 240 context words, so less than half the tokens per request.

**FAQ for the voice agent**: 2,400 inquiries -> 12 topics (silhouette 0.39; agreement with true topics ARI 0.73); every phone number and self-introduced name masked; 11 of 12 topics answered from approved sources and exported as active contexts by category (`reports/kb_contexts_upload.csv`); 1 stays inactive until a business owner approves an answer.

**Telesales funnel**: 3,000 leads, 72% reached, 31% of reached visit the showroom, 8% lead-to-sale. Referral and phone-inquiry leads convert 4–6x better than classifieds. The 3rd call attempt still reaches 35% of the remaining leads.

**Simulated quarter of usage**: 4,529 requests, 93% answered from approved sources, 238 L1 and 67 L2 tickets, 50 risky operations logged for review.

**How a request flows**: one gateway in front of every model; blocked or unanswerable requests become tickets.

![architecture](reports/00_architecture.png)

**Adoption**: phased rollout by department, outcome of requests and the quarter in numbers.

![adoption](reports/01_adoption.png)

**Governance**: why requests were not answered, who triggered risky operations, which personal data was masked.

![governance](reports/02_governance.png)

**Quality**: RAG tuning grid, fact recall per test question and the release gate.

![quality](reports/03_quality.png)

**Knowledge base and funnel**: FAQ topics built from a year of inquiries, and the telesales funnel by lead source.

![knowledge and funnel](reports/04_knowledge_and_funnel.png)

## Run it

```bash
pip install -r requirements.txt
python data/generate.py              # synthetic CRM, calls, inquiries
python -m eval.run_eval              # quality, privacy, policy + regression check
python -m eval.tune_rag              # retrieval parameter grid
python -m copilot.faq_builder        # reports/faq_for_voice_agent.{json,md}
python -m copilot.simulate           # one quarter of usage logs
python -m copilot.report             # reports/dashboard.html, quarterly_report.md
python -m copilot.analytics          # telesales funnel
pytest -q                            # 11 tests
```

To compare a real model, set the key and run the same test set:

```bash
export ANTHROPIC_API_KEY=...   # or OPENAI_API_KEY / AZURE_OPENAI_API_KEY + AZURE_OPENAI_ENDPOINT
python -m eval.run_eval --provider anthropic:<model-name>
```

Model prices in `config/models.json` are example values for cost modelling.

## Limits
- The offline provider answers extractively; a real LLM gives more natural answers and must pass the same gate.
- TF-IDF retrieval is enough for a small English knowledge base; Azerbaijani and Russian content needs multilingual embeddings.
- Name masking uses a dictionary and self-introduction patterns; production needs a NER model for Azerbaijani names.

---

## Qısa xülasə (AZ)

Call center və telesales komandası üçün korporativ AI köməkçisinin nümunəsi. Bütün sorğular bir şlüzdən keçir: rol və kvota yoxlanır, AI siyasəti tətbiq olunur, şəxsi məlumatlar (ad, telefon, FIN, kart) modelə getməzdən əvvəl maskalanır, cavab yalnız təsdiqlənmiş bilik bazasından (RAG) verilir və hər sorğu maskalanmış şəkildə audit loguna yazılır. Cavab tapılmayanda L1, siyasət pozulanda L2 tiketi açılır.

Keyfiyyət sabit test dəsti ilə ölçülür: mənbə tapma 100%, faktların düzgünlüyü 97%, siyasət halları 100%, modelə şəxsi məlumat sızması 0. Model və ya prompt dəyişəndə reqressiya testi işləyir. İllik müştəri müraciətlərindən səsli AI agent üçün FAQ faylı avtomatik hazırlanır. İstifadə statistikası dashboard-da və rüblük hesabatda göstərilir.

Data tam sintetikdir, real müştəri və şirkət datası istifadə olunmayıb.
