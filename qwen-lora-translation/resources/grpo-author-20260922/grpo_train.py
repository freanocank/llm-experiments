"""
GRPO (Group Relative Policy Optimization) Training Script for Machine Translation

This script mirrors the structure of `sft_train.py` but uses TRL's GRPOTrainer
to optimize a translation model using a BLEU-based reward.

Usage:
    python -m src.grpo_train
    python -m src.grpo_train --config-name=training/grpo
"""

import os
os.environ["UNSLOTH_VLLM_STANDBY"] = "1"

import sys
from pathlib import Path

# Add src directory to Python path to allow imports when script is run directly
# This is critical because when running with absolute path, Python doesn't add the script's directory to sys.path
# Also important when Hydra changes working directory during initialization
_script_file = Path(__file__).resolve()
_src_dir = _script_file.parent
_src_dir_str = str(_src_dir)

# Add to sys.path if not already present
if _src_dir_str not in sys.path:
    sys.path.insert(0, _src_dir_str)
    
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import hydra
from omegaconf import DictConfig, OmegaConf

# Load environment variables from .env file if it exists
try:
    from dotenv import load_dotenv

    env_path = Path(__file__).parent.parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)
        print(f"Loaded environment variables from {env_path}")
except ImportError:
    print("Warning: python-dotenv not installed. Install with: pip install python-dotenv")

# Set HF_HOME from environment or use default
cache_dir = os.environ.get("HF_HOME", "/arf/scratch/zyirmibesoglu/hf_cache")
os.environ["HF_HOME"] = cache_dir

import torch
from datasets import Dataset

# CRITICAL: Import unsloth FIRST to apply patches to TRL before importing GRPOConfig
# This ensures we get UnslothGRPOConfig which supports vllm_sampling_params
from unsloth import FastLanguageModel  # This applies patches to TRL
from trl import GRPOConfig, GRPOTrainer  # Now this will be the patched version

from data_utils import load_parallel_dataset, format_dataset_for_training
from train_utils import (
    load_model_and_tokenizer,
    setup_peft_model,
    resolve_output_dir,
    print_gpu_stats,
    run_post_training_inference,
    run_evaluation,
    load_token_limits
)
from reward import REWARD_REGISTRY


def build_reward_functions(cfg: DictConfig):
    """
    Build list of reward functions and their weights from config.

    cfg.reward.functions is expected to be a list of string names that
    index into REWARD_REGISTRY.
    
    cfg.reward.weights is an optional dict mapping function names to weights.
    If not provided, all functions are weighted equally (1.0).

    Returns:
        Tuple of (reward_funcs, reward_weights)
    """
    reward_cfg = cfg.get("reward", {})
    func_names = list(getattr(reward_cfg, "functions", []))

    if not func_names:
        raise ValueError("No reward functions specified in cfg.reward.functions.")

    # Get weights dict from config (optional)
    weights_dict = dict(getattr(reward_cfg, "weights", {}))

    reward_funcs = []
    reward_weights = []
    
    for name in func_names:
        if name not in REWARD_REGISTRY:
            raise ValueError(f"Unknown reward function '{name}'. Available: {list(REWARD_REGISTRY.keys())}")
        reward_funcs.append(REWARD_REGISTRY[name])
        # Default weight is 1.0 if not specified
        weight = weights_dict.get(name, 1.0)
        reward_weights.append(float(weight))

    # Print reward configuration
    print("\nReward functions:")
    for name, weight in zip(func_names, reward_weights):
        print(f"  - {name}: weight={weight}")
    total_weight = sum(reward_weights)
    print(f"  Total weight: {total_weight}")

    return reward_funcs, reward_weights

