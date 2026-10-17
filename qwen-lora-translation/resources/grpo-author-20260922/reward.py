"""
Reward functions for GRPO training.

Currently implemented:
- BLEU-based reward for machine translation.
- COMET-based reward for machine translation.
- Leave-One-Out (LOO) diversity reward (marginal contribution per completion).
- Self-BLEU diversity reward (penalizes similarity to other completions).
- Length penalty reward (log-ratio penalty, symmetric around reference word count).
"""

import os
from typing import List, Callable, Dict, Any

import sacrebleu
import torch

from data_utils import postprocess_translation

debug = False

# ---------------------------------------------------------------------------
# COMET model caching (avoid reloading ~2.5GB model every step)
# ---------------------------------------------------------------------------
_COMET_MODEL = None
_COMET_LOCAL_PATH = "/arf/scratch/zyirmibesoglu/hf_cache/hub/models--Unbabel--wmt22-comet-da"


def _get_comet_model():
    """
    Lazily load the COMET model (wmt22-comet-da).
    
    Checks for a local cached copy first; otherwise downloads via comet library.
    The model is moved to GPU if available and set to eval mode.
    """
    global _COMET_MODEL
    if _COMET_MODEL is not None:
        return _COMET_MODEL

    from comet import download_model, load_from_checkpoint

    print("[COMET] Loading model...", flush=True)

    # Check if local path exists (HuggingFace cache structure)
    local_ckpt = None
    if os.path.isdir(_COMET_LOCAL_PATH):
        # Look for the checkpoint file inside the cached directory
        for root, dirs, files in os.walk(_COMET_LOCAL_PATH):
            for f in files:
                if f.endswith(".ckpt"):
                    local_ckpt = os.path.join(root, f)
                    break
            if local_ckpt:
                break

    if local_ckpt and os.path.isfile(local_ckpt):
        print(f"[COMET] Loading from local cache: {local_ckpt}", flush=True)
        _COMET_MODEL = load_from_checkpoint(local_ckpt)
    else:
        print("[COMET] Local cache not found, downloading...", flush=True)
        model_path = download_model("Unbabel/wmt22-comet-da")
        _COMET_MODEL = load_from_checkpoint(model_path)

    # Move to GPU if available
    if torch.cuda.is_available():
        _COMET_MODEL = _COMET_MODEL.to("cuda")
        print("[COMET] Model moved to CUDA", flush=True)
    else:
        print("[COMET] Running on CPU (slow)", flush=True)

    _COMET_MODEL.eval()
    print("[COMET] Model loaded and ready.", flush=True)
    return _COMET_MODEL

