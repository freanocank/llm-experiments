# From prompt to translation, one word at a time

English | [中文](README_ZH.md) · [Word sense](../README.md) / `docs/`

<!-- directory-readme: v1 -->

[Prompts and scores](附件/README.md) · [Methods](参考/README.md) · [Historical notes in Chinese](历史/README.md) · [Experiments by question](../results/README.md)

> She **crafted** a health potion from three green herbs at camp.

Suppose a model has to translate just *craft* into Chinese. We choose two possible translations in advance. One means “combine ingredients” and the other means “skill.” The model scores “skill” higher. Did it get the sentence wrong?

It actually wrote **制作**, “make.” To see how that can happen, follow a word from the text the model receives to the answer it writes. This guide covers the September experiments. The [full Chinese walkthrough](实验导读.md) includes the original prompts and more worked examples.

## 1. What does the model see?

Start with [the exact prompt for *ace*](../results/documentation_20260917/ace_full_prompt.txt). The instruction asks for a translation of the last word, with no explanation. Eight everyday examples demonstrate the format. The prompt ends with these three lines.

```text
He aced the entire enemy team with the last bullet.
ace
翻译成中文是：
```

The final line means “The Chinese translation is:” and leaves the answer blank. The program stores two proposed translations separately, 王牌 (“an ace” or “star player”) and 一人团灭 (“one player wipes out the other team”). The model is free to start its answer with any token in its vocabulary.

A **token** is a piece of text the model processes at once. It might be a word, part of a word, punctuation or a line break. The [small-model demonstration](../results/documentation_20260917/README.md) splits this prompt into 178 tokens, numbered from zero. Two of those positions matter for what follows.

| Position | Text at that position | What comes next? |
|---|---|---|
| 171 | `ace` on its own line | A line break and the rest of the prompt |
| 177 | The colon after the Chinese lead-in | The first token of the translation |

## 2. What are we measuring?

At each layer the model computes a vector, a list of numbers, for every position. In the 0.5B demonstration, that gives 178 rows of 896 numbers each. In the 7B model each row has 3,584 numbers. At the end of the prompt the model uses the last row to score possible next tokens.

To inspect earlier layers we apply the model’s final normalization and vocabulary scoring steps to an intermediate row. This technique, called a **logit lens**, estimates which next tokens that row favors. The model continues computing after that layer, so the rankings can still change.

For the September comparison we read two raw scores, or *logits*. The records call their difference `margin`. We will call it **D**.

**D = score for the first token of the game translation − score for the first token of the everyday translation**

On the same *ace* input, the 7B model gave D = +3.9375 at the term and −4.125 at the colon. Which number matters for translation? The colon immediately precedes the answer. Even there the top token was 击, which can begin a word for striking or defeating someone. Neither of our candidates started that way.

### Why the prompt matters when comparing runs

Two older 14B Instruct files illustrate a trap. The scoring run used four examples and a short lead-in. The generation run used eight examples and the lead-in shown above. Both used chat formatting. Even when the target word is identical, a score from the first prompt cannot explain the exact answer from the second. The [prompt builder](../scripts/prompts.py), [scoring code](../scripts/02_extract_instruct_big.py) and [generation code](../scripts/21_freegen.py) show what each run sent to the model.

## 3. Why did the score miss *craft*?

Back to the potion. In this tokenizer each of the three Chinese words below occupies a single token. We can read all three scores from the same model output.

| Translation | Why we checked it | Raw score |
|---|---|---:|
| 合成, “combine” | Preset game candidate | 9.875 |
| 手艺, “skill” | Preset everyday candidate | 15.500 |
| 制作, “make” | What the model wrote on the first line | 20.125 |

Our original comparison gives `9.875 − 15.500 = −5.625`. Replacing 合成 with 制作 in the calculation gives `20.125 − 15.500 = +4.625`. The sign flips even though the model wrote exactly the same thing. The [original answers](../results/four_questions_20260918/negative_correct_cases.json) and [additional candidates](../results/replication_20260918/craft_candidate_diagnostics.csv) let you check both calculations.

The first line conveys the action in the sentence according to the preliminary review. The model also continued writing after that line. A translation editor might accept the word but reject the extra text. For a longer candidate, there is a third question to ask. How likely is the *whole* proposed translation once the model has begun it? The [full-candidate analysis](../results/completion/analysis/README.md) scores each successive token given the preceding ones.

## 4. Can a change inside the model alter its answer?

Run the model on two sentences containing the same term. Keep the first prompt intact, but at one layer copy in the vector from the second sentence at the corresponding position. Then let the remaining layers finish. This is **activation patching**. The model weights stay fixed.

### *Ace* and the meaning of 100% recovery

In one 7B test, the everyday prompt gave D = −9.03125 and the game prompt gave D = −4.125. After block 25, we copied the game vector into the everyday run at the position where the model was about to answer. D became −4.125.

The change was +4.90625, exactly the original gap between the two prompts. That is what [100% recovery](../results/completion/interpretability/README.md) means here. The everyday candidate still led, and the sentence being translated was an everyday sentence in the first place.

### *Support* and an actual change of word

> Their **support** roamed mid and set up two kills.

Qwen2.5-7B Base initially wrote 支持 (“help”). Two other game sentences elicited 辅助 (“the support player”). We copied a vector from each of those runs into the original one, trying two positions at each of two layers. Of the eight combinations, only the two at the answer position after block 25 changed 支持 to 辅助. The [position test](../results/position_controls_20260918/runs/qwen7b_base_plain/README.md) links to all the records.

How specific was the effect? At that position, four random changes of nearly the same size left 支持 intact. Four changes based on other terms produced 仇恨 (“aggro”) or 侧翼支援 (“flanking support”). Across all 20 terms, using a different word as the source sometimes shifted the scores just as much as using the same word. The result for *support* shows an intervention can change a particular answer. Estimating how often it fixes a translation would require more independently reviewed errors.

## 5. Check the arithmetic without model weights

From the repository root, run these three read-only commands with Python 3.

```sh
cd term-sense-interp
python3 -B docs/附件/01_查看实验材料.py
python3 -B docs/附件/05_查看输入与中间态.py
python3 -B results/completion/interpretability/ace_walkthrough.py
```

The first program counts 224 terms and 1,717 prompts. The second reads the saved 0.5B example and prints positions 171 and 177 among the final tokens. The last recalculates the *ace* result from the 7B records. [Five saved demonstrations](附件/README.md) include the original console output.

For definitions and changes to the scoring rules, see [methods](参考/README.md). The [earlier drafts](历史/README.md) preserve the history in Chinese. Continue to the [results guide](../results/README.md) to see how the October experiments traced the effect to words in the sentence and how December’s studies tested which translations might change next.
