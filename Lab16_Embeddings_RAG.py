# # =====================================================================
# # Lab16 - Embeddings (GloVe-50) + RAG with a Local LLM
# # =====================================================================
# # Diagram: Lab16_Embeddings_RAG.png (drawn on excalidraw.com)
# #
# # Part A - EMBEDDINGS: every word becomes 50 numbers. Similar meaning -> close vectors.
# # Part B - RAG: find the right notes with embeddings, then let an LLM answer from them.
# #
# # Needs:  pip install gensim requests
# #         Ollama running locally with a model:  ollama pull gemma3:1b
# # =====================================================================

import numpy as np
import requests
import gensim.downloader as api

LLM = "gemma3:1b"                                  # any local Ollama model


def cosine(a, b):                                  # 1 = same direction, 0 = unrelated
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


# # =====================================================================
# # DEMO 1 - A word is a vector of 50 numbers
# # =====================================================================
# print("\n========== DEMO 1: Word -> vector ==========")
glove = api.load("glove-wiki-gigaword-50")         # 400,000 words x 50 numbers (66 MB, cached)
# print("vocab size:", len(glove.index_to_key))
# print("'king' =", glove["king"][:8].round(2), "... (50 numbers)")


# # =====================================================================
# # DEMO 2 - Similar meaning -> similar vectors
# # =====================================================================
# print("\n========== DEMO 2: Similarity ==========")
# for a, b in [("king", "queen"), ("cat", "dog"), ("cat", "car"), ("pizza", "burger"), ("pizza", "python")]:
#     print(f"  {a:6s} vs {b:7s}: {cosine(glove[a], glove[b]):.2f}")
# print("closest to 'cricket':", [w for w, _ in glove.most_similar("cricket", topn=5)])


# # =====================================================================
# # DEMO 3 - Vector maths on meaning
# # =====================================================================
# print("\n========== DEMO 3: Analogies ==========")
# for pos, neg in [(["king", "woman"], ["man"]), (["paris", "india"], ["france"]), (["walking", "swam"], ["walked"])]:
#     ans = glove.most_similar(positive=pos, negative=neg, topn=1)[0][0]
#     print(f"  {pos[0]} - {neg[0]} + {pos[1]} = {ans}")


# # =====================================================================
# # DEMO 4 - Sentence embedding = average of its word vectors
# # =====================================================================
# print("\n========== DEMO 4: Sentence -> vector ==========")


STOP = {"the", "is", "a", "an", "of", "to", "in", "on", "and", "or", "be", "i", "my", "if", "what", "when", "can", "are", "for", "it"}


def embed(text):                                   # skip filler words, they blur the meaning
    words = [w for w in text.lower().replace(".", " ").replace("?", " ").split()
             if w in glove and w not in STOP]
    return np.mean([glove[w] for w in words], axis=0)


# s1, s2, s3 = "When is the homework due", "Assignments must be submitted before Sunday", "The model reached 98 percent accuracy"
# print(f"  '{s1}'\n    vs '{s2}': {cosine(embed(s1), embed(s2)):.2f}")
# print(f"    vs '{s3}': {cosine(embed(s1), embed(s3)):.2f}")
# print("  -> matched by MEANING, even with no common words")


# # =====================================================================
# # DEMO 5 - RETRIEVAL: find the notes that answer the question
# # =====================================================================
# print("\n========== DEMO 5: Retrieve ==========")
notes = open("Lab16_class_notes.txt").read().strip().split("\n")
note_vecs = [embed(n) for n in notes]              # embed every note ONCE (a tiny "vector database")


def retrieve(question, k=2):
    q = embed(question)
    scores = [cosine(q, v) for v in note_vecs]
    best = np.argsort(scores)[::-1][:k]
    return [(scores[i], notes[i]) for i in best]


# question = "What happens if I submit my homework late?"
# print("Q:", question)
# for score, note in retrieve(question):
#     print(f"  {score:.2f} | {note}")


# =====================================================================
# DEMO 6 - RAG: Retrieve + Augment the prompt + Generate with local LLM
# =====================================================================
print("\n========== DEMO 6: RAG with local LLM ==========")


def ask_llm(prompt):
    r = requests.post("http://localhost:11434/api/generate",
                      json={"model": LLM, "prompt": prompt, "stream": False})
    return r.json()["response"].strip().strip("*")


def rag(question):
    context = "\n".join(note for _, note in retrieve(question))
    prompt = f"Answer using ONLY these notes. Keep it to one sentence.\n\nNotes:\n{context}\n\nQuestion: {question}"
    return ask_llm(prompt)


for q in ["What happens if I submit my homework late?", "When is the doubt session?"]:
    print("\nQ:", q)
    print("  LLM alone :", ask_llm(q + " Answer in one sentence."))
    print("  With RAG  :", rag(q))

print("\nTakeaway:")
print("  - Embedding = meaning as numbers. Close vectors = similar meaning.")
print("  - RAG = find relevant text with embeddings, paste it into the prompt, let the LLM answer.")
print("  - The LLM alone guesses. With RAG it answers from YOUR data.")
