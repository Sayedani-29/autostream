"""
agent/rag.py
RAG pipeline - loads and formats the AutoStream knowledge base.
"""

import json
import os


def load_knowledge_base(kb_path: str = None) -> dict:
    """Load the knowledge base from a JSON file."""
    if kb_path is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        kb_path = os.path.join(base_dir, "knowledge_base", "autostream_kb.json")
    with open(kb_path, "r") as f:
        return json.load(f)


def format_knowledge_base(kb: dict) -> str:
    """Format the knowledge base into a clean string for the system prompt."""
    lines = []
    lines.append(f"## About {kb['company']}")
    lines.append(kb["description"])
    lines.append("")
    lines.append("## Pricing Plans")
    for plan_key, plan in kb["plans"].items():
        lines.append(f"### {plan['name']} — {plan['price']}")
        for feature in plan["features"]:
            lines.append(f"  - {feature}")
        lines.append("")
    lines.append("## Company Policies")
    for policy_name, policy_text in kb["policies"].items():
        lines.append(f"- **{policy_name.capitalize()}**: {policy_text}")
    lines.append("")
    lines.append("## FAQ")
    for faq in kb["faq"]:
        lines.append(f"Q: {faq['question']}")
        lines.append(f"A: {faq['answer']}")
        lines.append("")
    return "\n".join(lines)


def get_rag_context() -> str:
    """Main entry point: returns formatted knowledge base string."""
    kb = load_knowledge_base()
    return format_knowledge_base(kb)