def run_grpo_training(cfg: DictConfig):
    """
    Run GRPO training with the provided configuration.

    Args:
        cfg: Hydra configuration object

    Returns:
        Tuple of (trained_model, tokenizer, model_save_dir)
    """
    print("=" * 80)
    print("Starting GRPO Training")
    print("=" * 80)

    # Print initial GPU stats
    start_gpu_memory, _ = print_gpu_stats()

    # Parse direction
    direction = cfg.training.direction
    dir_parts = direction.split("_")
    if len(dir_parts) != 2:
        raise ValueError(f"Invalid direction format: {direction}. Expected 'src_tgt' (e.g., 'en_tr')")
    src_lang, tgt_lang = dir_parts

    # Resolve output directory
    output_dir = resolve_output_dir(cfg.training.output_dir)
    # Canonical identifier for this configuration; also used as the W&B run_name
    experiment_name = getattr(cfg, "experiment_name", "grpo_experiment")
    model_save_dir = output_dir / experiment_name
    model_save_dir.mkdir(parents=True, exist_ok=True)

    print(f"Model will be saved to: {model_save_dir}")

    # Load training dataset
    print("\nLoading training dataset...")
    train_dataset = load_parallel_dataset(
        data_cfg=cfg.data,
        split="train",
        direction=direction,
    )

    print(f"Loaded {len(train_dataset)} training examples.")

    # Load token limits from JSON based on domain and direction
    # CRITICAL: Token limits MUST come from token_limits.json, never from training or model config
    domain = cfg.data.domain
    token_limits = load_token_limits(domain, direction)
    max_seq_length = token_limits['max_seq_length']
    max_prompt_length = token_limits['max_prompt_length']
    max_completion_length = token_limits['max_completion_length']

    # Load model and tokenizer
    print("\nLoading model and tokenizer...")
    chat_template = getattr(cfg.model, "chat_template", None)
    # Enable fast_inference if vLLM is being used for GRPO training
    use_vllm = getattr(cfg.training, "use_vllm", False)
    model, tokenizer = load_model_and_tokenizer(
        model_name=cfg.model.name,
        adapter_path=getattr(cfg.model, "adapter_path", None),
        max_seq_length=max_seq_length,  # Use value from token_limits.json
        load_in_4bit=cfg.model.load_in_4bit,
        inference=False,
        chat_template=chat_template,
        fast_inference=use_vllm,  # Enable vLLM engine when using vLLM for GRPO
    )

    # Setup LoRA adapters
    print("\nSetting up LoRA adapters...")
    lora_cfg = cfg.lora
    model = setup_peft_model(
        model,
        r=lora_cfg.r,
        lora_alpha=lora_cfg.lora_alpha,
        lora_dropout=lora_cfg.lora_dropout,
        target_modules=list(lora_cfg.target_modules),
        bias=lora_cfg.bias,
        use_gradient_checkpointing=lora_cfg.use_gradient_checkpointing,
        use_rslora=lora_cfg.use_rslora,
        random_state=lora_cfg.random_state,
    )
    
    # Verify vLLM engine is available if using vLLM
    if use_vllm:
        if hasattr(model, 'vllm_engine'):
            print("✓ vLLM engine is ready for GRPO training")
        else:
            print("⚠ Warning: use_vllm=True but model.vllm_engine not found. "
                  "Ensure fast_inference=True was passed when loading the model.")

    # Format dataset for GRPO
    print("\nFormatting dataset for GRPO...")
    train_dataset = format_dataset_for_training(
        train_dataset,
        src_lang=src_lang,
        tgt_lang=tgt_lang,
        model_name=cfg.model.name,
        mode="grpo"
    )

    print("\n" + "=" * 80)
    print("Sample GRPO Training Example")
    print("=" * 80)
    sample = train_dataset[0]
    print("Prompt messages:")
    for msg in sample["prompt"]:
        print(f"  [{msg.get('role', '?')}]: {msg.get('content', '')}")
    print(f"\nReference (answer): {sample['answer']}")
    print("=" * 80)

    # Build reward functions with weights
    reward_funcs, reward_weights = build_reward_functions(cfg)

    # Training hyperparameters
    # Note: max_prompt_length and max_completion_length already loaded from token_limits.json above
    train_cfg = cfg.training
    batch_size = train_cfg.batch_size
    gradient_accumulation_steps = train_cfg.gradient_accumulation_steps
    num_generations = train_cfg.num_generations

    # Configure GRPO
    grpo_kwargs = {
        "temperature": getattr(train_cfg, "temperature", 1.0),
        "learning_rate": train_cfg.learning_rate,
        "weight_decay": train_cfg.weight_decay,
        "warmup_ratio": train_cfg.warmup_ratio,
        "lr_scheduler_type": train_cfg.lr_scheduler_type,
        "optim": train_cfg.optim,
        "logging_steps": train_cfg.logging_steps,
        "per_device_train_batch_size": batch_size,
        "gradient_accumulation_steps": gradient_accumulation_steps,
        "num_generations": num_generations,
        "max_prompt_length": max_prompt_length,
        "max_completion_length": max_completion_length,
        "save_steps": train_cfg.save_steps,
        "report_to": train_cfg.report_to,
        "output_dir": str(model_save_dir),
        "seed": train_cfg.seed,
        "reward_weights": reward_weights,  # Pass reward weights to GRPOConfig
        # Use the experiment_name as the W&B run name so reruns of the same
        # config share a human-readable identifier in the W&B UI.
        "run_name": experiment_name,
    }
    
    # Add beta (KL divergence penalty) if specified in config
    if hasattr(train_cfg, "beta") and train_cfg.beta is not None:
        grpo_kwargs["beta"] = train_cfg.beta
        print(f"Using beta (KL penalty): {train_cfg.beta}")

    # Use num_train_epochs if set, otherwise fall back to max_steps
    if hasattr(train_cfg, "num_train_epochs") and train_cfg.num_train_epochs is not None:
        grpo_kwargs["num_train_epochs"] = train_cfg.num_train_epochs
        print(f"Training for {train_cfg.num_train_epochs} epoch(s)")
    elif hasattr(train_cfg, "max_steps") and train_cfg.max_steps is not None:
        grpo_kwargs["max_steps"] = train_cfg.max_steps
        print(f"Training for {train_cfg.max_steps} steps")
    else:
        raise ValueError("Either 'num_train_epochs' or 'max_steps' must be specified in training config.")

    # Optional VLLM support (kept fully conditional on config)
    if getattr(train_cfg, "use_vllm", False):
        # Import vllm only if explicitly requested
        from vllm import SamplingParams  # type: ignore

        vllm_sampling_params = SamplingParams(
            temperature=getattr(train_cfg, "temperature", 1.0),  # Critical: pass temperature to vLLM
            min_p=getattr(train_cfg, "min_p", 0.1),
            top_p=getattr(train_cfg, "top_p", 1.0),
            top_k=getattr(train_cfg, "top_k", -1),
            seed=train_cfg.seed,
            stop=[tokenizer.eos_token],
            include_stop_str_in_output=True,
        )
        # Only set these in grpo_kwargs when VLLM is used (transformers rejects top_k=-1 when not using vLLM)
        grpo_kwargs["top_p"] = getattr(train_cfg, "top_p", 1.0)
        grpo_kwargs["top_k"] = getattr(train_cfg, "top_k", -1)
        grpo_kwargs["min_p"] = getattr(train_cfg, "min_p", 0.1)
        
        print(f"vLLM SamplingParams: temperature={vllm_sampling_params.temperature}, "
              f"top_p={vllm_sampling_params.top_p}, top_k={vllm_sampling_params.top_k}, min_p={vllm_sampling_params.min_p}")
        
        # Unsloth patches GRPOConfig to UnslothGRPOConfig which supports vllm_sampling_params
        # Verify the patch was applied by checking the signature
        import inspect
        grpo_sig = inspect.signature(GRPOConfig.__init__)
        if "vllm_sampling_params" in grpo_sig.parameters:
            grpo_kwargs["vllm_sampling_params"] = vllm_sampling_params
            print("✓ Successfully set vllm_sampling_params (Unsloth patched GRPOConfig detected)")
        elif "sampling_params" in grpo_sig.parameters:
            grpo_kwargs["sampling_params"] = vllm_sampling_params
            print("✓ Successfully set sampling_params (alternative parameter name)")
        else:
            # Fallback: try passing it anyway (should work with Unsloth's patched version)
            grpo_kwargs["vllm_sampling_params"] = vllm_sampling_params
            print("⚠ Warning: vllm_sampling_params not found in signature, but attempting to pass anyway. "
                  "If this fails, ensure Unsloth patches are applied before importing GRPOConfig.")
        
        # Set use_vllm flag
        grpo_kwargs["use_vllm"] = True
        
        # Add vLLM mode if specified (defaults to "server" if not set, but "colocate" is better for single-GPU)
        if hasattr(train_cfg, "vllm_mode"):
            grpo_kwargs["vllm_mode"] = train_cfg.vllm_mode
            print(f"vLLM mode: {train_cfg.vllm_mode}")
        else:
            # Default to colocate for better single-GPU usage
            grpo_kwargs["vllm_mode"] = "colocate"
            print("vLLM mode: colocate (default)")
        
        # Add vLLM GPU memory utilization if specified (only used in colocate mode)
        if hasattr(train_cfg, "vllm_gpu_memory_utilization"):
            grpo_kwargs["vllm_gpu_memory_utilization"] = train_cfg.vllm_gpu_memory_utilization
            print(f"vLLM GPU memory utilization: {train_cfg.vllm_gpu_memory_utilization}")

    training_args = GRPOConfig(**grpo_kwargs)

    # Setup GRPO trainer with weighted rewards
    # Note: reward_weights are passed via args (GRPOConfig), not directly to GRPOTrainer
    trainer = GRPOTrainer(
        model=model,
        processing_class=tokenizer,
        reward_funcs=reward_funcs,
        args=training_args,
        train_dataset=train_dataset,
    )

    print("\n" + "=" * 80)
    print("Starting GRPO Training")
    print("=" * 80)


    # Add this to the command to resume from checkpoint: +training.resume_from_checkpoint=latest
    resume_from_checkpoint = getattr(train_cfg, "resume_from_checkpoint", None)
    if resume_from_checkpoint:
        print(f"Resuming training from checkpoint: {resume_from_checkpoint}")
        trainer_stats = trainer.train(resume_from_checkpoint=True)
    else:
        trainer_stats = trainer.train()

    print("\n" + "=" * 80)
    print("GRPO Training Complete")
    print("=" * 80)

    # Print training stats if available
    try:
        print(f"Training time: {trainer_stats.metrics['train_runtime']:.2f} seconds")
        print(f"Training time: {trainer_stats.metrics['train_runtime'] / 60:.2f} minutes")
        if "train_loss" in trainer_stats.metrics:
            print(f"Final training loss: {trainer_stats.metrics['train_loss']:.4f}")
        if "reward_mean" in trainer_stats.metrics:
            print(f"Final mean reward: {trainer_stats.metrics['reward_mean']:.4f}")
    except Exception as exc:  # pragma: no cover - best-effort logging
        print(f"Could not print training stats: {exc}")

    # Print GPU usage
    try:
        used_memory = round(torch.cuda.max_memory_reserved() / 1024 / 1024 / 1024, 3)
        used_memory_for_lora = round(used_memory - start_gpu_memory, 3)
        print(f"Peak reserved memory: {used_memory} GB")
        print(f"Memory used for training: {used_memory_for_lora} GB")
    except Exception:
        pass

    # Save model and tokenizer
    print(f"\nSaving model to: {model_save_dir}")
    model.save_pretrained(model_save_dir)
    tokenizer.save_pretrained(model_save_dir)

    # Save config alongside the model
    config_file = model_save_dir / "training_config.yaml"
    with open(config_file, "w") as f:
        OmegaConf.save(cfg, f)
    print(f"Config saved to: {config_file}")

    return model, tokenizer, model_save_dir


