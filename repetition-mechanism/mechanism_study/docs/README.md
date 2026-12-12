# What can a prediction tell us?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

A comparison can reveal differences in internal states. A transfer tests whether a particular difference changes the output. Self-swaps and random directions provide controls.

## Walk through the 制作 example

1. **Align the comparison.** Chat messages add markers that shift token positions. Compare the two inputs just after 制作, even when the token indices differ. The first lines the model produced on its own were also recorded separately.
2. **Inspect a prediction.** Each block leaves a vector of 3,584 numbers after 制作. Applying the same final normalization and vocabulary projection to each vector estimates the scores for candidates such as newline and end tokens. This is the logit lens. Intermediate rankings are diagnostic. Later layers still affect the actual choice.
3. **Transfer a state.** Take the vector after block 25 from the chat condition and substitute it at the end of the same word in the plain prompt. Let later layers continue normally. This is activation patching. The weights stay fixed. A change can show that one intervention at this point was sufficient to alter this answer. It cannot locate where the original difference first arose.
4. **Read the continuation.** A model that continues could add a short phrase and then stop. The post-translation transfer tests observed up to 32 new tokens. Transfers during loops allowed 48. Compare [the two sets of results](../analysis/README.md) separately.

## What do TP, WR and EOS mean?

- **TP** averages the probabilities assigned to the individual target tokens in the next cycle, each conditioned on earlier tokens. It cannot give the probability of the entire cycle.
- **WR** is the fraction of positions where the target token ranked first. Cases were selected for repetition, which helps explain 100% scores on the original repeats.
- **EOS** means that the model generated an end marker. The records count reaching a length limit separately.

The methods note predates the later studies of [history positions](../attention_history/runs/README.md) and [attention heads](../attention_history/head_followup/README.md).

## Source files

**Check the procedure and metrics**

[METHODS.md](METHODS.md)

**Trace design choices to earlier work**

[LITERATURE.md](LITERATURE.md)

[Back to the parent guide](../README.md)
