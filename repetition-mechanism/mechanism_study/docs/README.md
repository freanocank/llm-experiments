# How can we test whether an internal state affects the next word?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

After the model writes 制作 (“make”), it can end the answer or start a new line. To see whether its internal state at that moment matters, we took the state from a chat run and put it into a plain-text run.

## Following one translation through the model

1. **Align the comparison.** Chat messages add markers that shift token positions. Compare the two inputs just after 制作, even when the token indices differ. The first lines the model produced on its own were also recorded separately.
2. **Inspect a prediction.** Each block leaves a vector of 3,584 numbers after 制作. Applying the same final normalization and vocabulary projection to each vector estimates the scores for candidates such as newline and end tokens. This is the logit lens. Intermediate rankings are diagnostic. Later layers still affect the actual choice.
3. **Transfer a state.** Take the vector after block 25 from the chat condition and substitute it at the end of the same word in the plain prompt. Let later layers continue normally. This is activation patching. The weights stay fixed. If that changes the answer, the state at this position can affect what happens next. The difference may have originated earlier.
4. **Read the continuation.** With eight examples, the plain-text run immediately stopped. In reverse, the chat answer added “or” and “make by hand” in Chinese and then stopped. We tracked up to 32 tokens after each transfer at the translation boundary and up to 48 during loops. Compare [the two sets of results](../analysis/README.md) separately.

## How do we know that an arbitrary change wouldn’t work?

For the *craft* case above, putting the model's own state back left the next token unchanged. A state from another run that kept writing also led to a newline. Moving the state by the same distance in three random directions produced three more continuations. The [trial table](../analysis/patch_results.csv) records all the tested blocks.

## What do TP, WR and EOS mean?

- **TP** averages the probabilities assigned to the individual target tokens in the next cycle, each conditioned on earlier tokens. It cannot give the probability of the entire cycle.
- **WR** is the fraction of positions where the target token ranked first. Cases were selected for repetition, which helps explain 100% scores on the original repeats.
- **EOS** means that the model generated an end marker. The records count reaching a length limit separately.

The methods note predates the later studies of [history positions](../attention_history/runs/README.md) and [attention heads](../attention_history/head_followup/README.md).

## Original notes

- **Methods and metrics in Chinese**  [METHODS.md](METHODS.md)
- **Annotated references in Chinese**  [LITERATURE.md](LITERATURE.md)

[Mechanism study](../README.md)