@hydra.main(version_base=None, config_path="../conf", config_name="training/grpo")
def main(cfg: DictConfig) -> None:
    """Hydra entrypoint for GRPO training."""
    print("=" * 80)
    print("GRPO Training Pipeline (Unsloth)")
    print("=" * 80)
    print(f"Model: {cfg.model.name}")
    if getattr(cfg.model, "adapter_path", None):
        print(f"Starting from adapter: {cfg.model.adapter_path}")
    print(f"Direction: {cfg.training.direction}")
    if hasattr(cfg.training, "num_train_epochs") and cfg.training.num_train_epochs is not None:
        print(f"Epochs: {cfg.training.num_train_epochs}")
    elif hasattr(cfg.training, "max_steps") and cfg.training.max_steps is not None:
        print(f"Max steps: {cfg.training.max_steps}")
    print(f"Learning rate: {cfg.training.learning_rate}")
    print(f"LoRA rank: {cfg.lora.r}")
    print(f"Output directory: {cfg.training.output_dir}")
    if hasattr(cfg, "experiment_name"):
        print(f"Experiment name: {cfg.experiment_name}")
    print("=" * 80)

    model, tokenizer, model_save_dir = run_grpo_training(cfg)

    # Run inference if enabled
    if getattr(cfg.inference, "run_inference", False):
        input_texts, processed_translations, reference_translations, output_dir, output_filename = \
            run_post_training_inference(model, tokenizer, cfg, model_save_dir)
        
        # Run evaluation if enabled
        if getattr(cfg.evaluation, "run_eval", False):
            run_evaluation(
                input_texts,
                processed_translations,
                reference_translations,
                cfg,
                output_dir,
                output_filename
            )

    print("\n" + "=" * 80)
    print("GRPO Pipeline Complete!")
    print("=" * 80)
    print(f"Model saved to: {model_save_dir}")
    print("=" * 80)


if __name__ == "__main__":
    main()

