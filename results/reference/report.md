# Game of 24 benchmark · 495 puzzles

The sample contains 404 solvable and 91 impossible puzzles. Each method was evaluated on every puzzle with seed 24.

Pair-reduction search agreed with independent grading on **495/495** puzzles.

## Accuracy and revisions

| Method | First correct | Final correct | Final accuracy | Recovered / retried misses | Regressions | Mean submissions |
| --- | --- | --- | --- | --- | --- | --- |
| Exhaustive search | 495/495 | 495/495 | 100.0% | — | 0 | 1.00 |

Recovery counts an initially incorrect submission that became a correct final answer. A regression is the reverse. Exhaustive search submits one result per puzzle.

## Performance by solvability

| Method | Solvable (404) | Impossible (91) | Wins vs direct | Losses vs direct | Accuracy difference |
| --- | --- | --- | --- | --- | --- |
| Exhaustive search | 100.0% | 100.0% | — | — | — |

## Resource use

| Method | API calls | Input tokens | Cached input | Output tokens | Estimated USD | Mean latency (s) | Median latency (s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Exhaustive search | 0 | 0 | 0 | 0 | $0.000000 | 0.0011 | 0.0003 |

Token counts come from the Responses API. Cached inputs are included in total input tokens. Cost uses the recorded standard text prices. Latency measures policy execution including tool feedback.

## Failure categories

Every final answer passed independent verification.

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

The exports contain the configuration, individual submissions and measurements behind the tables. [Manifest](manifest.json) · [Summary CSV](summary.csv) · [Summary JSON](summary.json) · [Trial CSV](trials.csv) · [Trial and attempt JSON](trials.json) · [Attempt CSV](attempts.csv)
