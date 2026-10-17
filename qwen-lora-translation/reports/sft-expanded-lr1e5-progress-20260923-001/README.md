# Higher-learning-rate expanded SFT: 3,678-step snapshot

This snapshot contains the first 3,678 actual updates. Full 200-row/7,236-reference-token weighted validation losses at steps 1,000/2,000/3,000 are **1.33379211/1.30849691/1.30345839**. The same-data fresh control at those steps is 1.34898795/1.32069010/1.31575719. Lower interim loss is not evidence of better translation; the arm must complete 6,463 updates, select the lowest of seven predeclared losses, and undergo COMET/BLEU scoring.

The [chart](training-progress.png) shows loss, gradients, update time, single-process Metal allocation, and supervised tokens. Concurrent training affects timing, so the plot is not an isolated speed or energy comparison. All 11 sealed snapshot hashes were checked and the image inspected. Final test/challenge data were not used.
