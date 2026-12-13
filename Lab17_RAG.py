# Lab17 - RAG on a real document
#
# In Lab16 we searched 10 short notes. Today we use a full handbook,
# so we first have to cut it into pieces (chunks).
#
# pip install numpy requests
# ollama pull gemma3:1b
# ollama pull nomic-embed-text
#
# Run this from the folder that has Lab17_course_handbook.txt

import numpy as np
import requests

OLLAMA = "http://localhost:11434"
LLM = "gemma3:1b"
EMBEDDER = "nomic-embed-text"


############################################
# 1. Load the document

text = open("Lab17_course_handbook.txt", encoding="utf-8").read()
print("words in document:", len(text.split()))


############################################
# 2. Cut it into chunks
# Each chunk repeats the last 10 words of the previous one,
# so a sentence cut at the end of a chunk is not lost.

def chunk(text, size=40, overlap=10):
    words = text.split()
    chunks = []
    for start in range(0, max(len(words) - overlap, 1), size - overlap):
        chunks.append(" ".join(words[start:start + size]))
    return chunks


chunks = chunk(text)
print("\nchunks:", len(chunks))
for i, c in enumerate(chunks):
    print(i, c[:90])


############################################
# 3. Convert every chunk to a vector
# In Lab16 we took the average of word vectors, so "dog bites man" and
# "man bites dog" came out the same. This model reads the full sentence.

def embed(texts):
    r = requests.post(f"{OLLAMA}/api/embed", json={"model": EMBEDDER, "input": texts})
    r.raise_for_status()
    v = np.array(r.json()["embeddings"], dtype=np.float32)
    # make every vector length 1, then dot product gives cosine similarity
    return v / np.linalg.norm(v, axis=1, keepdims=True)


vectors = embed(chunks)
print("\nvectors shape:", vectors.shape)

# A vector database like Chroma or FAISS also stores vectors and searches them.
# For a small file a numpy array is enough.
np.save("Lab17_vectors.npy", vectors)


############################################
# 4. Find the chunks closest to the question

def retrieve(question, k=3):
    q = embed([question])[0]
    scores = vectors @ q
    best = np.argsort(scores)[::-1][:k]    # highest score first
    return [(int(i), float(scores[i])) for i in best]


question = "How many students can be in a project team?"
print("\nQuestion:", question)
for i, score in retrieve(question):
    print(round(score, 2), "chunk", i, "-", chunks[i][:80])


############################################
# 5. Give those chunks to the LLM and get the answer

MIN_SCORE = 0.2    # if the best chunk scores below this, we don't ask the LLM


def ask_llm(prompt):
    r = requests.post(f"{OLLAMA}/api/generate", json={"model": LLM, "prompt": prompt, "stream": False})
    r.raise_for_status()
    return r.json()["response"].strip()


def rag(question):
    hits = retrieve(question)
    if hits[0][1] < MIN_SCORE:
        return "I don't know - the handbook doesn't cover that.", []

    context = ""
    for i, score in hits:
        context += f"[{i}] {chunks[i]}\n"

    prompt = f"""You answer questions about a course using ONLY the numbered sources below.
Answer in one or two sentences and cite the source numbers like [3].
If the sources do not contain the answer, say you don't know.

Sources:
{context}
Question: {question}
Answer:"""
    return ask_llm(prompt), [i for i, score in hits]


while True:
    q = input("\nAsk (Enter to stop): ").strip()
    if not q:
        break
    answer, sources = rag(q)
    print("Answer:", answer)
    print("Chunks used:", sources)


############################################
# Practice
# 1. Change the chunk size to 15, then 150. Which answers get worse?
# 2. Ask "What is the capital of Australia?". Print the score of the best chunk
#    and find a MIN_SCORE that stops this question but not the real ones.
# 3. Add a new section to the handbook and ask a question about it.
