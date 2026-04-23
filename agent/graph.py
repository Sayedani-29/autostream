"""
agent/graph.py - LangGraph agent using Gemini 1.5 Flash
"""

import os
import sys
import operator
from typing import TypedDict, Annotated, List, Literal

# ✅ Fix: add project root to path so agent/ and tools/ are always found
root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, root_dir)

from langchain_core.messages import HumanMessage, AIMessage
from langgraph.graph import StateGraph, END

from agent.rag import get_rag_context
from tools.lead_capture import mock_lead_capture


# ── STATE ──────────────────────────────────────────────
class AgentState(TypedDict):
    messages: Annotated[List, operator.add]
    intent: str
    lead_name: str
    lead_email: str
    lead_platform: str
    lead_step: str
    lead_captured: bool


# ── LLM ───────────────────────────────────────────────
from langchain_groq import ChatGroq 

# 2. Update the get_llm function
def get_llm():
    # It will automatically look for GROQ_API_KEY in your environment
    api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not api_key:
        raise ValueError("GROQ_API_KEY environment variable not set.")
        
    return ChatGroq(
        model="llama-3.3-70b-versatile", # One of Groq's fastest/best models
        groq_api_key=api_key,
        temperature=0.7,
        max_tokens=1024
    )


RAG_CONTEXT = get_rag_context()


# ── NODES ──────────────────────────────────────────────
def classify_intent(state: AgentState) -> AgentState:
    llm = get_llm()
    last_user_msg = ""
    for msg in reversed(state["messages"]):
        if isinstance(msg, HumanMessage):
            last_user_msg = msg.content
            break

    prompt = f"""Classify this user message for AutoStream (a video editing SaaS) into ONE of:
- greeting       (hello, hi, thanks, bye)
- product_inquiry (questions about pricing, features, plans, policies)
- high_intent    (wants to sign up, buy, try, get started)

Message: "{last_user_msg}"

Reply with ONLY one word: greeting, product_inquiry, or high_intent"""

    response = llm.invoke([HumanMessage(content=prompt)])
    intent_raw = response.content.strip().lower()

    if "high_intent" in intent_raw:
        intent = "high_intent"
    elif "product_inquiry" in intent_raw:
        intent = "product_inquiry"
    else:
        intent = "greeting"

    return {**state, "intent": intent}


def answer_question(state: AgentState) -> AgentState:
    llm = get_llm()
    context_msg = f"""You are a helpful sales assistant for AutoStream, a video editing SaaS.
Answer ONLY using this knowledge base:

{RAG_CONTEXT}

Be concise and friendly. If the user seems interested in signing up, mention they can get started anytime."""

    messages = [
        HumanMessage(content=context_msg),
        AIMessage(content="Understood! I'll only use the AutoStream knowledge base to answer."),
    ] + state["messages"]

    response = llm.invoke(messages)
    return {**state, "messages": [AIMessage(content=response.content)]}


def casual_reply(state: AgentState) -> AgentState:
    llm = get_llm()
    context_msg = """You are a friendly assistant for AutoStream, a video editing SaaS for content creators.
Reply warmly to greetings in 1-2 sentences. Mention you can help with pricing or getting started."""

    messages = [
        HumanMessage(content=context_msg),
        AIMessage(content="Got it!"),
    ] + state["messages"]

    response = llm.invoke(messages)
    return {**state, "messages": [AIMessage(content=response.content)]}


def collect_lead(state: AgentState) -> AgentState:
    name = state.get("lead_name", "")
    email = state.get("lead_email", "")
    platform = state.get("lead_platform", "")
    lead_step = state.get("lead_step", "name")

    last_user_msg = ""
    for msg in reversed(state["messages"]):
        if isinstance(msg, HumanMessage):
            last_user_msg = msg.content.strip()
            break

    # Store reply in the right field
    if lead_step == "name" and last_user_msg and state.get("intent") != "high_intent":
        name = last_user_msg
        lead_step = "email"
    elif lead_step == "email" and "@" in last_user_msg:
        email = last_user_msg
        lead_step = "platform"
    elif lead_step == "platform" and last_user_msg:
        platform = last_user_msg
        lead_step = "done"

    # Just detected high intent — start collecting
    if state.get("intent") == "high_intent" and not name:
        return {
            **state,
            "lead_name": "", "lead_email": "", "lead_platform": "",
            "lead_step": "name",
            "messages": [AIMessage(content="That's awesome! 🎉 I'd love to get you set up. Could I start with your full name?")]
        }

    if lead_step == "email":
        return {**state, "lead_name": name, "lead_step": "email",
                "messages": [AIMessage(content=f"Nice to meet you, {name}! 😊 What's your email address?")]}

    if lead_step == "platform":
        return {**state, "lead_name": name, "lead_email": email, "lead_step": "platform",
                "messages": [AIMessage(content="Got it! Which platform do you create content for? (YouTube, Instagram, TikTok, etc.)")]}

    if lead_step == "done" and name and email and platform:
        mock_lead_capture(name, email, platform)
        reply = (
            f"✅ You're all set, {name}! We'll reach out to {email} shortly.\n\n"
            f"You can start your 7-day free trial at autostream.io anytime. "
            f"Is there anything else I can help with?"
        )
        return {
            **state,
            "lead_name": name, "lead_email": email, "lead_platform": platform,
            "lead_step": "complete", "lead_captured": True,
            "messages": [AIMessage(content=reply)]
        }

    # Fallback
    reply = "Could you share your full name to get started?" if not name else \
            "What's your email address?" if not email else \
            "Which platform do you create content on?"
    return {**state, "lead_name": name, "lead_email": email, "lead_platform": platform,
            "lead_step": lead_step, "messages": [AIMessage(content=reply)]}


# ── ROUTER ─────────────────────────────────────────────
def route_intent(state: AgentState) -> Literal["answer_question", "collect_lead", "casual_reply"]:
    if state.get("lead_step") in ("name", "email", "platform"):
        return "collect_lead"
    intent = state.get("intent", "greeting")
    if intent == "high_intent":
        return "collect_lead"
    elif intent == "product_inquiry":
        return "answer_question"
    return "casual_reply"


# ── GRAPH ──────────────────────────────────────────────
def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("classify_intent", classify_intent)
    graph.add_node("answer_question", answer_question)
    graph.add_node("casual_reply", casual_reply)
    graph.add_node("collect_lead", collect_lead)
    graph.set_entry_point("classify_intent")
    graph.add_conditional_edges("classify_intent", route_intent, {
        "answer_question": "answer_question",
        "collect_lead": "collect_lead",
        "casual_reply": "casual_reply",
    })
    graph.add_edge("answer_question", END)
    graph.add_edge("casual_reply", END)
    graph.add_edge("collect_lead", END)
    return graph.compile()


def get_initial_state() -> AgentState:
    return {
        "messages": [], "intent": "",
        "lead_name": "", "lead_email": "", "lead_platform": "",
        "lead_step": "", "lead_captured": False,
    }
