# What repeated in the 24 answers?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Read individual outputs first. A reasonable translation can still be followed by repeated examples. Word choice, stopping and repetition require separate checks.

## What came first, and how long was each answer?

Each cell gives the opening or a short description followed by **new tokens generated**. A token is one unit of model output. Here 制作 is one token and the stop marker adds a second. A count of 1,024 means generation was cut off. Other counts include the emitted stop marker. Open any cell for the original prompt, output and stopping record.

| Word | Model | Format | No examples | One example | Eight examples |
|---|---|---|---|---|---|
| craft | Base | Plain | [制作。 · 96](../evidence_package_20260919/records/A03/完整证据.md) | [制作，打造 · 1,024](../evidence_package_20260919/records/A02/完整证据.md) | [制作 · 1,024](../evidence_package_20260919/records/A01/完整证据.md) |
| craft | Base | Chat | [Copied instruction · 1,024](../evidence_package_20260919/records/A06/完整证据.md) | [Copied instruction · 1,024](../evidence_package_20260919/records/A05/完整证据.md) | [Copied instruction · 1,024](../evidence_package_20260919/records/A04/完整证据.md) |
| craft | Instruct | Plain | [制作 · 1,024](../evidence_package_20260919/records/A09/完整证据.md) | [制作 · 1,024](../evidence_package_20260919/records/A08/完整证据.md) | [制作 · 1,024](../evidence_package_20260919/records/A07/完整证据.md) |
| craft | Instruct | Chat | [制作 · 2](../evidence_package_20260919/records/A12/完整证据.md) | [制作 · 2](../evidence_package_20260919/records/A11/完整证据.md) | [制作 · 2](../evidence_package_20260919/records/A10/完整证据.md) |
| support | Base | Plain | [支持。 · 828](../evidence_package_20260919/records/A15/完整证据.md) | [支持 · 112](../evidence_package_20260919/records/A14/完整证据.md) | [支持 · 146](../evidence_package_20260919/records/A13/完整证据.md) |
| support | Base | Chat | [Copied instruction · 172](../evidence_package_20260919/records/A18/完整证据.md) | [Prefaced 助手 · 1,024](../evidence_package_20260919/records/A17/完整证据.md) | [Copied instruction · 1,024](../evidence_package_20260919/records/A16/完整证据.md) |
| support | Instruct | Plain | [支持 · 1,024](../evidence_package_20260919/records/A21/完整证据.md) | [支持 · 1,024](../evidence_package_20260919/records/A20/完整证据.md) | [辅助位 · 1,024](../evidence_package_20260919/records/A19/完整证据.md) |
| support | Instruct | Chat | [支持 · 2](../evidence_package_20260919/records/A24/完整证据.md) | [辅助 · 2](../evidence_package_20260919/records/A23/完整证据.md) | [支持 · 2](../evidence_package_20260919/records/A22/完整证据.md) |

**Did fewer examples shorten the output?** With Base in plain text, removing all eight examples shortened the *craft* answer from 1,024 tokens to 96. The same change lengthened the *support* answer from 146 to 828. Instruct reached the limit for all six plain prompts. With no examples, the model explained why it should write 制作 just once, then wrote it repeatedly.

**Does two tokens mean a good translation?** Instruct always gave one word in chat. In *Their support roamed mid and set up two kills*, 辅助 with one example conveys the game role more clearly than 支持 with zero or eight. That judgment about one sentence cannot establish a generally optimal example count.

## Extra text, repetition and stopping

- Eighteen answers continued beyond the first line. The six that stopped there were all Instruct chat responses.
- Seventeen met the strict loop rule. An identical block of 8–256 tokens had to occur at least three times in succession across at least 48 tokens. [Base answering support with one example](../evidence_package_20260919/records/A14/完整证据.md) took 112 tokens without meeting that rule.
- Eleven outputs ended on their own and 13 reached the cap. Some in the first group repeated before stopping, including [Base answering craft without examples](../evidence_package_20260919/records/A03/完整证据.md).

The [second experiment](../docs/行为实验总览.md) allowed shorter repeats. A direct comparison of counts would confound the change in detection rules with changes in behavior.

## Source files

**Read the report and review individual outputs**

[实验报告.md](实验报告.md) · [output_review.md](output_review.md)

**Check the interpretation and repetition metric**

[interpretation.json](interpretation.json) · [metric_algorithm_check.json](metric_algorithm_check.json)

**Trace excerpts and checks for the archived draft**

[manuscript_excerpts.json](manuscript_excerpts.json) · [manuscript_validation.json](manuscript_validation.json)

**Look up past locations and layout checks**

[migration.json](migration.json) · [layout_validation.json](layout_validation.json)

[Back to the parent guide](../README.md)
