import os
import json
from pathlib import Path

import torch
import pandas as pd
from omegaconf import DictConfig
from unsloth import FastLanguageModel
from unsloth.chat_templates import get_chat_template

from data_utils import load_parallel_dataset, format_dataset_with_chat_template
from eval_utils import evaluate_all


def resolve_output_dir(output_dir_str: str) -> Path:
    """
    Resolve output directory path, merging with HOMEPATH if relative.
    
    Args:
        output_dir_str: Output directory path (relative or absolute)
        
    Returns:
        Resolved Path object
    """
    homepath = os.environ.get("HOMEPATH", "")
    
    if homepath and not Path(output_dir_str).is_absolute():
        output_dir_str = str(Path(homepath) / output_dir_str)
    
    output_dir = Path(output_dir_str)
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def print_gpu_stats():
    """Print current GPU memory statistics."""
    if torch.cuda.is_available():
        gpu_stats = torch.cuda.get_device_properties(0)
        reserved_memory = round(torch.cuda.max_memory_reserved() / 1024 / 1024 / 1024, 3)
        max_memory = round(gpu_stats.total_memory / 1024 / 1024 / 1024, 3)
        print(f"GPU: {gpu_stats.name}")
        print(f"Max memory: {max_memory} GB")
        print(f"Reserved memory: {reserved_memory} GB")
        return reserved_memory, max_memory
    return 0, 0


def _apply_qwen3_no_thinking_chat_template(tokenizer):
    """
    Apply a custom chat template to disable thinking/reasoning for Qwen3 models.

    The template wraps assistant responses in <translation>...</translation> tags
    and omits the <think> block that Qwen3 defaults to, preventing reasoning output
    during training and inference.
    """
    translation_start = "<translation>"
    translation_end = "</translation>"

    chat_template = (
        "{% for message in messages %}"
            "{% if message['role'] == 'system' %}"
                "{{ '<|im_start|>system\n' + message['content'] + '<|im_end|>\n' }}"
            "{% elif message['role'] == 'user' %}"
                "{{ '<|im_start|>user\n' + message['content'] + '<|im_end|>\n' }}"
            "{% elif message['role'] == 'assistant' %}"
                "{{ '<|im_start|>assistant\n" + translation_start + "' + message['content'] + '" + translation_end + "<|im_end|>\n' }}"
            "{% endif %}"
        "{% endfor %}"
        "{% if add_generation_prompt %}"
            "{{ '<|im_start|>assistant\n" + translation_start + "' }}"
        "{% endif %}"
    )

    tokenizer.chat_template = chat_template
    print("Applied Qwen3 no-thinking chat template with <translation> tags.")
    return tokenizer


def load_model_and_tokenizer(
    model_name: str,
    adapter_path: str = None,
    max_seq_length: int = 256,
    load_in_4bit: bool = True,
    inference: bool = False,
    use_gpu: bool = True,
    cache_dir: str = "/arf/scratch/zyirmibesoglu/hf_cache",
    chat_template: str = None,
    fast_inference: bool = False,
):
    """
    Load Unsloth model and tokenizer.
    
    Args:
        model_name: Base model name or path
        adapter_path: Optional path to LoRA adapter (if provided, used as model path)
        max_seq_length: Maximum sequence length
        load_in_4bit: Whether to use 4-bit quantization
        inference: If True, enable fast inference mode
        use_gpu: Whether to use GPU (unused but kept for compatibility)
        cache_dir: Cache directory (unused but kept for compatibility)
        chat_template: Optional chat template name to apply (e.g., "llama-3.1", "qwen-2.5")
        fast_inference: If True, enable vLLM fast inference (creates vllm_engine). Required for GRPO with vLLM.
        
    Returns:
        Tuple of (model, tokenizer)
    """
    # If adapter_path is provided, use it as the model path; otherwise use model_name
    model_path = adapter_path if adapter_path else model_name
    print(f"Loading model from: {model_path}")
    
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=model_path,
        max_seq_length=max_seq_length,
        load_in_4bit=load_in_4bit,
        fast_inference=fast_inference,  # Enable vLLM engine for GRPO training
    )

    model_name_lower = model_name.lower()
    is_qwen3 = "qwen3" in model_name_lower
    is_qwen2_5 = "qwen2.5" in model_name_lower or "qwen2_5" in model_name_lower
    is_llama = "llama" in model_name_lower

    if is_qwen3 and not is_qwen2_5 and not is_llama:
        # Override with no-thinking template; ignore any chat_template config value
        tokenizer = _apply_qwen3_no_thinking_chat_template(tokenizer)
    elif chat_template:
        print(f"Applying chat template: {chat_template}")
        tokenizer = get_chat_template(
            tokenizer,
            chat_template=chat_template,
        )
    
    if inference:
        # Enable fast inference
        FastLanguageModel.for_inference(model)
    
    return model, tokenizer


