# AutoStream AI Sales Agent

A conversational AI agent for **AutoStream** — a fictional SaaS video editing platform.  
Built with **LangGraph + Claude 3 Haiku** as part of the ServiceHive / Inflx ML Intern assignment.

---

## 🚀 How to Run Locally

### 1. Clone the Repository
```bash
git clone https://github.com/sayedani-29/autostream-agent.git
cd autostream-agent
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Set Your API Key
```bash
cp .env.example .env
# Edit .env and paste your API key

```

### 4. Run the Agent
```bash
python main.py
```

---

## 🗂️ Project Structure

```
autostream-agent/
├── main.py                          # Entry point (CLI chat loop)
├── requirements.txt
├── .env.example
├── knowledge_base/
│   └── autostream_kb.json           # RAG knowledge base (pricing + policies)
├── agent/
│   ├── graph.py                     # LangGraph state machine (core agent logic)
│   └── rag.py                       # Knowledge base loader + formatter
└── tools/
    └── lead_capture.py              # Mock lead capture function
```

---

## 🏗️ Architecture (~200 words)

### Why LangGraph?

LangGraph was chosen over AutoGen because it provides **explicit, auditable state transitions** — critical for a lead-capture workflow where the agent must not trigger the CRM tool prematurely. LangGraph's `StateGraph` lets us define each step (classify → route → respond) as a named node with clear edges, making the flow easy to debug and extend.

### How State is Managed

A single `AgentState` TypedDict is passed through every node in the graph. It holds:
- `messages` — the full conversation history (LangChain message objects), accumulated across all turns using `operator.add`
- `intent` — the last classified user intent (`greeting`, `product_inquiry`, `high_intent`)
- `lead_name`, `lead_email`, `lead_platform` — progressively filled as the user provides details
- `lead_step` — tracks which field is being collected (`name → email → platform → done`)
- `lead_captured` — boolean flag set after `mock_lead_capture()` is called

The routing logic checks `lead_step` first — so even if the user's tone changes mid-collection, the agent stays on track and keeps collecting lead data rather than switching intent modes.

### RAG Pipeline

The knowledge base (`autostream_kb.json`) is loaded at startup and injected directly into the system prompt for every product-inquiry response. This is a **prompt-injection RAG** pattern — simple, fast, and effective for a small, static knowledge base. For a production system, this would be replaced with vector embeddings + semantic search (e.g., FAISS or Pinecone).

---

## 💬 WhatsApp Integration via Webhooks

To deploy this agent on WhatsApp:

1. **Register a WhatsApp Business API account** via Meta for Developers and create a webhook endpoint.

2. **Set up a webhook server** (Flask/FastAPI) that receives `POST` requests from WhatsApp when a user sends a message. The payload contains the sender's phone number and message text.

3. **Map WhatsApp sessions to agent state**: Use the sender's phone number as a session key. Persist `AgentState` in Redis or a database so state survives across webhook calls (since HTTP is stateless).

4. **Process and respond**: On each incoming webhook, load the user's state, append the new `HumanMessage`, run `graph.invoke(state)`, save the updated state, and send the AI's reply back via the WhatsApp API (`POST /messages`).

5. **Handle media**: WhatsApp supports buttons and list messages — these can be used to present plan choices (Basic vs Pro) as interactive options.

```
WhatsApp User → Meta Webhook → FastAPI Server → LangGraph Agent → WhatsApp API → User
                                     ↕
                               Redis (State Store)
```

---

## 🧪 Example Conversation

```
🤖 AutoStream: Hi! Welcome to AutoStream. How can I help you today?

👤 You: Hi! What are your pricing plans?
🤖 AutoStream: We have two plans:
  - Basic Plan ($29/month): 10 videos/month, 720p resolution
  - Pro Plan ($79/month): Unlimited videos, 4K, AI captions, 24/7 support

👤 You: I want to try the Pro plan for my YouTube channel.
🤖 AutoStream: That's awesome! 🎉 Could I start with your full name?

👤 You: Alex Johnson
🤖 AutoStream: Nice to meet you, Alex! What's your email address?

👤 You: alex@gmail.com
🤖 AutoStream: Got it! Which platform do you create content for?

👤 You: YouTube
✅ LEAD CAPTURED SUCCESSFULLY
🤖 AutoStream: You're all set, Alex! We'll reach out to alex@gmail.com shortly.
```

---

## 📋 Evaluation Checklist

| Criteria | Implementation |
|---|---|
| Intent Detection | 3-class classifier node (`classify_intent`) |
| RAG | JSON knowledge base injected into system prompt |
| State Management | LangGraph `AgentState` TypedDict across all turns |
| Tool Calling | `mock_lead_capture()` called only after all 3 fields collected |
| Code Structure | Modular: `agent/`, `tools/`, `knowledge_base/` |
| Deployability | Stateless graph; state can be persisted externally for WhatsApp |