def compute_bleu_reward(
    completions: List[List[Dict[str, str]]],
    answer: List[str],
    **kwargs: Any,
) -> List[float]:
    """
    Compute a BLEU-based reward for each completion.

    This function is designed to match the GRPO reward function signature used by
    TRL / Unsloth, where:
      - `completions` is a list over generations, with each element typically
        being a list of chat messages (role/content dicts); we extract the
        assistant content from `completion[0]["content"]` as in the Unsloth
        GRPO examples.
      - `answer` is a list of reference translations (same length as completions).

    For each completion:
      1. Extract the raw text response.
      2. Post-process it into a clean translation string.
      3. Compute a sentence-level BLEU score against the reference.
      4. Normalize BLEU into a reward in [0, 1] via: reward = bleu / 100.

    Args:
        completions: List of completions produced by the policy.
        answer: List of reference translations.
        **kwargs: Unused but kept for API compatibility.

    Returns:
        List of reward scores (floats) for each completion.
    """
    # NOTE: We keep **kwargs for TRL/Unsloth signature compatibility, but we do
    # not consume it (GRPO config won't pass per-reward kwargs here).
    smooth_method = "exp"
    use_effective_order = True

    rewards: List[float] = []

    # Safety: handle length mismatch gracefully
    if len(completions) != len(answer):
        min_len = min(len(completions), len(answer))
        if debug:
            print(
                f"[compute_bleu_reward] length mismatch: "
                f"len(completions)={len(completions)} len(answer)={len(answer)}; "
                f"truncating to min_len={min_len}",
                flush=True,
            )
        completions = completions[:min_len]
        answer = answer[:min_len]

    for i, (completion, reference) in enumerate(zip(completions, answer)):
        # Unsloth GRPO examples use completion[0]["content"]
        try:
            raw_response = completion[0]["content"]
        except Exception:
            # Fallback: string representation
            raw_response = str(completion)

        hypothesis = postprocess_translation(raw_response)
        reference = reference.strip()

        # Guard against empty strings which can break BLEU or be uninformative
        if not hypothesis or not reference:
            if debug:
                print(f"[compute_bleu_reward] sample={i}", flush=True)
                print(f"  completion: {str(completion)}", flush=True)
                print(f"  postprocessed_translation: {str(hypothesis)}", flush=True)
                print(f"  answer(reference): {str(reference)}", flush=True)
                print("  bleu_score: <skipped - empty hypothesis/reference>", flush=True)
                print("  reward: 0.0", flush=True)
            rewards.append(0.0)
            continue

        bleu_score = 0.0  # normalized to [0, 1]
        bleu_score_100 = 0.0
        bleu_error: Any = None
        try:
            # Sentence-level BLEU is brittle without smoothing; sacrebleu supports
            # smoothing + "effective order" to avoid many degenerate 0.0 scores.
            bleu = sacrebleu.sentence_bleu(
                hypothesis,
                [reference],
                smooth_method=smooth_method,
                use_effective_order=use_effective_order,
            )
            bleu_score_100 = float(getattr(bleu, "score", 0.0))
            bleu_score = max(0.0, min(1.0, bleu_score_100 / 100.0))
        except Exception as e:
            # If BLEU computation fails, assign a strong negative reward
            bleu_score = 0.0
            bleu_score_100 = 0.0
            bleu_error = e

        # Reward is always in [0, 1] for stable RL training.
        reward = max(0.0, min(1.0, bleu_score))
        if debug:
            print(f"[compute_bleu_reward] sample={i}", flush=True)
            print(f"  completion: {str(completion)}", flush=True)
            print(f"  postprocessed_translation: {str(hypothesis)}", flush=True)
            print(f"  answer(reference): {str(reference)}", flush=True)
            if bleu_error is not None:
                print(f"  bleu_error: {str(bleu_error)}", flush=True)
            print(
                f"  bleu_score: {bleu_score} (sacrebleu={bleu_score_100}, "
                f"smooth_method={smooth_method}, "
                f"use_effective_order={use_effective_order})",
                flush=True,
            )
            print(f"  reward: {reward}", flush=True)
        rewards.append(reward)

    return rewards