def setup_peft_model(
    model,
    r: int = 32,
    lora_alpha: int = 64,
    lora_dropout: float = 0,
    target_modules: list = None,
    bias: str = "none",
    use_gradient_checkpointing: str = "unsloth",
    use_rslora: bool = True,
    random_state: int = 42,
):
    """
    Setup LoRA adapters for training using Unsloth's optimized PEFT.
    
    Args:
        model: The base model to add LoRA adapters to
        r: LoRA rank (higher = more capacity but slower). Suggested: 8, 16, 32, 64, 128
        lora_alpha: LoRA alpha scaling factor (typically 2*r for faster training)
        lora_dropout: Dropout rate (0 is optimized)
        target_modules: List of modules to apply LoRA to
        bias: Bias training mode ("none" is optimized)
        use_gradient_checkpointing: Gradient checkpointing mode ("unsloth" uses 30% less VRAM)
        use_rslora: Whether to use rank-stabilized LoRA
        random_state: Random seed for reproducibility
        
    Returns:
        Model with LoRA adapters attached
    """
    # Check if model already has PEFT adapters
    try:
        from peft import PeftModel
        has_peft = isinstance(model, PeftModel)
    except ImportError:
        # If PEFT is not available, assume no adapters
        has_peft = False
    
    if has_peft:
        print("Model already has LoRA adapters. Skipping setup_peft_model.")
        print("Will continue training with existing adapters.")
        return model
    
    if target_modules is None:
        target_modules = [
            "q_proj", "k_proj", "v_proj", "o_proj",
            "gate_proj", "up_proj", "down_proj",
        ]
    
    print(f"Setting up LoRA with r={r}, lora_alpha={lora_alpha}")
    print(f"Target modules: {target_modules}")
    
    model = FastLanguageModel.get_peft_model(
        model,
        r=r,
        target_modules=target_modules,
        lora_alpha=lora_alpha,
        lora_dropout=lora_dropout,
        bias=bias,
        use_gradient_checkpointing=use_gradient_checkpointing,
        random_state=random_state,
        use_rslora=use_rslora,
        loftq_config=None,
    )
    
    return model


def run_post_training_inference(
    model,
    tokenizer,
    cfg: DictConfig,
    model_save_dir: Path,
) -> tuple:
    """
    Run inference on test set after training.
    
    Uses the shared run_batch_inference function from unsloth_infer.py.
    
    Args:
        model: Trained model
        tokenizer: Tokenizer
        cfg: Configuration object
        model_save_dir: Directory where model was saved
        
    Returns:
        Tuple of (input_texts, processed_translations, reference_translations, output_dir, output_filename)
    """
    print("\n" + "=" * 80)
    print("Running Post-Training Inference")
    print("=" * 80)
    
    # Parse direction
    direction = cfg.training.direction
    src_lang, tgt_lang = direction.split("_")
    
    # Enable inference mode
    FastLanguageModel.for_inference(model)
    
    # Load test dataset
    print(f"\nLoading test dataset (split: {cfg.inference.split})...")
    test_dataset = load_parallel_dataset(
        data_cfg=cfg.data,
        split=cfg.inference.split,
        direction=direction
    )
    
    # Ensure left padding for batch generation
    tokenizer.padding_side = "left"
    
    # Format for inference (source only, with generation prompt)
    print("Formatting dataset for inference...")
    test_dataset = format_dataset_with_chat_template(
        test_dataset, tokenizer, src_lang, tgt_lang,
        model_name=cfg.model.name
    )
    
    # Extract data
    input_texts = test_dataset["source"]
    input_prompts = test_dataset["text"]
    reference_translations = test_dataset["target"]
    
    device = "cuda" if torch.cuda.is_available() else "cpu"
    
    # Generation settings
    generation_kwargs = {
        "max_new_tokens": cfg.inference.max_new_tokens,
        "num_return_sequences": 1,
        "use_cache": True,
        "do_sample": cfg.inference.do_sample,
    }
    
    # Run inference using shared function (lazy import to avoid circular dependency)
    from unsloth_infer import run_batch_inference
    processed_translations, generated_translations, full_generated_translations = run_batch_inference(
        model=model,
        tokenizer=tokenizer,
        input_prompts=input_prompts,
        batch_size=cfg.inference.batch_size,
        generation_kwargs=generation_kwargs,
        device=device,
        print_progress=True,
    )
    
    # Print samples
    print("\n" + "=" * 80)
    print("Sample Results")
    print("=" * 80)
    for i in range(min(5, len(input_texts))):
        print(f"Input: {input_texts[i]}")
        print(f"Generated: {processed_translations[i]}")
        print(f"Reference: {reference_translations[i]}")
        print()
    
    # Save results
    experiment_name = getattr(cfg, "experiment_name", "experiment")
    test_filename = cfg.data.test_filename
    output_filename = f"{test_filename}_{experiment_name}"
    
    # Save to model directory
    csv_file = model_save_dir / f"{output_filename}.csv"
    txt_file = model_save_dir / f"{output_filename}.{tgt_lang}"
    
    # Create DataFrame
    results_df = pd.DataFrame({
        'source': input_texts,
        'input_prompt': input_prompts,
        'full_generated_translation': full_generated_translations,
        'generated_translation': generated_translations,
        'processed_translation': processed_translations,
        'reference_translation': reference_translations
    })
    results_df.to_csv(csv_file, index=False)
    
    # Save text file
    with open(txt_file, 'w', encoding='utf-8') as f:
        for translation in processed_translations:
            f.write(translation.strip() + "\n")
    
    print(f"\nResults saved to:")
    print(f"  CSV: {csv_file}")
    print(f"  Text file: {txt_file}")
    
    return input_texts, processed_translations, reference_translations, model_save_dir, output_filename


