---
candidate_name: "Meenal"
github_repo: "https://github.com/meenalmeenal/ERP_Assistance/tree/main"
llm_models: ["Groq openai/gpt-oss-20b (triage, solutions, dev fixes)"]
embedding_model: "none"
retrieval: "BM25 top 5 + error-code boost + module-note injection"
storage: ["JSON files (.index/index.json)"]
extensions_built: []
avg_cost_usd_per_ticket: 0.0004
p95_latency_seconds: 1.78
---

# Report

## 1. Summary
I built a dependency free ERP ticket assistant using BM25 retrieval,deterministic regex rules with Groq as the LLM. Its strongest aspect is would be it's reliablity witha lightweight LLM because of citation grounding,evidence based confidence and PII masking for privacy,and developer fix isolation without any external package.

## 2. Architecture
```mermaid
flowchart TD
  T["New Ticket"] --> R["BM25 + Module Note Injection"]
  R --> A["LLM Triage (public data only)"]
  A --> G["Deterministic Rules + Confidence"]
  G -->|solvable=false| M["visibility: manual"]
  G -->|tech=false| D["visibility: direct"]
  G -->|tech=true| DF["LLM DevFix (private data)"]
  DF --> TR["visibility: technical_restricted"]
  M --> V["access.view allow list"]
  D --> V
  TR --> V
```

Following ticket T-20003 (two order numbers from one save, submitted under finance):
1. Personally Identifiable Information are masked before calling the AI, search matches save, browser, and 9.2.6 to find T-10043 and loads finance note.
2. The first AI step sees only public text (the private fix is hidden). It sets the module to sales, marks it solvable, requests a developer, and cites T-10043.
3. Python rules set confidence from the match scorecitation presence and clarity, replace the public reply with a safe escalation message, and call a second AI step with the private fix from T-10043.
4. The view command shows the technical fix only to the assigned developer.

Chose this two step split over one AI call so private fixes cannot enter the public step.

## 3. How it decides
- Can AI handle it (R1): The AI marks support issues as solvable, even when the knowledge base lacks an answer. Training, new features, reports, pricing, licences, or hardware requests go to a person. Any runtime error also falls back to a person.
- Is the ticket clear (R2): The AI marks a ticket unclear if it is vague, says a needed sample or detail is unavailable, or fits multiple causes equally, ignoring missing document numbers. Unclear tickets list missing items, suggest a rewrite, cap confidence at 0.4, and ask for those details first.
- Does it need a developer (R4): A developer is needed if the AI sees a crash, stuck job, corruption, or bug, or if a strongly matching cited past ticket (score at least 0.7) was resolved by a developer. Non solvable tickets never go to a developer.
- Who sees what (R5): Privacy is enforced in Python at four layers, never by prompts alone. Incoming emails, phones are masked before leaving to the model. Indexing strips developer fixes and technical note lines (database, SQL, patches, restarts) from public data so the first AI step never sees them. For developer tickets, Python replaces the public answer with a fixed escalation message. Finally, the view step reveals the technical fix only when role is developer and user matches the assigned developer, ignoring ticket text.

## 4. Finding the right sources
All 60 past tickets and 5 module notes are stored in a local JSON index and searched using BM25 keyword scoring without common stop words. The search returns the top 5 matches and adds a 0.5 score boost (capped at 1.0) whenever an error code in the ticket matches a stored document. Because short tickets can outrank longer notes, the system also adds the module notes for both the portal-selected module and the top search hit's module. Returned citations are filtered to retrieved IDs only, and the top past ticket is automatically added if its score is at least 0.35.

Chose BM25 with an error code boost and module injection over plain substring matching or vector embeddings because exact error codes drive ERP lookups and JSON files keep setup instant with no dependencies.

## 5. Techniques and why
| Technique | Simpler option | Why I chose it | Evidence |
| --- | --- | --- | --- |
| Public/private index split, PII masking, and allow-list viewer | Prompt only redaction | Masks personal details before API calls and blocks developer fixes from public AI steps or non assigned viewers | T-20003 ; unseen emails, phones masked |
| BM25 search with 0.5 error code boost | Plain substring search | Ranks exact error codes above general word overlap | T-20001 cited T-10029, T-20014 cited T-10049 |
| Inject portal and top hit module notes | Top 5 search results only | Keeps module guidance visible even when short tickets score higher | T-20006 cited MOD-FINANCE, T-20010 cited MOD-HR_PAYROLL |
| Evidence based confidence formula | AI self reported confidence | Ties the score to retrieval strength, citations, and clarity | T-20018 capped at 0.2 with no citations |
| History override at 0.7 match score | AI only developer routing | Prevents missed escalations when matching past tickets needed a developer | 1.0 technical routing F1 across 20 tickets |

## 6. Results
| Metric | Value on practice_tickets |
| --- | --- |
| solvability_accuracy | 0.95 |
| clarity_f1 | 0.5714 |
| technical_routing_f1 | 1.0 |
| citation_hit_rate | 0.8667 |
| avg_cost_usd_per_ticket | 0.0004 |

Three practice tickets the system got wrong:
1. T-20005 (citation): Cited MOD-PROCUREMENT instead of T-10047.T-20005 has no error code and says "buying upload" / "product numbers , while T-10047 uses error code PRC-CAT-011 etc, BM25 missed T-10047, so the AI fell back to the injected procurment note.Fix - Add hybrid keyword + embedding search or domain synonyms.
2. T-20009 (citation): Cited T-10009 instead of MOD-Procurment. Both T-20009 and T-10009 share error code PRC-GR -055 so the +0.5 boost pushed T-10009 above 0.35 and auto cited it even though T-10009 is the opposite case. Fix : Check Ticket intent/aaction before auto citing solely on error code 
3. T-20003 (clarity): Correctly cited T-10043 but marked unclear instead of clear even though it gives the action symptom and version, the AI still asked for missing details.FIX: in ANALYSE so tickets with a specific symptom and version aren't marked unclear just for lacking an error code

## 7. Limitations and next steps
Limitations: BM25 missed tickets that use diffrent terms from the KB(citation hit rate 0.8667),Clarity struggles whrn tickets lack an error code or KB match(clarity f1 0.5714) , Past tickets are truncated at 900 chars,Evaluation sleeps 20 seconds per ticket for groq free tier (excluded from 1.78 p95 latency)

Next week: I would add hybrid keyword plus embedding search, send past tickets without 900 char truncation, add simple missing-detail phrase checks, and test against adversarial prompt injections.

Assumptions: Any single matching past ticket or module note counts as grounded support, unassigned developers should see the same generic summary as support staff, and evaluation runs assume free-tier rate limits.