def compute_comet_reward(
    completions: List[List[Dict[str, str]]],
    answer: List[str],
    **kwargs: Any,
) -> List[float]:
    """
    Compute a COMET-based reward for each completion.

    COMET (wmt22-comet-da) is a reference-based neural MT metric that correlates
    well with human judgments. It requires source, hypothesis, and reference.

    The source text is taken from kwargs["source"], which is passed by GRPO
    from the dataset's "source" column.

    COMET scores are typically in [0, 1] range (can occasionally exceed 1 or go
    negative for very bad translations). We clamp to [0, 1] for RL stability.

    Args:
        completions: List of completions produced by the policy.
        answer: List of reference translations.
        **kwargs: Should contain "source" (list of source texts) from GRPO dataset.

    Returns:
        List of reward scores (floats) in [0, 1] for each completion.
    """
    comet_model = _get_comet_model()

    # Extract source texts from kwargs (GRPO passes dataset columns)
    source_texts = kwargs.get("source", [])

    # Safety: handle length mismatch gracefully
    n = len(completions)
    if len(answer) != n:
        min_len = min(len(completions), len(answer))
        if debug:
            print(
                f"[compute_comet_reward] length mismatch: "
                f"len(completions)={len(completions)} len(answer)={len(answer)}; "
                f"truncating to min_len={min_len}",
                flush=True,
            )
        completions = completions[:min_len]
        answer = answer[:min_len]
        source_texts = source_texts[:min_len] if source_texts else []
        n = min_len

    # Prepare data for batch COMET scoring
    sources: List[str] = []
    hypotheses: List[str] = []
    references: List[str] = []
    valid_indices: List[int] = []

    for i, (completion, reference) in enumerate(zip(completions, answer)):
        # Get source text from dataset column
        source_text = ""
        if i < len(source_texts):
            source_text = str(source_texts[i]).strip()

        # Extract hypothesis from completion
        try:
            raw_response = completion[0]["content"]
        except Exception:
            raw_response = str(completion)

        hypothesis = postprocess_translation(raw_response)
        reference = reference.strip()

        if debug:
            print(f"[compute_comet_reward] sample={i}", flush=True)
            print(f"  source: {str(source_text)}", flush=True)
            print(f"  completion: {str(completion)}", flush=True)
            print(f"  postprocessed_translation: {str(hypothesis)}", flush=True)
            print(f"  answer(reference): {str(reference)}", flush=True)

        # Guard against empty strings
        if not hypothesis or not reference or not source_text:
            if debug:
                print("  comet_score: <skipped - empty source/hypothesis/reference>", flush=True)
                print("  reward: 0.0", flush=True)
            continue

        sources.append(source_text)
        hypotheses.append(hypothesis)
        references.append(reference)
        valid_indices.append(i)

    # Initialize all rewards to 0.0
    rewards = [0.0] * n

    # Batch compute COMET scores for valid samples
    if valid_indices:
        comet_data = [
            {"src": src, "mt": hyp, "ref": ref}
            for src, hyp, ref in zip(sources, hypotheses, references)
        ]

        comet_error: Any = None
        try:
            with torch.no_grad():
                comet_output = comet_model.predict(comet_data, batch_size=len(comet_data), progress_bar=False)
            # comet_output is a dict with 'scores' (per-segment) and 'system_score'
            comet_scores = comet_output.get("scores", [0.0] * len(comet_data))
        except Exception as e:
            comet_scores = [0.0] * len(comet_data)
            comet_error = e

        if debug and comet_error is not None:
            print(f"  comet_error: {str(comet_error)}", flush=True)

        # Fill in rewards for valid samples
        for score_idx, i in enumerate(valid_indices):
            raw_score = comet_scores[score_idx]
            # COMET scores are typically in [0, 1], clamp for safety
            reward = max(0.0, min(1.0, float(raw_score)))
            rewards[i] = reward
            if debug:
                print(f"  [sample={i}] comet_score: {raw_score}, reward: {reward}", flush=True)

    return rewards


# ---------------------------------------------------------------------------
# Group Diversity Reward (Distinct-N)
# ---------------------------------------------------------------------------

def _extract_ngrams(text: str, n: int = 2) -> List[tuple]:
    """
    Extract n-grams from text.
    
    Args:
        text: Input text string.
        n: Size of n-grams (default: 2 for bigrams).
    
    Returns:
        List of n-gram tuples.
    """
    words = text.lower().split()
    if len(words) < n:
        return []
    return [tuple(words[i:i + n]) for i in range(len(words) - n + 1)]

# ---------------------------------------------------------------------------
# Leave-One-Out (LOO) Diversity Reward
# ---------------------------------------------------------------------------

