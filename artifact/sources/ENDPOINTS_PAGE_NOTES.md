# MLPerf Endpoints public page: what the paper takes from it

Source: https://mlcommons.org/benchmarks/endpoints/ retrieved 2026-11-24.
Archived copy: `mlcommons_endpoints_page_2026-11-24.html` (sha256 f32e2874...9e41) and its text dump `.txt`.
Every quote below was string-matched against the archived text.
Cite as a web page (bib key `mlcommons2026endpointspage`, accessed 2026-11-24).

## Quotes and where they go

| Quote (verbatim) | Use in paper |
|---|---|
| "open benchmarking framework that characterizes complete system performance for real world AI inference" | Sec. I / IV lead: the official one-line definition |
| "tests AI performance exactly how it is actually consumed: via live API endpoints" | Sec. I motivation for the HTTP-client boundary |
| "A result is a pareto curve, not a single point. A submission includes at least 7 and at most 32 points. Each point runs for at least 600 seconds." | Sec. IV-F load sweeps (replaces or confirms rules-file citation) |
| "Every point uses the same model, endpoint, and software stack ... Each point may be using a different configuration of the system, e.g., shifting resources from pre-fill to decode. Accuracy is validated for each distinct configuration." | Sec. IV-E declarations and V-B configuration follows load: the design intends per-point reconfiguration |
| Four LoadStairs dimensions: Concurrency, Interactivity ("tokens per second per user"), System Throughput, TTFT P90 | Sec. IV metrics paragraph and the Model view figure caption |
| "Submitters run the benchmark, register their runs, and open a review request. Reviewers file objections, the submitter responds, and the result is published on a fixed cycle once review is complete. Objections to a published result can be raised later and routed through dispute resolution." | Sec. IV / Discussion: the peer-review process (fills the gap left by the missing endpoints_submission_rules.md) |
| "Results are peer reviewed and audited ... and posted on a continuous basis as soon as available." | Rolling cohorts / continuous publication |
| "Every result is marked verified, provisional, or unverified, and labeled Available, Preview, or RDI." | Design-dimension table (status x availability) |
| "The standardized division requires model equivalence and full software disclosure with whitebox transparency." | Division paragraph (Serviced and RDI divisions come from the rules file, not this page) |
| "The rules are set by an open working group that operates by consensus ... The methodology, the rules, and the review process are public." | Governance sentence |

## Cautions

- The page says the current round measures "GPT-OSS 120B, Llama 3.1 8B, and DeepSeek R1". The public v1.0 results cover different models (35B, 552B, largest MoE, 671B reasoning, 120B). Do not cite the page for the model list; use data/raw.
- The page invites "normalize for power consumption (Throughput per Watt)". The paper keeps its position that v1.0 power is a provisioned rating, so per-kW compares provisioned capacity, not energy.
- results.mlcommons.org shows Provisional results that are not in the public results repository. The paper uses only the public repository snapshot (pinned commits in analysis/README.md).
- Status vocabulary differs between the page ("verified, provisional, unverified") and the results site ("Official", "Provisional"). Use the page's terms and note the site's labels once if needed.
