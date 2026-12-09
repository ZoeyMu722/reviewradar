
"""Verify local Qwen generation on the development machine."""

import time

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


MODEL = "Qwen/Qwen2.5-0.5B-Instruct"

torch.set_num_threads(2)

print("Torch:", torch.__version__)
print("Model:", MODEL)

start = time.perf_counter()

tokenizer = AutoTokenizer.from_pretrained(MODEL)

model = AutoModelForCausalLM.from_pretrained(
    MODEL,
    torch_dtype=torch.float32,
    use_safetensors=True
).eval()

load_seconds = time.perf_counter() - start

print(f"Model loading: {load_seconds:.2f}s")

parameters = sum(p.numel() for p in model.parameters())

memory_mb = sum(
    p.numel() * p.element_size()
    for p in model.parameters()
) / 1024**2

print(f"Parameters: {parameters:,}")
print(f"Parameter memory: {memory_mb:.2f} MiB")

messages = [
    {
        "role": "system",
        "content": (
            "You are a restaurant review assistant. "
            "Use only the provided evidence. "
            "Cite the evidence ID for every observation. "
            "Do not invent missing information."
        )
    },
    {
        "role": "user",
        "content": (
            "User preference: quiet restaurant "
            "with excellent food.\n\n"
            "E1: Restaurant A has delicious pizza.\n"
            "E2: Restaurant A is extremely loud.\n"
            "E3: Restaurant B has excellent pasta.\n"
            "E4: Restaurant B has a quiet dining room.\n\n"
            "Which restaurant better matches the user? "
            "Answer in two short sentences with citations."
        )
    }
]

tokens = tokenizer.apply_chat_template(
    messages,
    add_generation_prompt=True,
    return_dict=True,
    return_tensors="pt"
)

start = time.perf_counter()

with torch.inference_mode():
    output = model.generate(
        **tokens,
        max_new_tokens=100,
        do_sample=False,
        pad_token_id=tokenizer.eos_token_id
    )

generation_seconds = time.perf_counter() - start

generated = output[0, tokens["input_ids"].shape[1]:]

answer = tokenizer.decode(
    generated,
    skip_special_tokens=True
)

print("\n" + "=" * 60)
print("GENERATED ANSWER")
print("=" * 60)
print(answer)

print("\nGenerated tokens:", len(generated))
print(f"Generation time: {generation_seconds:.2f}s")

print(
    f"Speed: "
    f"{len(generated) / max(generation_seconds, 1e-9):.2f}"
    " tokens/s"
)