def run_evaluation(
    input_texts: list,
    processed_translations: list,
    reference_translations: list,
    cfg: DictConfig,
    output_dir: Path,
    output_filename: str,
):
    """
    Run evaluation on inference results.
    
    Args:
        input_texts: Source texts
        processed_translations: Model predictions
        reference_translations: Ground truth translations
        cfg: Configuration object
        output_dir: Directory to save results
        output_filename: Base filename for results
    """
    print("\n" + "=" * 80)
    print("Running Evaluation")
    print("=" * 80)
    
    eval_cfg = cfg.evaluation
    direction = cfg.training.direction
    
    print(f"Metrics: {list(eval_cfg.metrics)}")
    
    # Run evaluation
    eval_results = evaluate_all(
        sources=input_texts,
        references=reference_translations,
        hypotheses=processed_translations,
        metrics=list(eval_cfg.metrics),
        direction=direction,
        bleurt_checkpoint=getattr(eval_cfg, "bleurt_checkpoint", None),
        xcomet_model=getattr(eval_cfg, "xcomet_model", "Unbabel/XCOMET-XXL"),
        comet_kiwi_model=getattr(eval_cfg, "comet_kiwi_model", "Unbabel/wmt22-cometkiwi-da"),
        xcomet_batch_size=getattr(eval_cfg, "xcomet_batch_size", 32),
        comet_kiwi_batch_size=getattr(eval_cfg, "comet_kiwi_batch_size", 128),
        bleurt_batch_size=getattr(eval_cfg, "bleurt_batch_size", 128)
    )
    
    # Save results
    results_file = output_dir / f"{output_filename}_results.json"
    with open(results_file, 'w', encoding='utf-8') as f:
        json.dump(eval_results, f, indent=2, ensure_ascii=False)
    
    print(f"\nEvaluation results saved to: {results_file}")
    
    # Print summary
    print("\nEvaluation Summary:")
    for metric_name, metric_result in eval_results["metrics"].items():
        if isinstance(metric_result, dict):
            if "score" in metric_result:
                score_val = metric_result["score"]
                print(f"  {metric_name}: {score_val:.4f}" if score_val is not None else f"  {metric_name}: Error")
            elif "mean_score" in metric_result:
                score_val = metric_result["mean_score"]
                print(f"  {metric_name}: {score_val:.4f}" if score_val is not None else f"  {metric_name}: Error")
            elif "system_score" in metric_result:
                score_val = metric_result["system_score"]
                print(f"  {metric_name}: {score_val:.4f}" if score_val is not None else f"  {metric_name}: Error")
            else:
                print(f"  {metric_name}: {metric_result}")
        else:
            print(f"  {metric_name}: {metric_result}")
    
    print("=" * 80)
    
    return eval_results

def load_token_limits(domain: str, direction: str) -> dict:
    """
    Load token limits from token_limits.json based on domain and language direction.
    
    Args:
        domain: Domain name (e.g., 'literary', 'news')
        direction: Language direction (e.g., 'en_tr', 'de_en')
    
    Returns:
        Dictionary with token limit keys: max_seq_length, max_prompt_length, max_completion_length
    
    Raises:
        ValueError: If domain or direction not found in token_limits.json
        FileNotFoundError: If token_limits.json doesn't exist
    """
    # Get path to token_limits.json (in conf folder, one level up from src)
    token_limits_path = Path(__file__).parent.parent / "conf" / "token_limits.json"
    
    if not token_limits_path.exists():
        raise FileNotFoundError(
            f"Token limits file not found at: {token_limits_path}\n"
            "Please ensure conf/token_limits.json exists."
        )
    
    # Load token limits
    with open(token_limits_path, 'r') as f:
        token_limits = json.load(f)
    
    # Check if domain exists
    if domain not in token_limits:
        available_domains = list(token_limits.keys())
        raise ValueError(
            f"Domain '{domain}' not found in token_limits.json.\n"
            f"Available domains: {available_domains}"
        )
    
    # Check if direction exists for this domain
    if direction not in token_limits[domain]:
        available_directions = list(token_limits[domain].keys())
        raise ValueError(
            f"Direction '{direction}' not found for domain '{domain}' in token_limits.json.\n"
            f"Available directions for '{domain}': {available_directions}"
        )
    
    limits = token_limits[domain][direction]
    
    print(f"\nLoaded token limits from token_limits.json:")
    print(f"  Domain: {domain}")
    print(f"  Direction: {direction}")
    print(f"  max_seq_length: {limits['max_seq_length']}")
    print(f"  max_prompt_length: {limits['max_prompt_length']}")
    print(f"  max_completion_length: {limits['max_completion_length']}")
    if 'notes' in limits:
        print(f"  Notes: {limits['notes']}")
    
    return limits