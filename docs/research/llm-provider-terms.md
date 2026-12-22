# LLM and embedding provider terms check (Week 1)

> **Status:** v0.1 · checked 22 Dec 2026 against providers' own pages where possible. Terms change often: re-check before Week 4 (first LLM code) and before release.
> **Question:** which LLM and embedding services can ClausePath use **legally and at US$0**, given that (a) the public demo may be opened by people in the EU, and (b) ClausePath itself must respect data-protection rules (Sri Lanka PDPA from 1 Jan 2027)?

## 1. What ClausePath needs
| Use | Where it runs | Data sent |
|---|---|---|
| Fact extraction (description → profile) | Development + evaluation; **not** in the public demo | Product descriptions (scenario set = synthetic) |
| Explanation wording (optional) | Development + evaluation | Findings + provision text |
| Embeddings for retrieval | Ingestion (once per source version) + query time | Public legal text + short queries |

## 2. Provider comparison
| Provider (free option) | Data use on free tier | Region / audience limits | Free limits (as published) | Fit |
|---|---|---|---|---|
| **Google Gemini API — unpaid quota** | Content submitted on unpaid services is used to provide, improve and develop Google products; human reviewers may read API input and output | **Only paid services may be used for apps available to users in the EEA, Switzerland or the UK**; no apps likely to be used by under-18s; users must be 18+ | Per-model quota | ❌ Public demo · ⚠️ dev only with synthetic data |
| **Groq — Free plan** | Services Agreement: inputs/outputs not used for training unless the customer permits (per secondary summary — confirm in the agreement); Zero Data Retention can be switched on in Data Controls; data located in the US | Check country availability | Example (Dec 2026): 30 requests/min, 1,000 requests/day, 200K tokens/day per model; tighter limits reported from 14 Dec 2026; free-tier models are deprecated often | ✅ Optional comparison model, synthetic data only, ZDR on |
| **Mistral — Experiment (free) plan** | API requests on the Experiment plan **may be used to train** Mistral models; an opt-out exists in the Admin Console (Mistral's own pages are not fully consistent) | — | ~1 request/s per model (secondary source) | ⚠️ Only if opt-out is confirmed; not needed |
| **Cloudflare Workers AI — free allocation** | Zero data retention for Customer Content; not used to train models; model licences of the open models apply | Global | **10,000 Neurons/day** free (e.g. bge-large embeddings ≈ 18,582 Neurons per million input tokens → roughly 0.5M tokens/day) | ✅ **Embeddings** (already in PRD) |
| **Local model via Ollama — e.g. Qwen3 4B/8B** | Nothing leaves the machine | None | Limited by laptop RAM/speed | ✅ **Primary LLM for development and evaluation** |

**Model licence (local):** the Qwen3 family is released under **Apache 2.0** (commercial use, modification and redistribution allowed with attribution). Check each model card before use; avoid models with custom "acceptable use" licences unless reviewed.

## 3. Decision (proposed for PRD v0.5.1)
| Use | Choice | Why |
|---|---|---|
| LLM — development + A/B/C/D evaluation | **Local Qwen3 via Ollama** (pin the exact model tag/digest in the eval config) | $0, no data leaves the machine, reproducible runs, Apache 2.0 |
| LLM — second model for comparison (optional) | **Groq free plan**, Zero Data Retention on, **synthetic scenarios only** | Shows the experiment holds across two models; no training on inputs (confirm) |
| Embeddings | **Cloudflare Workers AI** (ZDR, no training) | Fits the free daily allocation for a small legal corpus |
| Public demo (live) | **Manual path always on** + **"Describe your product" AI extraction via Cloudflare Workers AI** (small instruct model), daily cap + per-IP rate limit + "don't enter personal data" notice + automatic fallback to the manual path | Recruiters can try the AI feature live; zero data retention and no training on inputs; no EEA/UK/CH restriction like Gemini's free tier; the demo still works when the AI service or quota is gone |
| Rejected | Gemini unpaid quota for anything public; Mistral Experiment plan by default | Regional restriction + data use; training by default |

## 4. Rules that follow
1. **Never send real personal data to a hosted free tier.** Evaluation uses the synthetic scenario set only. In the live demo, the only hosted LLM is Workers AI (zero data retention); the page asks users not to enter personal data, and ClausePath does not log raw descriptions.
2. Budget check: a fact extraction is roughly 800 input + 300 output tokens; with an 8B instruct model priced around 4,119 Neurons per million input and 34,868 per million output tokens (Workers AI pricing, Dec 2026) that is ≈ 14 Neurons, so the shared 10,000 Neurons/day covers several hundred demo extractions plus query embeddings. Set the cap well below that.
3. Every hosted call goes through one client module with a provider allowlist, timeouts and a kill switch (`LLM_ENABLED=false` → manual path).
4. Record provider, model ID/digest and terms-check date in every evaluation result file.
5. Re-check these terms before Week 4 and before release; a terms change that adds training on inputs or blocks a region removes that provider.
6. ClausePath's own privacy note (README) states which services see which data.

## 5. To verify before Week 4
- [ ] Groq Services Agreement clause on training (quote it from the agreement itself) and country availability
- [ ] Mistral opt-out for the Experiment plan (if Mistral is ever used)
- [ ] Workers AI text model for the live demo (licence + current Neuron price) and the embedding model chosen + its licence and Neuron cost per million tokens
- [ ] Local model: RAM/speed on his Mac for Qwen3 4B vs 8B; pick one and pin the tag

## Sources
- Google, Gemini API Additional Terms of Service (effective 23 Mar 2026) — ai.google.dev/terms
- Groq, Your Data (Zero Data Retention) — console.groq.com/docs/your-data; Groq Services Agreement — console.groq.com/docs/legal/services-agreement; free-plan limits: Groq rate-limits docs (as summarised by third parties, Dec 2026)
- Mistral Help Center, "How can I try the API for free with the Experiment plan?" and "Can I opt out of my input or output data being used for training?"
- Cloudflare, Workers AI pricing and Data usage pages — developers.cloudflare.com/workers-ai
- Qwen3 model cards (Apache 2.0) — huggingface.co/Qwen; Ollama library
