
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModel

MODEL = "sentence-transformers/all-MiniLM-L6-v2"

torch.set_num_threads(2)

print("Loading tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(MODEL)

print("Loading model...")
model = AutoModel.from_pretrained(
    MODEL,
    use_safetensors=True
)
model.eval()


def encode(texts):
    inputs = tokenizer(
        texts,
        padding=True,
        truncation=True,
        max_length=256,
        return_tensors="pt"
    )

    with torch.inference_mode():
        outputs = model(**inputs)

        token_embeddings = outputs.last_hidden_state

        mask = (
            inputs["attention_mask"]
            .unsqueeze(-1)
            .float()
        )

        summed = (token_embeddings * mask).sum(dim=1)
        counts = mask.sum(dim=1).clamp(min=1e-9)

        embeddings = summed / counts

        embeddings = torch.nn.functional.normalize(
            embeddings,
            p=2,
            dim=1
        )

    return embeddings.cpu().numpy()


documents = [
    "The restaurant was quiet and the food was excellent.",
    "The pasta was delicious and the dining room was peaceful.",
    "The restaurant was noisy and the food was terrible.",
    "The restaurant was not quiet.",
    "There is plenty of parking nearby.",
    "The staff was friendly and attentive.",
    "The neighborhood around the restaurant was quiet."
]

queries = [
    "Quiet restaurant with excellent food",
    "Delicious food",
    "Friendly staff",
    "Not noisy"
]

document_vectors = encode(documents)
query_vectors = encode(queries)

print("\nDocument shape:", document_vectors.shape)
print("Query shape:", query_vectors.shape)

print(
    "Document vector norms:",
    np.linalg.norm(document_vectors, axis=1)
)

for query, query_vector in zip(queries, query_vectors):

    scores = document_vectors @ query_vector
    ranked_indices = np.argsort(-scores)

    print("\n" + "=" * 70)
    print("QUERY:", query)
    print("=" * 70)

    for rank, index in enumerate(ranked_indices, 1):
        print(
            f"{rank}. {scores[index]:.4f} | "
            f"{documents[index]}"
        )

assert document_vectors.shape == (7, 384)
assert query_vectors.shape == (4, 384)

assert np.allclose(
    np.linalg.norm(document_vectors, axis=1),
    1.0,
    atol=1e-5
)

print("\nSemantic embedding verification: PASS")