def compute_loo_diversity_reward(
    completions: List[List[Dict[str, str]]],
    answer: List[str],
    **kwargs: Any,
) -> List[float]:
    """
    Compute a Leave-One-Out (LOO) diversity reward that measures each completion's
    marginal contribution to group diversity.

    Unlike the group-level diversity reward (which gives the same score to all
    completions in a group), this computes each completion's INDIVIDUAL contribution
    to diversity. This creates gradient signal in GRPO because different completions
    get different rewards.

    The algorithm:
      1. Group completions by their source text.
      2. For each group, compute the overall Distinct-2 score (all completions).
      3. For each completion i, compute Distinct-2 WITHOUT completion i.
      4. Marginal contribution = diversity_with_i - diversity_without_i
      5. Reward = 0.5 + scaled_marginal (centered at 0.5, positive contribution > 0.5)

    Interpretation:
      - reward > 0.5: This completion ADDS unique vocabulary to the group
      - reward = 0.5: This completion is neutral (neither helps nor hurts)
      - reward < 0.5: This completion is REDUNDANT (repeats what others say)

    Args:
        completions: List of completions produced by the policy.
        answer: List of reference translations (unused, kept for API compatibility).
        **kwargs: Should contain "source" (list of source texts) from GRPO dataset.

    Returns:
        List of reward scores (floats) in [0, 1] for each completion.
    """
    from collections import defaultdict

    n = len(completions)
    if n == 0:
        return []

    # Extract source texts from kwargs (GRPO passes dataset columns)
    source_texts = kwargs.get("source", [])

    # Extract all hypotheses and their bigrams
    hypotheses: List[str] = []
    hypothesis_bigrams: List[List[tuple]] = []
    sources_for_completions: List[str] = []

    for i, completion in enumerate(completions):
        # Extract hypothesis from completion
        try:
            raw_response = completion[0]["content"]
        except Exception:
            raw_response = str(completion)

        hypothesis = postprocess_translation(raw_response)
        hypotheses.append(hypothesis)
        hypothesis_bigrams.append(_extract_ngrams(hypothesis, n=2) if hypothesis else [])

        # Get source text for grouping
        if i < len(source_texts):
            sources_for_completions.append(str(source_texts[i]).strip())
        else:
            sources_for_completions.append("__default__")

    # Group indices by source text
    source_to_indices: Dict[str, List[int]] = defaultdict(list)
    for i, src in enumerate(sources_for_completions):
        source_to_indices[src].append(i)

    # Calculate LOO diversity reward for each completion
    rewards = [0.5] * n  # Default to neutral (0.5)

    # Scaling factor for marginal contribution (tunable)
    # Marginal contributions are typically small (-0.1 to +0.1), so we scale up
    MARGINAL_SCALE = 5.0

    for source, indices in source_to_indices.items():
        if len(indices) <= 1:
            # Can't compute LOO with only one completion
            continue

        # Collect all bigrams from all completions in this group
        all_bigrams: List[tuple] = []
        for idx in indices:
            all_bigrams.extend(hypothesis_bigrams[idx])

        if len(all_bigrams) == 0:
            continue

        # Compute group diversity (with all completions)
        unique_all = len(set(all_bigrams))
        total_all = len(all_bigrams)
        diversity_all = unique_all / total_all

        # Compute LOO diversity for each completion
        for idx in indices:
            # Bigrams from all OTHER completions (excluding this one)
            other_bigrams: List[tuple] = []
            for other_idx in indices:
                if other_idx != idx:
                    other_bigrams.extend(hypothesis_bigrams[other_idx])

            if len(other_bigrams) == 0:
                # This is the only completion with content
                rewards[idx] = 1.0  # Maximum reward for unique content
                continue

            # Diversity without this completion
            unique_without = len(set(other_bigrams))
            total_without = len(other_bigrams)
            diversity_without = unique_without / total_without

            # Marginal contribution: how much diversity does this completion add?
            marginal = diversity_all - diversity_without

            # Scale and center at 0.5
            # Positive marginal = adds diversity = reward > 0.5
            # Negative marginal = redundant = reward < 0.5
            reward = 0.5 + (marginal * MARGINAL_SCALE)
            reward = max(0.0, min(1.0, reward))  # Clamp to [0, 1]
            rewards[idx] = reward

            if debug:
                print(f"[compute_loo_diversity_reward] idx={idx}", flush=True)
                print(f"  hypothesis: {hypotheses[idx]}...", flush=True)
                print(f"  diversity_all: {diversity_all:.4f}", flush=True)
                print(f"  diversity_without: {diversity_without:.4f}", flush=True)
                print(f"  marginal_contribution: {marginal:.4f}", flush=True)
                print(f"  reward: {reward:.4f}", flush=True)

    return rewards


