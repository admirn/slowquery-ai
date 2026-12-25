"""Week 3, day 1: see embeddings in action.

Run:  python scripts/embedding_playground.py

EXERCISE: implement cosine_similarity() without any library.
"""

import math

from ollama import Client

MODEL = "nomic-embed-text"

SENTENCES = [
    "How do I speed up a query that filters on email?",
    "Create a B-tree index on the column used in the WHERE clause.",
    "A sequential scan reads every row in the table.",
    "Docker containers find each other by service name.",
    "My favourite food is burek.",
]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """How similar two vectors are: 1.0 = same direction, ~0 = unrelated."""
    dot = sum(x * y for x, y in zip(a, b))
    length_a = math.sqrt(sum(x**2 for x in a))
    length_b = math.sqrt(sum(y**2 for y in b))
    return dot / (length_a * length_b)


def main() -> None:
    client = Client()
    vectors = client.embed(model=MODEL, input=SENTENCES).embeddings
    print(f"Each sentence became a vector of {len(vectors[0])} numbers.")
    print(f"First 5 numbers of sentence 1: {[round(x, 3) for x in vectors[0][:5]]}\n")

    question = vectors[0]
    print(f"Similarity to: {SENTENCES[0]!r}\n")
    scored = [(cosine_similarity(question, v), s) for v, s in zip(vectors[1:], SENTENCES[1:])]
    for score, sentence in sorted(scored, reverse=True):
        print(f"  {score:.3f}  {sentence}")


if __name__ == "__main__":
    main()
