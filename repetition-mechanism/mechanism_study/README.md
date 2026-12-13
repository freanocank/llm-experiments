# Could we make the model stop after “make”?

English | [中文](README_ZH.md) · [Repetition](../README.md) / `mechanism_study/`

<!-- directory-readme: v1 -->

The [behavioral study](../behavioral_baseline/README.md) gave us 24 answers. We looked at two points in generation. **Replacing one state just after 制作 (*make*) could make the model stop immediately. In all four loop cases, hiding earlier repetitions broke the original pattern. Each answer then developed a new one.**

- **After the translated word**  [`analysis/`](analysis/README.md) compares stop probabilities with actual continuations. [`runs/`](runs/README.md) has the records and [`figures/`](figures/README.md) the plots.
- **During a loop**  [`neuron_pilot/`](neuron_pilot/README.md) tests suppressing neurons. [`attention_history/`](attention_history/README.md) tests hiding earlier repetitions.
- **Methods**  [`docs/`](docs/README.md) and [`references/`](references/README.md) explain the design. [`code/`](code/README.md), [`frozen/`](frozen/) and [`support/`](support/README.md) hold the scripts, original snapshots and checks.

## Just after the translation

We gave both formats the same answer so far, 制作 (“make”) or 支持 (“support”). We then replaced the model’s internal state at the last token in a plain-text run with the state from the chat run. We tried the reverse too. Each trial changed a single position after one of four transformer blocks, numbered 7, 14, 21 and 25.

For Instruct translating *craft* with eight examples, the transfer after block 25 changed the next token in both directions.

| Run receiving the state | State copied from | Probability of stopping next | Actual continuation |
|---|---|---:|---|
| Plain text | Chat | 0.0871% → 99.2854% | Stopped immediately |
| Chat | Plain text | 99.9987% → 0.0070% | Added 或 (“or”) and 手工制作 (“make by hand”) on separate lines, then stopped |

The second answer grew by two lines without falling into a loop. With *support*, even the chat state failed to make plain text stop immediately at any of the four blocks. The [comparison across words](analysis/README.md) shows what happened with the other controls.

The [first report in Chinese](REPORT.md) covers both stopping and repetition. Its [288 transfer trials](analysis/patch_results.csv) include 48 controls that put the original state back and 144 that moved it in a random direction.

## Once the model was repeating itself

| What we changed | What happened |
|---|---|
| [Number of previous copies](analysis/README.md) | Going from one copy to two lowered the mean probability of the tokens in the next cycle in five of seven cases. |
| [Internal state after one or eight copies](runs/instruct/README.md) | All 24 transfers between these histories kept the same pattern for the next 48 tokens. |
| [Which feed-forward units could contribute](neuron_pilot/README.md) | One of six interventions changed the wording. None produced an end token. Some random controls missed their intended strength. |
| [Access to repeated text at every layer](attention_history/runs/README.md) | All four loops broke almost immediately. Each answer developed a new repetition. |
| [Access through selected attention heads](attention_history/head_followup/README.md) | Two of eight combinations changed the wording. Both answers still repeated. |

The [attention study archive](attention_history/README.md) and its [full report](attention_history/REPORT.md) are in Chinese.

## How to check the first study

- [Plan](PLAN.md) · [Methods in English](docs/README.md) · [Reading notes](references/README.md)
- [Original answers and case selection](behavior_audit.jsonl) · [Source manifest](source_manifest.json) · [Files preserved before the run](frozen/)
- [Program guide](code/README.md) · [Run records](runs/README.md) · [Figures](figures/README.md)
- [Supporting checks](support/README.md) · [Validation](validation.json) · [Delivery manifest](delivery_manifest.json) · [Completion record](COMPLETION.json)

The current `code/common.py` uses the updated directory layout. The archived files retain the earlier paths. Each follow-up has its own validation records.

[Why the model kept writing](../README.md)
