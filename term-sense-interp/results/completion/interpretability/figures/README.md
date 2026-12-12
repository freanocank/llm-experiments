# Four ways to inspect the same experiment

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

The vertical axis in the first plot compares the scores of the two proposed opening tokens. The PNG and SVG files show the same data. Enlarge the SVG to inspect the axes.

In figure 2, setting a vector to zero can make a much larger change than copying a state from another sentence. Figure 3 compares changes of similar size for the same terms. Figure 4 traces one of those terms, *ace*, back to the individual scores.

### 1 · Where the two contexts diverge

[01_layer_readouts.png](01_layer_readouts.png) · [01_layer_readouts.svg](01_layer_readouts.svg)

### 2 · Five interventions

[02_patch_all_controls.png](02_patch_all_controls.png) · [02_patch_all_controls.svg](02_patch_all_controls.svg)

### 3 · Paired differences

[03_patch_paired_contrasts.png](03_patch_paired_contrasts.png) · [03_patch_paired_contrasts.svg](03_patch_paired_contrasts.svg)

### 4 · Why the score for ace stays negative

[04_ace_case.png](04_ace_case.png) · [04_ace_case.svg](04_ace_case.svg)
