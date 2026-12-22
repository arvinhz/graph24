# Game of 24 benchmark · 495 puzzles

The sample contains 404 solvable and 91 impossible puzzles. Each method was evaluated on every puzzle with seed 24.

Direct inference produced **31/495** correct final answers. The iterative graph produced **63/495**, a paired difference of **+6.5 percentage points**. It answered 35 puzzles correctly that direct inference missed and missed 3 that direct inference answered correctly. The requested model was `gpt-4.1-mini-2025-04-14`.

## Accuracy and revisions

| Method | First correct | Final correct | Final accuracy | Recovered / retried misses | Regressions | Mean submissions |
| --- | --- | --- | --- | --- | --- | --- |
| Direct LLM | 31/495 | 31/495 | 6.3% | — | 0 | 1.00 |
| Self-reflection | 32/495 | 35/495 | 7.1% | 4/463 | 1 | 2.00 |
| Verifier tool | 35/495 | 54/495 | 10.9% | 20/460 | 1 | 2.00 |
| Iterative graph | 29/495 | 63/495 | 12.7% | 34/466 | 0 | 3.75 |
| Exhaustive search | 495/495 | 495/495 | 100.0% | — | 0 | 1.00 |

Recovery counts an initially incorrect submission that became a correct final answer. A regression is the reverse. Exhaustive search submits one result per puzzle.

## Performance by solvability

| Method | Solvable (404) | Impossible (91) | Wins vs direct | Losses vs direct | Accuracy difference |
| --- | --- | --- | --- | --- | --- |
| Direct LLM | 7.4% | 1.1% | 0 | 0 | +0.0 pp |
| Self-reflection | 7.9% | 3.3% | 6 | 2 | +0.8 pp |
| Verifier tool | 13.4% | 0.0% | 26 | 3 | +4.6 pp |
| Iterative graph | 15.3% | 1.1% | 35 | 3 | +6.5 pp |
| Exhaustive search | 100.0% | 100.0% | 464 | 0 | +93.7 pp |

## Resource use

| Method | API calls | Input tokens | Cached input | Output tokens | Estimated USD | Mean latency (s) | Median latency (s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Direct LLM | 495 | 44,550 | 0 | 6,858 | $0.028793 | 0.5725 | 0.5162 |
| Self-reflection | 990 | 104,890 | 0 | 24,095 | $0.080508 | 1.4143 | 1.1161 |
| Verifier tool | 990 | 112,324 | 0 | 17,223 | $0.072486 | 1.2200 | 1.1028 |
| Iterative graph | 1857 | 280,177 | 0 | 36,206 | $0.170000 | 2.4781 | 2.2528 |
| Exhaustive search | 0 | 0 | 0 | 0 | $0.000000 | 0.0028 | 0.0009 |

Token counts come from the Responses API. Cached inputs are included in total input tokens. Cost uses the recorded standard text prices. Latency measures policy execution including tool feedback.

## Failure categories

| Method | Division By Zero | False Impossible | Incomplete | Invalid Syntax | Wrong Digits | Wrong Value |
| --- | --- | --- | --- | --- | --- | --- |
| Direct LLM | 8 | 0 | 0 | 0 | 176 | 280 |
| Self-reflection | 3 | 3 | 84 | 20 | 109 | 241 |
| Verifier tool | 0 | 0 | 23 | 18 | 230 | 170 |
| Iterative graph | 0 | 0 | 22 | 5 | 338 | 67 |
| Exhaustive search | 0 | 0 | 0 | 0 | 0 | 0 |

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

Each of the 495 unordered digit multisets receives equal weight.

Each policy ran once per puzzle. Repeated independent runs would be needed to quantify model variability. The iterative policy can certify a valid expression early and spends its full submission budget on impossible puzzles.

The exports contain the configuration, individual submissions and measurements behind the tables. [Manifest](manifest.json) · [Summary CSV](summary.csv) · [Summary JSON](summary.json) · [Trial CSV](trials.csv) · [Trial and attempt JSON](trials.json) · [Attempt CSV](attempts.csv)
