# When should a local agent compact its context?

English · [中文实验记录与推导](README_ZH.md) · [Experiment index](../reading-guide.md)

[Follow-up results and prediction errors](isolated-20261215/README.md) · [Comparison chart](isolated-20261215/index.html)

Pilot, 2026-12-15. Two DSH compactions on an M5 Pro took 61.6 and 66.9 seconds through the next output block. Delaying compaction could also increase waiting time. At 57,307 and 104,707 input tokens, both synthetic requests added 816 tokens and reused 38,912. Time to first text rose from 9.382 to 34.773 seconds.

[Session timings](timing.json) cover 73 calls without message text. The [append test](measure.py) produced [nine measurements](prefill.jsonl) including warmup. Run `python3 fit.py` to [recompute the fits](fit.py) offline. Open the [interactive chart](index.html) locally to vary the assumptions.

The estimated minimum near 57,000 tokens applies to average extra waiting time under a fixed growth model. The estimates share two observed compactions. Comparing task success and end-to-end time under different cache budgets and trigger lengths remains open.

**Cache capacity hypothesis.** At roughly 107 MiB per 2,048-token block, a 2 GiB budget fits 19 full blocks, consistent with 38,912 cached tokens. This predicted 77,824 reused tokens at 4 GiB for a 104,707-token input.

**Follow-up.** At that input, the pilot, [4 GiB run](cache4.jsonl) and [2 GiB return](cache2-return.jsonl) reused 38,912, 75,776 and 38,912 tokens. First text arrived in 34.773, 20.655 and 41.084 seconds respectively. We excluded the [concurrent repeat](cache4-repeat.jsonl) from this comparison because the service processed 12 requests while the probe sent nine. See [partial system observations](cache-observer.jsonl), [interactive comparison](comparison.html) or run [compare.py](compare.py) offline. Compaction triggers and end-to-end task accuracy were not tested in this append sequence.
