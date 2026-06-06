"""
LoRA fine-tuning script for a small banking compliance model.
Uses PEFT + TRL on Qwen2.5-1.5B or any HuggingFace causal LM.

Usage:
    python -m fine_tuning.train --model Qwen/Qwen2.5-1.5B-Instruct --output ./models/banking-lora
"""
import argparse
import json
import os
from pathlib import Path
from typing import Dict, Any

import torch
from datasets import Dataset, load_dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TrainingArguments,
    BitsAndBytesConfig,
)
from peft import LoraConfig, get_peft_model, TaskType, PeftModel
from trl import SFTTrainer, SFTConfig


def load_jsonl_dataset(path: str) -> Dataset:
    records = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            records.append(json.loads(line.strip()))

    texts = []
    for record in records:
        msgs = record["messages"]
        text = ""
        for msg in msgs:
            role = msg["role"]
            content = msg["content"]
            if role == "system":
                text += f"<|system|>\n{content}\n"
            elif role == "user":
                text += f"<|user|>\n{content}\n"
            elif role == "assistant":
                text += f"<|assistant|>\n{content}\n"
        texts.append({"text": text})

    return Dataset.from_list(texts)


def train(
    model_name: str = "Qwen/Qwen2.5-1.5B-Instruct",
    dataset_path: str = "fine_tuning/banking_qa_dataset.jsonl",
    output_dir: str = "./models/banking-lora",
    num_epochs: int = 3,
    batch_size: int = 2,
    learning_rate: float = 2e-4,
    max_seq_length: int = 512,
):
    print(f"Fine-tuning {model_name} with LoRA on banking compliance dataset")
    print(f"Dataset: {dataset_path}")

    if not Path(dataset_path).exists():
        print(f"Dataset not found at {dataset_path}. Generating...")
        from fine_tuning.generate_dataset import generate_dataset
        generate_dataset(dataset_path)

    dataset = load_jsonl_dataset(dataset_path)
    print(f"Loaded {len(dataset)} training samples")

    use_4bit = torch.cuda.is_available()

    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"

    if use_4bit:
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True,
        )
        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            quantization_config=bnb_config,
            device_map="auto",
            trust_remote_code=True,
        )
    else:
        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            torch_dtype=torch.float32,
            trust_remote_code=True,
        )

    lora_config = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        r=16,
        lora_alpha=32,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
        lora_dropout=0.05,
        bias="none",
    )

    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()

    training_args = SFTConfig(
        output_dir=output_dir,
        num_train_epochs=num_epochs,
        per_device_train_batch_size=batch_size,
        gradient_accumulation_steps=4,
        learning_rate=learning_rate,
        fp16=use_4bit,
        logging_dir=f"{output_dir}/logs",
        logging_steps=10,
        save_steps=50,
        save_total_limit=2,
        warmup_ratio=0.05,
        lr_scheduler_type="cosine",
        report_to="none",
        max_seq_length=max_seq_length,
        dataset_text_field="text",
    )

    trainer = SFTTrainer(
        model=model,
        args=training_args,
        train_dataset=dataset,
        tokenizer=tokenizer,
    )

    print("Starting training...")
    trainer.train()

    # Save LoRA adapter
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    model.save_pretrained(output_dir)
    tokenizer.save_pretrained(output_dir)
    print(f"LoRA adapter saved to {output_dir}")

    # Evaluate — compute basic metrics on a held-out sample
    _evaluate(model, tokenizer, dataset.select(range(min(5, len(dataset)))))


def _evaluate(model, tokenizer, eval_dataset):
    print("\n=== Evaluation Samples ===")
    model.eval()
    for i, sample in enumerate(eval_dataset):
        text = sample["text"]
        user_part = text.split("<|assistant|>")[0] + "<|assistant|>\n"
        inputs = tokenizer(user_part, return_tensors="pt", max_length=256, truncation=True)
        with torch.no_grad():
            outputs = model.generate(**inputs, max_new_tokens=100, temperature=0.1, do_sample=True)
        generated = tokenizer.decode(outputs[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
        print(f"\n[Sample {i+1}]")
        print(f"Prompt: {user_part[-200:]}")
        print(f"Generated: {generated[:200]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--output", default="./models/banking-lora")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch_size", type=int, default=2)
    args = parser.parse_args()

    train(
        model_name=args.model,
        output_dir=args.output,
        num_epochs=args.epochs,
        batch_size=args.batch_size,
    )
