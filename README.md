# 🧠 M' OS — Founder AI Operating System (Free Tier)

M' OS is a Telegram-first AI Operating System designed to help founders operate, analyze, and grow their business using AI.

It acts as a Chief of Staff, executing workflows like:
- Daily briefings
- Competitor research
- Document analysis

---

# 🚀 What This Is

M' OS is NOT a chatbot.

It is:
A structured AI system that combines context + skills + commands.

---

# 🧱 Core Architecture

M' OS follows a 3-layer AIOS model:

## 1. Context (Memory)
Stores business knowledge.

Directory:
context/

Examples:
- Competitors
- Market data
- Business info

---

## 2. Capabilities (Execution)

Directory:
.claude/

### Skills
Define HOW tasks are executed  
Path: .claude/skills/

### Commands
Define WHEN tasks run  
Path: .claude/commands/

---

## 3. Workspace (Outputs)

Directory:
workspace/

Stores:
- Reports
- Generated outputs

---

# ⚙️ How It Works

1. User sends command via Telegram  
2. Bot receives input  
3. Orchestrator processes request  
4. Relevant skill is executed  
5. Output is sent back to Telegram  

---

# 🧠 Example Flow

/email

→ Runs email summary  
→ Uses email summarization + context  
→ Returns structured report  

---

# 📂 Project Structure (MVP)

m-os/
├── CLAUDE.md
├── context/
├── .claude/
├── apps/
├── workspace/
├── data/
├── tests
├── .env.example
├── .gitignore
├── README.md

---

# 🛠️ Setup Instructions

## 1. Clone the Repository

git clone <your-repo-url>  
cd m-os

---

## 2. Install Dependencies

pip install -r requirements.txt

---

## 3. Configure Environment

Create a .env file:

TELEGRAM_BOT_TOKEN=add your telegram token  
OPENROUTER_API_KEY=add your api key
OPENROUTER_MODEL=add your model

---

## 4. Run the System

python apps/command/main.py

---

# 🤖 Commands (MVP)

| Command | Description |
|--------|------------|
| /email | Summarize inbox or pasted email text |
| /research | Analyze competitors and get strategic insights using the single OpenRouter key |
| /document-reviewer | Review contracts, NDAs, agreements, and policies |

---

# 🧠 Design Principles

- Command-driven (no automation in free tier)
- Context-aware (uses stored business data)
- Integrations on demand (add API keys per skill)
- Structured outputs (clear, actionable)
- Telegram-first UX

---

# 🚫 Free Tier Limitations

- No automation (scheduled tasks)
- Limited skills
- Single general assistant

**Integrations:** Available on per-skill basis. Add API keys to `.env` as needed (e.g., Gmail, Stripe, etc.).

---

# 🔥 Future (Paid Tier)

- Custom AI agents (CFO, CMO, COO)
- Deep integrations (CRM, Stripe, Notion)
- Automation (daily reports, alerts)
- Business-specific AI workflows

---

# 🧠 Philosophy

Don’t just answer. Operate.

M' OS is designed to:
- Reduce decision fatigue
- Provide clarity
- Enable fast execution

---

# 🧑‍💻 Development Notes

Start simple:

1. Build one working command (/email)  
2. Connect it to one skill  
3. Ensure end-to-end flow works  
4. Expand gradually  

---

# 📌 Status

MVP in development

---

# ⚡ Built For

- Founders  
- Operators  
- Builders who want leverage through AI  