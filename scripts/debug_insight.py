import sys
import os
# Add current directory to path
sys.path.append(os.getcwd())

from backend.agent.insight_engine import insight_engine
from backend.rag.retriever import retrieve_context
from backend.rag.prompts import INSIGHT_PROMPT

def debug_chat(query):
    print(f"--- DEBUG CHAT: '{query}' ---")
    context = retrieve_context(query)
    print(f"Retrieved Context length: {len(context)}")
    
    analysis_instruction = "IMPORTANT: Perform STRATEGIC ANALYSIS..."
    
    if context:
        prompt = f"{INSIGHT_PROMPT.format(context=context, query=query)}\n\n{analysis_instruction}"
    else:
        prompt = f"Fallback Prompt for: {query}\n\n{analysis_instruction}"
        
    print(f"\n--- FULL PROMPT SENT TO AI ---\n{prompt[:500]}...\n")
    
    try:
        response = insight_engine.generate_insight(query)
        print(f"\n--- AI RESPONSE ---\n{response}\n")
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    test_queries = [
        "hi",
        "tell me about new drug in the market",
        "what is the latest about Pfizer?"
    ]
    for q in test_queries:
        debug_chat(q)
