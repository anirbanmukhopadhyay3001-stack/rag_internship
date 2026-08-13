from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

# -------------------------------
# Load Embedding Model
# -------------------------------
model = SentenceTransformer("all-MiniLM-L6-v2")

# -------------------------------
# Assignment 1: Prepare Chunks
# -------------------------------
chunks = [
    "Customers can open a savings account by submitting Aadhaar Card, PAN Card, passport-size photographs, and address proof.",
    "Fixed Deposit accounts provide higher interest rates than savings accounts. Interest rate depends on the tenure selected.",
    "Personal loans are available for salaried and self-employed customers. Customers must submit identity proof, address proof, income proof, and bank statements.",
    "Credit cards provide cashback, reward points, EMI facilities, airport lounge access, and secure online payments.",
    "Internet banking allows customers to transfer money, check account balance, pay utility bills, and download account statements."
]

print("=" * 60)
print("ASSIGNMENT 1")
print("=" * 60)

print("Number of Chunks:", len(chunks))

# Create embeddings
chunk_embeddings = model.encode(chunks)

print("Embedding Model: all-MiniLM-L6-v2")
print("Embedding Dimension:", len(chunk_embeddings[0]))

# -------------------------------
# Assignment 2: User Questions
# -------------------------------
questions = [
    "How can I open a savings account?",
    "What documents are required for a savings account?",
    "How do I apply for a personal loan?",
    "What are the benefits of a credit card?",
    "Can I transfer money using internet banking?"
]

print("\n")
print("=" * 60)
print("ASSIGNMENT 2")
print("=" * 60)

for question in questions:

    query_embedding = model.encode([question])

    scores = cosine_similarity(query_embedding, chunk_embeddings)[0]

    best_index = np.argmax(scores)

    print("\nQuestion:")
    print(question)

    print("\nBest Retrieved Chunk:")
    print(chunks[best_index])

    print("\nSimilarity Score:")
    print(scores[best_index])

    print("-" * 60)

# -------------------------------
# Retrieve Top-2 Chunks
# -------------------------------
print("\n")
print("=" * 60)
print("TOP-2 CHUNK RETRIEVAL")
print("=" * 60)

query = "How can I open a bank account?"

query_embedding = model.encode([query])

scores = cosine_similarity(query_embedding, chunk_embeddings)[0]

top_k = 2

top_indexes = scores.argsort()[::-1][:top_k]

print("\nUser Question:")
print(query)

for rank, index in enumerate(top_indexes, start=1):
    print("\nRank:", rank)
    print("Similarity Score:", scores[index])
    print("Retrieved Chunk:")
    print(chunks[index])

# -------------------------------
# Assignment 3
# -------------------------------
print("\n")
print("=" * 60)
print("ASSIGNMENT 3")
print("=" * 60)

print("\nExample 1")
print("Question: How do I start a bank account?")
print("Keyword Search may fail because the document contains 'open savings account' instead of 'start bank account'.")
print("Embedding Search understands that 'start' and 'open' have similar meanings.")

print("\nExample 2")
print("Question: What papers are needed to open an account?")
print("Keyword Search may fail because the document contains 'documents' instead of 'papers'.")
print("Embedding Search understands that 'papers' and 'documents' have similar meanings.")