---
candidate_name: "Meenal"
github_repo: "https://github.com/meenalmeenal/ERP_Assistance"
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
i built a dependency free ERP ticket assistant that uses BM25 for retrieval,rule based python logic with Groq as the LLM. Its strongest aspect is would be it's reliablity witha lightweight LLM because of citation grounding,evidence based confidence and PII masking for privacy,and developer fix isolation without any external package.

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

After ticket T-20003 (two order numbers on one save, submitted under finance):
1. PII is masked before calling AI, matching save, browser, 9.2.6 finds T-10043 loads finance note.
2. First AI step sees only public text (the private fix was hidden), sets the module to sales, marks the issue solvable, requests a developer and mentions T-10043.
3. Python rules sets confidence based on match score, the presence and ticket clarity, replaces the public reply with a safe escalation message, and calls a second AI step using the private fix from T-10043.
4. View command only shows the technical fix to the assigned developer.

This is done in two separate steps instead of one AI call to prevent private fixes from being shared in the public step.

## 3. How it decides
- Can AI handle it (R1): AI can mark an issue as something that can be resolved, even if the knowledge base doesn't have an appropriate support response. Any ticket that deals with training, features, reports, pricing, licences, or hardware needs to be escalated. If something happens at runtime or an error occurs, the ticket will always be escalated to a person.
- Is the ticket clear (R2):Tf the ticket is vague or small detail is unavailable or multiple causes fit equally, the AI can say this ticket is unclear. AI will list any missing items in the ticket and also provide a suggestion to rewrite it or request further details first.
- Does a developer get involved (R4): A developer is involved if the AI encounters a crash, stuck process, corruption, or error, or if a relevant bug is associated with at least a 0.7 match with the current bug, and was resolved by a developer. Non resolvable tickets never get sent to a developer.
- Who sees what (R5): Privacy in layered in 4 steps. PII masking helps before giving it to AI. For indexing all the developer fixes are stripped out from public records such that the AI step one does not get this info.For developer ticket python replaces solution with fixed escalation text to avoid any leak. At viewing stage only develpoers can see bugs if assigned independent of ticket text

## 4. Finding the right sources
I maintain all of 60 previous tickets and 5 module notes in a local JSON index, and use BM25 to perform searches of these with keyword scores, excluding common stop words.The search results are the top 5 and any matching error code in the ticket compared to an error code in stored document will give that doc a  boost of 0.5.I also include the module notes for the portal selected module, and the top search results module note,citations are restricted to retrival ID, if top past ticket is scored at least 0.35 it is atumatically addedd as a citation

I chose BM25 and error code boosts and injection of module information, instead of simple substring searches or embeddings because exact error code drives ERP lookups,and JSON+BM25 keeps 65 docs setup fast. 

## 5. Techniques and why
| Technique | Simpler option | Why I chose it | Evidence |
| --- | --- | --- | --- |
| Public/private index split, PII masking, and allow-list viewer | Prompt only redaction | Masks personally identifiable information before llm calls and blocks developer fixes to be viewed by unauthorized people | T-20003 : unseen emails, phones masked (tested on sample string) |
| BM25 search with 0.5 error code boost | Plain substring search | exact error codes are ranked above general words | T-20001 cited T-10029, T-20014 cited T-10049 |
| Inject portal and top hit module notes | Top 5 search results only | Even if short tickets scroe higher it keeps model guidance relevant | T-20006 cited MOD-FINANCE, T-20010 cited MOD-HR_PAYROLL |
| Evidence based confidence formula | AI self reported confidence | makes the retrical strnghth citations and clarity worke together to score | T-20018 capped at 0.2 with no citations |
| History override at 0.7 match score | AI only developer routing | makes sure no escalation is missed while matching past tickets if they need a developer | 1.0 technical routing F1 across 20 tickets |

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
Limitations: BM25 missed tickets that use diffrent terms from the KB(citation hit rate 0.8667),Clarity struggles whrn tickets lack an error code or KB match(clarity f1 0.5714) , Past tickets are truncated at 900 chars,Evaluation sleeps 20 seconds per ticket for groq free tier (excluded from 1.78 p95 latency),results vary slightly between LLM runs.current REgex only cover emails and Indian phone numbers(names and addresses are not masked).(Missed 1 solvablity in evaluate but 20/20 on recheck)

Next week: I would add hybrid keyword plus embedding search, send past tickets without 900 char truncation, add simple missing-detail phrase checks, and test against adversarial prompt injections.

Assumptions: Any single matching past ticket or module note counts as grounded support, unassigned developers should see the same generic summary as support staff, and evaluation runs assume free-tier rate limits.
