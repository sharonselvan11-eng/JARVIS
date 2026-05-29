import chromadb
from sentence_transformers import SentenceTransformer
import warnings
warnings.filterwarnings("ignore")

print("[SYS] Booting local embedding model. This may take a minute the first time as it downloads the offline brain...")
# This downloads a tiny, highly efficient open-source embedding model to your hard drive
encoder = SentenceTransformer("all-MiniLM-L6-v2")

# Initialize the local Vector Database (This creates a folder called 'jarvis_memory' in your project)
chroma_client = chromadb.PersistentClient(path="./jarvis_memory")
collection = chroma_client.get_or_create_collection(name="user_facts")

def add_memory(fact_id, text):
    """Converts a sentence to math and saves it permanently to the hard drive."""
    # 1. Convert text to a vector array
    vector = encoder.encode(text).tolist()
    
    # 2. Save it to the database
    collection.upsert(
        ids=[fact_id],
        embeddings=[vector],
        documents=[text]
    )
    print(f"[MEMORY SAVED] {text}")

def search_memory(question):
    """Converts a question to math and finds the closest stored memory."""
    print(f"\n[USER QUESTION] {question}")
    
    # 1. Convert the question to a vector
    query_vector = encoder.encode(question).tolist()
    
    # 2. Search the database for the 1 closest mathematical match
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=1
    )
    
    if results['documents'][0]:
        retrieved_fact = results['documents'][0][0]
        print(f"[JARVIS RECALLS] {retrieved_fact}")
        return retrieved_fact
    else:
        print("[JARVIS RECALLS] Nothing relevant found in memory.")
        return None

# ==========================================
# 1. LET'S TEACH JARVIS SOME FACTS
# ==========================================
print("\n--- INJECTING MEMORIES ---")
add_memory("fact_1", "I am an ECE student preparing for the 2027 GATE exam, aiming for Aerospace or Signal Processing.")
add_memory("fact_2", "I built a Python project called ModulAI that performs automatic modulation classification for radio signals.")
add_memory("fact_3", "I am developing a real-time telemetric data acquisition system for a karting competition.")
add_memory("fact_4", "I live in a college hostel where I have no Wi-Fi and lose phone access after 9 PM.")

# ==========================================
# 2. LET'S TEST HIS RECALL
# ==========================================
print("\n--- TESTING MEMORY RETRIEVAL ---")

# Notice how the question doesn't use the exact words from the memory, 
# but the math will still find the right answer!
search_memory("What did I code for that radio frequency project?")
search_memory("What test am I studying for?")
search_memory("Why can't I check my text messages late at night?")