# ---------------------------------------------------------------------------
# Self-BLEU Diversity Reward
# ---------------------------------------------------------------------------

def compute_self_bleu_reward(
    completions: List[List[Dict[str, str]]],
    answer: List[str],
    **kwargs: Any,
) -> List[float]:
    """
    Compute a Self-BLEU diversity reward that penalizes completions similar to others.

    Self-BLEU measures how similar a completion is to OTHER completions in the same
    group. Lower self-BLEU = more unique = higher reward.

    This is widely used for measuring diversity in text generation (e.g., GPT-2 paper).

    The algorithm:
      1. Group completions by their source text.
      2. For each completion i, compute BLEU(i, j) for all j ≠ i in the group.
      3. Self-BLEU_i = average of all these BLEU scores.
      4. Reward_i = 1 - Self-BLEU_i (penalize similarity).

    Interpretation:
      - reward ≈ 1.0: This completion is very DIFFERENT from all others (unique)
      - reward ≈ 0.5: This completion has moderate similarity to others
      - reward ≈ 0.0: This completion is nearly IDENTICAL to others (redundant)

    Args:
        completions: List of completions produced by the policy.
        answer: List of reference translations (unused, kept for API compatibility).
        **kwargs: Should contain "source" (list of source texts) from GRPO dataset.

    Returns:
        List of reward scores (floats) in [0, 1] for each completion.
    """
    from collections import defaultdict

    n = len(completions)
    if n == 0:
        return []

    # Extract source texts from kwargs (GRPO passes dataset columns)
    source_texts = kwargs.get("source", [])

    # Extract all hypotheses
    hypotheses: List[str] = []
    sources_for_completions: List[str] = []

    for i, completion in enumerate(completions):
        # Extract hypothesis from completion
        try:
            raw_response = completion[0]["content"]
        except Exception:
            raw_response = str(completion)

        hypothesis = postprocess_translation(raw_response)
        hypotheses.append(hypothesis)

        # Get source text for grouping
        if i < len(source_texts):
            sources_for_completions.append(str(source_texts[i]).strip())
        else:
            sources_for_completions.append("__default__")

    # Group indices by source text
    source_to_indices: Dict[str, List[int]] = defaultdict(list)
    for i, src in enumerate(sources_for_completions):
        source_to_indices[src].append(i)

    # Calculate Self-BLEU reward for each completion
    rewards = [1.0] * n  # Default to max diversity (no others to compare)

    for source, indices in source_to_indices.items():
        if len(indices) <= 1:
            # Can't compute self-BLEU with only one completion
            continue

        # Compute self-BLEU for each completion in this group
        for idx in indices:
            hyp_i = hypotheses[idx]
            if not hyp_i:
                rewards[idx] = 0.0
                continue

            # Compute BLEU of this completion against all others
            bleu_scores: List[float] = []
            for other_idx in indices:
                if other_idx == idx:
                    continue
                hyp_j = hypotheses[other_idx]
                if not hyp_j:
                    continue

                try:
                    # BLEU(hypothesis_i, reference=hypothesis_j)
                    bleu = sacrebleu.sentence_bleu(
                        hyp_i,
                        [hyp_j],
                        smooth_method="exp",
                        use_effective_order=True,
                    )
                    bleu_score = float(getattr(bleu, "score", 0.0)) / 100.0
                    bleu_scores.append(bleu_score)
                except Exception:
                    bleu_scores.append(0.0)

            if bleu_scores:
                # Self-BLEU = average BLEU against all other completions
                self_bleu = sum(bleu_scores) / len(bleu_scores)
                # Reward = 1 - self_bleu (lower similarity = higher reward)
                reward = 1.0 - self_bleu
                reward = max(0.0, min(1.0, reward))
                rewards[idx] = reward

                if debug:
                    print(f"[compute_self_bleu_reward] idx={idx}", flush=True)
                    print(f"  hypothesis: {hyp_i}...", flush=True)
                    print(f"  num_comparisons: {len(bleu_scores)}", flush=True)
                    print(f"  self_bleu: {self_bleu:.4f}", flush=True)
                    print(f"  reward: {reward:.4f}", flush=True)

    return rewards


