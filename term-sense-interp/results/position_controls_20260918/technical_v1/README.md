# Could the program target the intended position?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

Before changing any vectors we checked that the model still translated *support* as 支持 (“help”) and that its margin for 辅助 over 支持 was −4.875. We then saved four vectors, one for each combination of two positions and two layers. In the checks file, `changed_positions` lists the locations affected by each test. See the [20-term comparison](../FINAL_REPORT.md) for the full results.

### Model and precision

[identity.json](identity.json)

### Output and changed positions

[checks.json](checks.json)
