# Architecture

```mermaid
flowchart LR
  U[Employee] --> G[AI gateway]
  G --> Q{Role and quota}
  Q -->|over limit| T1[L1 ticket]
  Q --> P{Policy rules}
  P -->|blocked| T2[L2 ticket + risky log]
  P --> M[PII masking]
  M --> R[RAG: approved knowledge base]
  R -->|no source| T1
  R --> L[LLM provider: offline / Anthropic / OpenAI / Azure OpenAI]
  L --> X[Unmask on user screen]
  G --> A[(Audit log, masked)]
  A --> D[Dashboard + quarterly report]
  X --> C[Connectors: CRM, ERP, calendar, email draft]
  C --> A
  I[Yearly customer inquiries] --> F[FAQ builder] --> V[AI voice agent knowledge file]
```

## Decisions
- One gateway in front of all models, so policy, masking, quotas and logging apply everywhere.
- Answers only from approved sources; the model is not trusted with facts it was not given.
- Provider adapters behind one interface: switching vendor does not change business logic; every switch is checked by the regression eval.
- Logs store masked text only. Usage, latency, tokens, cost, prompt version and ticket are logged per request.
- Connectors to CRM, ERP, calendar and email sit behind the gateway; email is drafted, never sent automatically, and every action is logged with personal data masked.
- RAG parameters are tuned on the test set: 50-word chunks with top-2 retrieval give the same quality as 80 x 3 with less than half the context, so lower cost.