# ---------------------------------------------------------------------------
# Length Penalty Reward
# ---------------------------------------------------------------------------

def compute_length_penalty_reward(
    completions: List[List[Dict[str, str]]],
    answer: List[str],
    **kwargs: Any,
) -> List[float]:
    """
    Log-ratio length penalty for direct translation.

    Penalises translations whose word count deviates from the reference using
    the absolute log-ratio: penalty = -|ln(l_gen / l_ref)|.

    This creates a symmetric "V" shape centred at the reference length:
      - A translation that is 2× too long is penalised exactly as much as one
        that is 2× too short (both yield ≈ -0.693).
      - Small deviations (±10 %) incur only a tiny penalty (≈ -0.095), so
        natural length variation is not over-punished.
      - The penalty is capped at -2.0 to prevent it from drowning out BLEU/COMET
        gains when the model occasionally produces very short/long output.

    Word count is used instead of character count because it better reflects
    informational content across languages.

    Interpretation:
      - reward =  0.0 : perfect length match
      - reward ≈ -0.7 : 2× too long or 0.5× too short
      - reward = -2.0 : cap — extremely mis-sized output

    Args:
        completions: List of completions produced by the policy.
        answer:      List of reference translations used to gauge expected length.
        **kwargs:    Unused extra keyword arguments (kept for API compatibility).

    Returns:
        List of reward scores (floats) in [-2.0, 0.0], one per completion.
    """
    import math

    n = len(completions)
    if n == 0:
        return []

    rewards: List[float] = []

    for completion, ref in zip(completions, answer):
        try:
            raw_response = completion[0]["content"]
        except Exception:
            raw_response = str(completion)

        hypothesis = postprocess_translation(raw_response)

        l_gen = len(hypothesis.split())
        l_ref = len(ref.split())

        if l_ref == 0:
            rewards.append(0.0)
            continue

        ratio = l_gen / l_ref
        penalty = -abs(math.log(ratio)) if ratio > 0 else -2.0
        reward = float(max(penalty, -2.0))

        rewards.append(reward)

        if debug:
            print(f"[compute_length_penalty_reward]", flush=True)
            print(f"  hypothesis words: {l_gen}", flush=True)
            print(f"  reference words:  {l_ref}", flush=True)
            print(f"  ratio:   {ratio:.4f}", flush=True)
            print(f"  penalty: {penalty:.4f}", flush=True)
            print(f"  reward:  {reward:.4f}", flush=True)

    return rewards


# ---------------------------------------------------------------------------
# Dummy Reward (zero signal placeholder)
# ---------------------------------------------------------------------------

def compute_dummy_reward(
    completions: List[List[Dict[str, str]]],
    answer: List[str],
    **kwargs: Any,
) -> List[float]:
    """
    Dummy reward that always returns 0.0 for every completion.

    Used as a no-op placeholder to occupy a reward slot (e.g. in place of a
    diversity reward) while keeping BLEU and COMET weights fixed.  The weight
    assigned to this function in the config is effectively absorbed without
    any training signal.

    Args:
        completions: List of completions produced by the policy.
        answer: List of reference translations (unused).
        **kwargs: Unused extra keyword arguments.

    Returns:
        List of 0.0 floats, one per completion.
    """
    return [0.0] * len(completions)


# Simple registry so we can easily look up reward functions from config.
REWARD_REGISTRY: Dict[str, Callable[..., List[float]]] = {
    "bleu": compute_bleu_reward,
    "comet": compute_comet_reward,
    "loo_diversity": compute_loo_diversity_reward,
    "self_bleu": compute_self_bleu_reward,
    "length_penalty": compute_length_penalty_reward,
    "dummy": compute_dummy_reward,
}

