# Graph24

**A Game of 24 benchmark for LLM reasoning and agentic workflows with LangGraph.**

Graph24 compares four language-model workflows with an exact search algorithm across all 495 four-digit puzzles. Each puzzle asks the solver to make 24 using every supplied digit exactly once.

The research question is how much self-reflection, arithmetic feedback and retries improve reasoning accuracy, and what those improvements cost in tokens and execution time. The implementation uses Python, LangGraph and the OpenAI Responses API.

[Full benchmark report](results/full/report.md) · [Results CSV](results/full/summary.csv) · [Installation](#installation) · [License](LICENSE)

## Measured results

Using the pinned `gpt-4.1-mini-2025-04-14` model, verifier-guided iteration raised final accuracy from **6.26% to 12.73%** relative to direct inference. The iterative graph got 35 puzzles right that direct inference missed and missed three that direct inference got right. Among the two-call policies, providing arithmetic feedback yielded 54 correct final answers, compared with 35 for self-reflection. [Full report with five figures](results/full/report.md) · [Machine-readable summary](results/full/summary.csv)

| Method | First correct | Final correct | Final accuracy | Mean submissions | Mean latency | Est. USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct LLM | 31 | 31 | 6.26% | 1.00 | 0.572 s | 0.028793 |
| Self-reflection | 32 | 35 | 7.07% | 2.00 | 1.414 s | 0.080508 |
| Verifier tool | 35 | 54 | 10.91% | 2.00 | 1.220 s | 0.072486 |
| Iterative graph | 29 | 63 | 12.73% | 3.75 | 2.478 s | 0.170000 |
| Exhaustive search | 495 | 495 | 100.00% | 1.00 | 0.0028 s | 0 |

### Accuracy

![Final accuracy on all 495 puzzles](results/full/figures/accuracy.png)

### Cost and latency

| Accuracy versus API cost | Accuracy versus execution latency |
| --- | --- |
| ![Accuracy versus API cost](results/full/figures/accuracy_cost.png) | ![Accuracy versus execution latency](results/full/figures/accuracy_latency.png) |

### Iterations and failures

| Accuracy by submission | Final failure categories |
| --- | --- |
| ![Performance across iterations](results/full/figures/iterations.png) | ![Final failure distribution](results/full/figures/failures.png) |

Download the vector figures for research use. [Accuracy](results/full/figures/accuracy.pdf) · [Cost](results/full/figures/accuracy_cost.pdf) · [Latency](results/full/figures/accuracy_latency.pdf) · [Iterations](results/full/figures/iterations.pdf) · [Failures](results/full/figures/failures.pdf)

The iterative graph recovered 34 of its own 466 initially incorrect answers. Its most frequent final failure was using the wrong digits or multiplicities (338 puzzles). It identified just one of the 91 impossible puzzles. Exact search returned 404 verified expressions and correctly classified all 91 impossible cases.

The study recorded 4,332 model responses, 541,941 input tokens, 84,382 output tokens and **$0.351788 estimated API cost**. Measured policy execution totaled 46.9 minutes, including the pilot. An API timeout interrupted collection after 313 complete puzzles. The run resumed from its local journal. The duration excludes the interruption and the cost covers responses with recorded usage. [Submission history](results/full/attempts.csv) · [Full trial data](results/full/trials.json)

## The experiment

Given four digits drawn with repetition from 1 through 9, construct a binary expression whose leaves use each digit exactly once and whose value is 24. The operations are addition, subtraction, multiplication and division. Intermediate results may be negative or fractional, and every divisor must be nonzero. A system can also submit `IMPOSSIBLE`.

For example, `8/(3-8/3)` solves `3, 3, 8, 8`. Scoring with rational numbers preserves the exact intermediate value of one third. The unordered population with repetition has $\binom{9+4-1}{4}=495$ puzzles. The reference run found 404 with a solution and 91 without one. Each row includes a checkable witness or an impossibility claim. [Reference data](results/reference/trials.csv)

| Method | Information available to the policy | Model calls per puzzle |
| --- | --- | ---: |
| Direct LLM | Digits and rules, one answer | 1 |
| Self-reflection | Its own previous answer and a request to check the digits and arithmetic | 2 |
| Verifier tool | Its previous answer and the result of a local arithmetic check | 2 |
| Iterative graph | Every previous submission and its verifier feedback | 1–4 |
| Exhaustive search | Exact rational pair reductions over the four digits | 0 |

Self-reflection and the verifier tool have the same two-call budget. Both submit a second answer even when the first succeeds. This permits measuring regressions as well as repairs. The iterative policy stops on the first verified expression or after four submissions. Only the post-run grader can certify an impossibility claim.

### Five-puzzle pilot

The December 2026 pilot used the pinned `gpt-4.1-mini-2025-04-14` snapshot. Each model policy solved the same two of five puzzles. Across the three revision policies, none of the nine initially incorrect answers became a correct final answer. On this sample, additional calls increased cost without improving final accuracy.

| Method | First correct | Final correct | Mean submissions | Mean latency | Input / output tokens | Est. USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct LLM | 2/5 | 2/5 | 1.0 | 0.858 s | 450 / 66 | 0.000286 |
| Self-reflection | 2/5 | 2/5 | 2.0 | 1.324 s | 1,054 / 243 | 0.000810 |
| Verifier tool | 2/5 | 2/5 | 2.0 | 1.223 s | 1,127 / 131 | 0.000660 |
| Iterative graph | 2/5 | 2/5 | 2.8 | 1.787 s | 1,976 / 203 | 0.001115 |
| Exhaustive search | 5/5 | 5/5 | 1.0 | 0.0011 s | 0 / 0 | 0 |

The pilot consumed 4,607 input and 643 output tokens over 39 Responses API calls. Its estimated cost was $0.002872. Weighting the pilot’s per-method costs by the full population’s solvability mix projected $0.280752 for the remaining 490 puzzles. The high-use scenario assumed all 4,410 remaining calls consumed 512 uncached input and 128 output tokens each, for $1.806336. [Pilot records](results/pilot/trials.json) · [Cost projection](results/pilot/estimate.json)

## Installation

Use Python 3.12 or 3.13 with the pinned dependencies. Run these commands from the repository root.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -c requirements.lock -e '.[dev]'
pytest -q
graph24 reference --run-dir runs/study
```

The reference command generates the full local benchmark, its machine-readable tables and its figures without an API credential. For an individual puzzle, the package also exposes the reference policy and the independent verifier.

```python
from graph24.search import search
from graph24.verification import check_expression

digits = (3, 3, 8, 8)
answer = search(digits)
assert check_expression(digits, answer).code == "valid"
```

### OpenAI configuration

The CLI reads `OPENAI_API_KEY` from the process environment or a local dotenv file. Environment variables take precedence. The default file is `.env` in the working directory. Pass `--env-file /path/to/project.env` to reuse another project’s configuration. The file containing the key is ignored by Git. [Configuration template](.env.example)

```bash
cp -n .env.example .env
# Set OPENAI_API_KEY locally if your shell does not already provide it.
graph24 check
graph24 pilot --seed 24 --run-dir runs/study
graph24 estimate --seed 24 --run-dir runs/study
```

`check` retrieves model metadata. A completed pilot also verifies inference access. The client uses the official Python SDK, sends stateless requests with `store=False`, selects the standard service tier and records the model ID returned by the service. [OpenAI Python SDK](https://github.com/openai/openai-python) · [Responses API](https://developers.openai.com/api/reference/resources/responses/methods/create)

Set `OPENAI_MODEL` to change the model. For a different model family, set the three standard USD prices per million tokens shown in the template. `GRAPH24_TEMPERATURE=default` omits temperature for models with different sampling controls. `GRAPH24_MAX_OUTPUT_TOKENS` sets the output allowance per call. Changed experimental settings require a new run directory. OpenAI lists **January 14, 2027** as the shutdown date for the snapshot used in this study. [Model and prices](https://developers.openai.com/api/docs/models/gpt-4.1-mini) · [Deprecation schedule](https://developers.openai.com/api/docs/deprecations)

### Run or reproduce the study

```bash
# Display the estimate and stop for approval.
graph24 full --seed 24 --run-dir runs/study

# Start the paid run after reviewing and approving the estimate.
graph24 full --seed 24 --run-dir runs/study --approve-full

# Rebuild the analysis offline from a completed export.
graph24 analyze runs/study/full
```

The local SQLite journal stores each returned model proposal and each completed trial. Using the pilot’s run directory for the full study reuses those measurements. Restarting the same command after an interruption replays committed responses. A timeout after the provider accepts a request can leave an unrecorded charge. Transport errors stop collection so they can be investigated before resuming. SDK-level automatic retries are disabled.

The repository includes the public exports. A fresh checkout starts a new local journal for independent replication. The run manifest contains the ordered puzzle IDs, seed, protocol source digest, Python and package versions, model settings, rate card and timestamps.

## Architecture

One measured iterative trial illustrates what the graph changes. On `2, 4, 4, 6`, the model first submitted `6 / (4 / (4 - 2))`. The verifier returned the exact value 3. On the fourth submission the model produced `(6 / 2) * (4 + 4)`, which passed both the tool check and independent grading. The submission history for puzzle `2446` is in the [attempt-level data](results/full/attempts.csv).

```mermaid
flowchart LR
    P["495 digit multisets"] --> S["Seeded sample and method order"]
    S --> G["Four LangGraph policies"]
    G <--> A["OpenAI Responses API"]
    G <--> V["Arithmetic verifier tool"]
    S --> R["Pair-reduction search"]
    P --> O["Subset-DP truth labels"]
    G --> E["Independent grading of every submission"]
    R --> E
    O --> E
    E --> D["Trial records and paired comparisons"]
    D --> F["CSV, JSON and figures"]
```

The verifier parses the submitted expression, accepts the allowed binary operators, checks the digit multiset, and evaluates the result with Python’s `Fraction`. A wrong value yields exact feedback such as “the expression equals 18.” An impossibility claim receives a message explaining the verifier’s scope. The tool is a deterministic LangGraph node, so its invocation and call budget are reproducible. [Verifier](src/graph24/verification.py) · [Workflow definitions](src/graph24/workflows.py)

```mermaid
flowchart LR
    S([Start]) --> D[Draft]
    D --> V[Verify latest submission]
    V --> Q{Verified or four submissions?}
    Q -->|Yes| E([End])
    Q -->|No| R[Revise using feedback history]
    R --> V
```

Graph state contains the digits, ordered model submissions, verifier messages and the latest verification flag. Direct inference terminates after the draft. The reflection graph routes through a review node, and the tool graph routes through verification and one revision. Ground-truth labels enter during sampling and grading. All model inputs are constructed exclusively from the policy state. [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)

### Two exact algorithms

The reference solver selects two remaining terms, applies a legal operation, and recurses on the shorter list. It explores both orders of subtraction and division and keeps an expression witness. Any legal binary expression can be reduced in this way by evaluating one pair of sibling leaves at a time. Exhausting the tree therefore establishes impossibility.

A separate label oracle constructs reachable rational values for every nonempty subset of **digit positions**. For each split $S=A\cup B$ into disjoint, nonempty children, it combines every value in $V(A)$ with every value in $V(B)$ under all legal operations. The puzzle is solvable exactly when $24\in V(S_{\mathrm{all}})$. This implementation computes labels without generating an expression. The integration suite checks all 495 labels against the reference policy and reparses every returned witness. [Subset oracle](src/graph24/puzzles.py) · [Reference solver](src/graph24/search.py)

## Experimental controls and metrics

- **Sampling.** A seeded shuffle without replacement supplies four solvable puzzles and one impossible puzzle to the pilot. The remaining puzzles keep their shuffled order. All five methods receive the same four digits in canonical order. Within each puzzle, a separate seeded shuffle determines method order.
- **Inference.** The four model policies make independent first calls with identical task instructions and digit prompts. The snapshot, temperature (0), maximum output length (128 tokens), service tier and format instructions stay fixed. Every call starts a fresh Responses request. There are no demonstrations or reference answers in the prompts.
- **Accuracy.** A valid expression earns one point. `IMPOSSIBLE` earns one point exactly when the oracle proves the puzzle unsolvable. Overall accuracy includes both strata. The summary gives each stratum’s accuracy and denominator.
- **Retries.** First-attempt success scores the initial submission. Final accuracy scores the latest submission at termination. Conditional recovery divides the number of initial misses ultimately corrected by the number of initial misses actually retried. Regressions count initially correct submissions that end incorrectly. An undefined rate is blank in CSV and `null` in JSON.
- **Iteration curves.** At submission $k$, a terminated trial retains its last answer. A method’s curve ends at its largest observed submission count. One search result counts as one submission. Its internal tree expansions incur zero model calls.
- **Paired comparisons.** Each method’s wins and losses are counted against the direct answer on the same puzzle. The accuracy difference is $(\mathrm{wins}-\mathrm{losses})/n$. The exporter requires a completed block for every selected puzzle.
- **Tokens and cost.** Input and output counts come from the API’s usage fields. The calculation charges cached input at its own rate. With counts $I,C,O$ and per-million prices $p_i,p_c,p_o$, estimated USD equals $((I-C)p_i+Cp_c+Op_o)/10^6$. Missing usage propagates as unknown. The study uses $0.40 input, $0.10 cached input and $1.60 output per million standard text tokens. [Rate card](https://developers.openai.com/api/docs/models/gpt-4.1-mini)
- **Latency.** A monotonic clock measures one policy execution per puzzle, including verifier work, network round trips and response checkpoints. Sampling, truth labeling, final grading and plotting occur outside the timer. A resumed trial adds the original duration of replayed API calls. Local search is timed around the search function.
- **Failures.** The grader records one terminal reason per miss, including an incorrect value or digit multiset, invalid syntax, division by zero, a false impossibility claim, empty output, refusal or incomplete response. Every individual proposal is also available for inspection.

## Artifacts

| File in a completed run | Contents |
| --- | --- |
| `report.md` | Paired results, accuracy by solvability, resource use, failure counts and all five plots |
| `manifest.json` | Protocol, model, rate card, environment versions and ordered sample |
| `trials.json` | Every method–puzzle result and its ordered submissions |
| `trials.csv`, `attempts.csv` | Flat problem-level and submission-level measurements |
| `summary.csv`, `summary.json` | Accuracy, recovery, tokens, cost, latency, failures and paired effects |
| `estimate.json` | Cost projection for model runs |
| `figures/` | Accuracy, accuracy versus cost, accuracy versus latency, accuracy by iteration and final failures, each in PDF and 300 dpi PNG |

The `src/graph24` package separates puzzle math, the provider boundary, graph definitions, experiment persistence, scoring and reporting. The offline tests cover exact arithmetic, protocol routing, the official SDK over a mock transport, interrupted-run recovery, cost accounting and figure generation. GitHub Actions runs lint, formatting checks and the offline suite on Python 3.12 and 3.13. [CI workflow](.github/workflows/ci.yml) · [Tests](tests)

## Interpretation and limitations

The full population is a census of this digit domain. One inference per policy per puzzle still leaves uncertainty about run-to-run model variation. Seeded sampling controls puzzle selection and execution order. API outputs and network latency can vary even at temperature zero. The five-puzzle pilot has only one impossible case, which makes its cost extrapolation sensitive to that particular trial.

A verifier can reject an expression cheaply, while proving impossibility requires search. Consequently the iterative method spends its full budget on impossible puzzles. The fixed-budget reflection and tool policies isolate the source of second-pass feedback more closely than comparisons with the adaptive iterative policy. A difference against direct inference includes the effect of spending extra calls. Game of 24 tests exact symbolic reasoning over a small finite space, and a language model may previously have encountered these puzzles.

Game of 24 also appears in research on language-model search. Work on self-refinement motivates testing whether a second pass helps when the model supplies its own feedback. Graph24’s comparisons use the policies and denominators defined here. [Yao et al., Tree of Thoughts](https://arxiv.org/abs/2305.10601) · [Madaan et al., Self-Refine](https://arxiv.org/abs/2303.17651)

## License

Graph24 is source-available for non-commercial academic research, teaching, and scholarly study. Commercial and other uses require written permission. See the [license](LICENSE).
