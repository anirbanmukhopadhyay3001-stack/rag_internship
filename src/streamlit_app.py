import streamlit as st
import chromadb
from sentence_transformers import SentenceTransformer
import requests
import json
import os

# ==========================================
# CONFIGURATION & CONSTANTS
# ==========================================
OLLAMA_URL = "http://10.49.118.229:11434/api/generate"
OLLAMA_MODEL = "llama3.2:1b"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
CHROMA_DB_DIR = "./chroma_db"
COLLECTION_NAME = "banking_policies"
POLICY_FILE = "banking_policy.txt"

# ==========================================
# INITIALIZATION FUNCTIONS
# ==========================================
@st.cache_resource
def load_embedding_model():
    """Loads the SentenceTransformer model for embeddings."""
    return SentenceTransformer(EMBEDDING_MODEL_NAME)

@st.cache_resource
def setup_chromadb():
    """Initializes the ChromaDB persistent client and collection."""
    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
    collection = client.get_or_create_collection(name=COLLECTION_NAME)
    return collection

def ensure_sample_policy_exists():
    """Creates a sample banking policy file if one doesn't exist."""
    if not os.path.exists(POLICY_FILE):
        sample_text = """
        1. Premium Checking Account: Requires a minimum balance of $5,000. No monthly fees. Includes free international wire transfers.
        2. Basic Savings Account: Earns 2.5% APY. Limit of 6 withdrawals per month. $5 monthly fee if balance falls below $300.
        3. Travel Rewards Credit Card: No foreign transaction fees. Earns 3x points on flights and hotels. Annual fee is $95.
        4. Home Loan: Fixed 30-year mortgage rates currently starting at 6.5%. Requires a minimum credit score of 680.
        5. Overdraft Protection: Links to a savings account. A $10 transfer fee applies each time overdraft protection is triggered.
        """
        with open(POLICY_FILE, "w", encoding="utf-8") as f:
            f.write(sample_text.strip())

def process_and_ingest_documents(collection, embedding_model):
    """Reads the policy text, splits it, embeds it, and stores it in ChromaDB."""
    if not os.path.exists(POLICY_FILE):
        return False
        
    with open(POLICY_FILE, "r", encoding="utf-8") as f:
        text = f.read()
    
    # Simple chunking by line/paragraph
    chunks = [chunk.strip() for chunk in text.split('\n') if len(chunk.strip()) > 10]
    
    if not chunks:
        return False

    # Generate embeddings
    embeddings = embedding_model.encode(chunks).tolist()
    ids = [f"doc_{i}" for i in range(len(chunks))]
    metadatas = [{"source": POLICY_FILE} for _ in chunks]

    # Upsert to ChromaDB
    collection.upsert(
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas,
        ids=ids
    )
    return True

# ==========================================
# RAG PIPELINE: RETRIEVAL & GENERATION
# ==========================================
def retrieve_context(query, collection, embedding_model, n_results=3):
    """Embeds the user query and retrieves top matching chunks from ChromaDB."""
    query_embedding = embedding_model.encode(query).tolist()
    
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results
    )
    
    if results['documents'] and len(results['documents']) > 0:
        return results['documents'][0], results['metadatas'][0]
    return [], []

def generate_response(query, context_chunks):
    """Sends the strict prompt, context, and query to Ollama to generate a response."""
    
    # Answer Contract: Strict Prompt Engineering
    context_text = "\n".join([f"- {chunk}" for chunk in context_chunks])
    prompt = f"""You are a professional Banking Product Assistant. Use ONLY the following context to answer the user's question. 
If the answer is not explicitly stated in the context, politely reply: "I'm sorry, I cannot answer that based on the provided banking policies." Do not invent or guess any information.

Context:
{context_text}

Question: {query}

Answer:"""

    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=30)
        response.raise_for_status()
        return response.json().get("response", "Error: No response generated.")
    except requests.exceptions.RequestException as e:
        return f"Error connecting to Ollama: {e}\n\nPlease ensure Ollama is running locally and the model '{OLLAMA_MODEL}' is pulled."

# ==========================================
# STREAMLIT UI
# ==========================================
def main():
    st.set_page_config(page_title="Banking Assistant (RAG)", page_icon="🏦", layout="wide")
    
    # Initialize environment
    ensure_sample_policy_exists()
    embedding_model = load_embedding_model()
    chroma_collection = setup_chromadb()
    
    st.title("🏦 Banking Product Assistant")
    st.markdown(f"**Powered by:** Local RAG | ChromaDB | Ollama (`{OLLAMA_MODEL}`)")

    # Sidebar
    with st.sidebar:
        st.header("⚙️ System Status")
        if st.button("Reload Banking Policies"):
            with st.spinner("Processing documents..."):
                success = process_and_ingest_documents(chroma_collection, embedding_model)
                if success:
                    st.success("Policies successfully embedded into ChromaDB!")
                else:
                    st.error("Failed to process documents.")
        
        st.divider()
        st.header("💡 Sample Questions")
        samples = [
            "What is the minimum balance for a Premium Checking Account?",
            "What happens if I overdraw my account?",
            "Tell me about the travel rewards credit card.",
            "What are your current auto loan rates?" # Triggers the safe "I don't know" rule
        ]
        
        for q in samples:
            if st.button(q, use_container_width=True):
                # Put the sample question into the chat input
                st.session_state.sample_query = q

    # Initialize chat history
    if "messages" not in st.session_state:
        st.session_state.messages = []
        # Run document ingestion on first load
        process_and_ingest_documents(chroma_collection, embedding_model)

    # Display chat messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if "sources" in message and message["sources"]:
                with st.expander("View Source Context"):
                    for idx, src in enumerate(message["sources"]):
                        st.caption(f"{idx+1}. {src}")

    # Handle Input (either from chat_input or sidebar sample buttons)
    user_query = st.chat_input("Ask about our banking products...")
    
    if "sample_query" in st.session_state and st.session_state.sample_query:
        user_query = st.session_state.sample_query
        st.session_state.sample_query = None # clear it

    if user_query:
        # 1. Add user message to UI
        st.session_state.messages.append({"role": "user", "content": user_query})
        with st.chat_message("user"):
            st.markdown(user_query)

        # 2. RAG Pipeline Execution
        with st.chat_message("assistant"):
            with st.spinner("Searching policies and generating response..."):
                # Retrieve
                context_chunks, metadata = retrieve_context(user_query, chroma_collection, embedding_model)
                
                # Generate
                answer = generate_response(user_query, context_chunks)
                
                # Display output
                st.markdown(answer)
                
                # Display sources if any were found
                if context_chunks:
                    with st.expander("View Source Context"):
                        for idx, chunk in enumerate(context_chunks):
                            st.caption(f"**Chunk {idx+1}:** {chunk}")
                
                # 3. Save to history
                st.session_state.messages.append({
                    "role": "assistant", 
                    "content": answer,
                    "sources": context_chunks
                })

if __name__ == "__main__":
    main()