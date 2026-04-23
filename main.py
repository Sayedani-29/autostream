"""
main.py - AutoStream AI Sales Assistant (Groq Edition)
"""

import os
import sys

# ✅ This ensures Python can always find the agent/ and tools/ folders
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from langchain_core.messages import HumanMessage, AIMessage
from agent.graph import build_graph, get_initial_state


BANNER = """
╔══════════════════════════════════════════════════════╗
║        AutoStream AI Sales Assistant                 ║
║        Powered by Llama 3 (Groq) + LangGraph         ║
║  Type 'quit' or 'exit' to end the conversation       ║
╚══════════════════════════════════════════════════════╝
"""

WELCOME_MSG = "Hi! 👋 Welcome to AutoStream. I can help you with pricing, features, or getting started. How can I help you today?"


def run_agent():
    print(BANNER)

    # Updated to check for GROQ_API_KEY
    api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not api_key:
        print("❌ ERROR: GROQ_API_KEY is not set.")
        print("   Run this first (PowerShell):")
        print('   $env:GROQ_API_KEY="your_groq_key_here"')
        sys.exit(1)

    graph = build_graph()
    state = get_initial_state()

    print(f"🤖 AutoStream: {WELCOME_MSG}\n")

    while True:
        try:
            user_input = input("👤 You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\nGoodbye! 👋")
            break

        if not user_input:
            continue

        if user_input.lower() in ("quit", "exit", "bye", "q"):
            print("🤖 AutoStream: Thanks for chatting! Have a great day 🎬")
            break

        state["messages"] = state["messages"] + [HumanMessage(content=user_input)]

        try:
            state = graph.invoke(state)
        except Exception as e:
            print(f"⚠️  Agent error: {e}")
            continue

        # Print the last AI response
        for msg in reversed(state["messages"]):
            if isinstance(msg, AIMessage):
                print(f"\n🤖 AutoStream: {msg.content}\n")
                break


if __name__ == "__main__":
    run_agent()