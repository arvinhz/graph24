# Game of 24 benchmark · 5 puzzles

The sample contains 4 solvable and 1 impossible puzzles. Each method was evaluated on every puzzle with seed 24.

Direct inference produced **2/5** correct final answers. The iterative graph produced **2/5**, a paired difference of **+0.0 percentage points**. It answered 0 puzzles correctly that direct inference missed and missed 0 that direct inference answered correctly. The requested model was `gpt-4.1-mini-2025-04-14`.

## Accuracy and revisions

| Method | First correct | Final correct | Final accuracy | Recovered / retried misses | Regressions | Mean submissions |
| --- | --- | --- | --- | --- | --- | --- |
| Direct LLM | 2/5 | 2/5 | 40.0% | — | 0 | 1.00 |
| Self-reflection | 2/5 | 2/5 | 40.0% | 0/3 | 0 | 2.00 |
| Verifier tool | 2/5 | 2/5 | 40.0% | 0/3 | 0 | 2.00 |
| Iterative graph | 2/5 | 2/5 | 40.0% | 0/3 | 0 | 2.80 |
| Exhaustive search | 5/5 | 5/5 | 100.0% | — | 0 | 1.00 |

Recovery counts an initially incorrect submission that became a correct final answer. A regression is the reverse. Exhaustive search submits one result per puzzle.

## Performance by solvability

| Method | Solvable (4) | Impossible (1) | Wins vs direct | Losses vs direct | Accuracy difference |
| --- | --- | --- | --- | --- | --- |
| Direct LLM | 50.0% | 0.0% | 0 | 0 | +0.0 pp |
| Self-reflection | 50.0% | 0.0% | 0 | 0 | +0.0 pp |
| Verifier tool | 50.0% | 0.0% | 0 | 0 | +0.0 pp |
| Iterative graph | 50.0% | 0.0% | 0 | 0 | +0.0 pp |
| Exhaustive search | 100.0% | 100.0% | 3 | 0 | +60.0 pp |

## Resource use

| Method | API calls | Input tokens | Cached input | Output tokens | Estimated USD | Mean latency (s) | Median latency (s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Direct LLM | 5 | 450 | 0 | 66 | $0.000286 | 0.8576 | 0.5898 |
| Self-reflection | 10 | 1,054 | 0 | 243 | $0.000810 | 1.3239 | 1.1646 |
| Verifier tool | 10 | 1,127 | 0 | 131 | $0.000660 | 1.2229 | 1.1717 |
| Iterative graph | 14 | 1,976 | 0 | 203 | $0.001115 | 1.7867 | 2.2909 |
| Exhaustive search | 0 | 0 | 0 | 0 | $0.000000 | 0.0011 | 0.0001 |

Token counts come from the Responses API. Cached inputs are included in total input tokens. Cost uses the recorded standard text prices. Latency measures policy execution including tool feedback.

## Failure categories

| Method | Incomplete | Wrong Digits | Wrong Value |
| --- | --- | --- | --- |
| Direct LLM | 0 | 2 | 1 |
| Self-reflection | 1 | 0 | 2 |
| Verifier tool | 0 | 1 | 2 |
| Iterative graph | 0 | 1 | 2 |
| Exhaustive search | 0 | 0 | 0 |

## Figures

### Final accuracy

![Final accuracy](figures/accuracy.png)

Counts at the ends of bars show the numerator and denominator. [Vector PDF](figures/accuracy.pdf)

### Accuracy versus API cost

![Accuracy versus API cost](figures/accuracy_cost.png)

The horizontal axis expresses observed token cost in USD per 1,000 puzzles. [Vector PDF](figures/accuracy_cost.pdf)

### Accuracy versus latency

![Accuracy versus latency](figures/accuracy_latency.png)

The horizontal axis uses a logarithmic scale to include local search. [Vector PDF](figures/accuracy_latency.pdf)

### Performance across iterations

![Performance across iterations](figures/iterations.png)

Each cell scores the latest answer available at that submission. A dash marks the end of a method’s observed submissions. [Vector PDF](figures/iterations.pdf)

### Failure distribution

![Failure distribution](figures/failures.png)

Each missed puzzle contributes one final failure category per method. [Vector PDF](figures/failures.pdf)

## Data and interpretation

One changed final answer moves a method’s accuracy by 20.0 percentage points on this sample.

Each policy ran once per puzzle. Repeated independent runs would be needed to quantify model variability. The iterative policy can certify a valid expression early and spends its full submission budget on impossible puzzles.

The exports contain the configuration, individual submissions and measurements behind the tables. [Manifest](manifest.json) · [Summary CSV](summary.csv) · [Summary JSON](summary.json) · [Trial CSV](trials.csv) · [Trial and attempt JSON](trials.json) · [Attempt CSV](attempts.csv)
