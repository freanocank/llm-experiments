# When two ways of reading the same text disagree

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We compared the next token after the same prefix in 26 cases. In one, Base translating *craft* with one example and four repeated copies, incremental decoding chose a newline. Reading the whole prefix again chose an end marker. See the [comparison table](../analysis/cached_vs_prefill.csv).

The log records that check. The other files document the figures and report checks, including whether links worked when the material was assembled.

- **Earlier sources**  [legacy/](legacy/README.md)
- **Comparison, plotting and report checks**  [cache_comparison.log](cache_comparison.log) · [plot.log](plot.log) · [delivery_checks.json](delivery_checks.json)
- **Plotting cache**  [matplotlib/](matplotlib/)

[Mechanism study](../README.md)
