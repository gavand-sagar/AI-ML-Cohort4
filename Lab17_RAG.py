# =====================================================================
# Lab17 - RAG end to end: Chunk -> Embed -> Store -> Retrieve -> Generate
# =====================================================================
# Lab16 averaged GloVe word vectors and searched 10 one-line notes.
# Real RAG works on real documents, so today we build the full pipeline:
#
#   1. LOAD     read a document (Lab17_course_handbook.txt)
#   2. CHUNK    split it into small overlapping pieces
#   3. EMBED    turn each chunk into a vector with a SENTENCE embedding model
#   4. STORE    keep vectors in a tiny vector database (a numpy matrix)
#   5. RETRIEVE embed the question, find the top-k closest chunks
#   6. GENERATE give those chunks to the LLM, ask it to cite them
#   7. GUARD    if nothing is relevant enough, say "I don't know"
#
# Needs:  pip install numpy requests
#         Ollama running locally:  ollama pull gemma3:1b
#                                  ollama pull nomic-embed-text
# =====================================================================

import numpy as np
import requests

OLLAMA = "http://localhost:11434"
LLM = "gemma3:1b"                                  # the model that writes answers
EMBEDDER = "nomic-embed-text"                      # the model that makes vectors (768 numbers)


# =====================================================================
# STEP 1 - LOAD the document
# =====================================================================
print("\n========== STEP 1: Load ==========")
text = open("Lab17_course_handbook.txt", encoding="utf-8").read()
print(f"document: {len(text)} characters, {len(text.split())} words")


# =====================================================================
# STEP 2 - CHUNK: an LLM can't read a whole library, so cut it into pieces
# =====================================================================
# Too big  -> one chunk holds many topics, the match gets blurry.
# Too small -> a sentence loses its context ("It must use PyTorch" - what is "it"?).
# OVERLAP keeps a bit of the previous chunk so ideas are not cut in half.
print("\n========== STEP 2: Chunk ==========")


def chunk(text, size=40, overlap=10):              # size/overlap in words
    words = text.split()
    step = size - overlap
    return [" ".join(words[i:i + size]) for i in range(0, max(len(words) - overlap, 1), step)]


chunks = chunk(text)
print(f"{len(chunks)} chunks of ~40 words (10 words overlap)")
for i, c in enumerate(chunks[:]):
    print(f"  [{i}] {c[:90]}...")


# =====================================================================
# STEP 3 - EMBED: a sentence model reads the WHOLE chunk, word order included
# =====================================================================
# Lab16 averaged word vectors: "dog bites man" == "man bites dog".
# A sentence embedding model is a small neural network trained so that
# texts with the same meaning land close together.
print("\n========== STEP 3: Embed ==========")


def embed(texts):
    r = requests.post(f"{OLLAMA}/api/embed", json={"model": EMBEDDER, "input": texts})
    v = np.array(r.json()["embeddings"], dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)   # unit length -> dot product = cosine


vectors = embed(chunks)
print("vector matrix shape:", vectors.shape, " (chunks x numbers per chunk)")


# =====================================================================
# STEP 4 - STORE: our "vector database" is just that matrix + the chunk text
# =====================================================================
# Chroma / FAISS / pgvector do the same thing, plus fast search over millions of rows.
print("\n========== STEP 4: Store ==========")
np.save("Lab17_vectors.npy", vectors)
print("saved Lab17_vectors.npy - next run could load it instead of re-embedding")


# =====================================================================
# STEP 5 - RETRIEVE: one matrix multiply scores the question against every chunk
# =====================================================================
print("\n========== STEP 5: Retrieve ==========")


def retrieve(question, k=3):
    q = embed([question])[0]
    scores = vectors @ q                           # cosine similarity with ALL chunks at once
    best = np.argsort(scores)[::-1][:k]
    return [(int(i), float(scores[i])) for i in best]


question = "Can I still submit my assignment 4 days late?"
print("Q:", question)
for i, s in retrieve(question):
    print(f"  chunk {i:2d}  score {s:.2f} | {chunks[i][:80]}...")


# =====================================================================
# STEP 6 + 7 - GENERATE with citations, and GUARD against irrelevant questions
# =====================================================================
print("\n========== STEP 6/7: Generate + Guard ==========")
MIN_SCORE = 0.2                                   # tune this: below it, no chunk is really relevant


def ask_llm(prompt):
    r = requests.post(f"{OLLAMA}/api/generate", json={"model": LLM, "prompt": prompt, "stream": False})
    return r.json()["response"].strip()


def rag(question):
    hits = retrieve(question)
    if hits[0][1] < MIN_SCORE:                     # GUARD: don't let the LLM make things up
        return "I don't know - the handbook doesn't cover that.", []
    context = "\n".join(f"[{i}] {chunks[i]}" for i, _ in hits)
    prompt = ("You answer questions about a course using ONLY the numbered sources below.\n"
              "Answer in one or two sentences and cite the source numbers like [3].\n"
              "If the sources do not contain the answer, say you don't know.\n\n"
              f"Sources:\n{context}\n\nQuestion: {question}\nAnswer:")
    return ask_llm(prompt), [i for i, _ in hits]


while True:
    print('=============\n\n\n\n')     # off-topic -> should hit the guard
    q = input("Ask:")
    answer, sources = rag(q)
    print(f"\nQ: {q}\n  A: {answer}\n  sources: {sources}")


# =====================================================================
# TRY IT YOURSELF
# =====================================================================
# 1. Change chunk size to 15 and to 150. Which questions get worse? Why?
# 2. Set overlap=0. Look for an answer that now gets split across two chunks.
# 3. Raise MIN_SCORE to 0.75. Which real questions now get "I don't know"?
# 4. Add your own section to the handbook and ask about it - no retraining needed!

print("\nTakeaway:")
print("  - RAG pipeline = Load -> Chunk -> Embed -> Store -> Retrieve -> Generate.")
print("  - Chunk size and overlap decide what the retriever CAN find.")
print("  - Sentence embeddings beat averaged word vectors: they read the whole sentence.")
print("  - Cite sources and refuse when nothing matches - that's what makes RAG trustworthy.")
