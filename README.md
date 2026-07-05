# 📘 OneBook AI — An Agentic Gamified Learning Platform

[![Kaggle AI Agents Capstone](https://img.shields.io/badge/Kaggle-AI%20Agents%20Capstone-blue.svg)](https://www.kaggle.com)
[![ADK 2.0](https://img.shields.io/badge/Google%20ADK-2.0.0-green.svg)](https://adk.dev)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue.svg)](https://www.python.org/)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-yellow.svg)](https://opensource.org/licenses/Apache-2.0)

**OneBook AI** is a state-of-the-art, AI-powered multi-agent learning platform built on top of the **Google Agent Development Kit (ADK) 2.0**. It transforms traditional online education into a highly personalized, adaptive, and engaging experience through game design and intelligent agent collaboration.

---

## 🎯 Problem Statement

Traditional online learning platforms present a significant challenge: **lack of personalization and low student engagement**. Learners are forced to go through static, one-size-fits-all content, which frequently results in boredom, decreased motivation, and high dropout rates. 

**OneBook AI** solves this issue by deploying a team of five specialized AI sub-agents that collaborate dynamically. The platform analyzes the student's goals, adaptively generates personalized learning roadmaps, tutors complex concepts using analogies, creates customized quizzes, grades performance, and incentivizes progression with gamified mechanics (XP, levels, badges, streaks, and quests).

---

## ✨ Key Features

- **🤖 Multi-Agent Architecture**: Coordinates five specialized agents managed by a central Orchestrator using `AgentTool` delegation.
- **🗺️ Personalized Learning Roadmaps**: Generates custom modular study plans tailored to specific student interests and domains.
- **👨‍🏫 AI Tutor**: Explains difficult technical concepts clearly using simple, student-level analogies.
- **📝 Adaptive Quiz Generation**: Creates challenging multiple-choice questions custom-tailored to the student's progress.
- **📊 Learning Progress Tracking**: Audits student history, quiz results, and activity timelines.
- **🏆 XP, Levels, and Badges**: Incentivizes learning with gamified rewards, streaks, level-ups, and custom achievements.
- **💡 Recommendation Agent**: Analyzes weakness profiles to suggest focused revision tasks and schedule next missions.
- **🔌 MCP Server Integration**: Leverages the Model Context Protocol to statefully persist student profiles and fetch reference study libraries.
- **🛡️ Security Layer**: Protects session data via PII scrubbing, prompt injection guards, academic honesty checks, and structured JSON audit logging.

---

## 🛠️ Technology Stack

| Component | Technology | Description |
|-----------|------------|-------------|
| **Core Framework** | **Google ADK 2.0** | Workflow orchestration graph and multi-agent management |
| **Language** | **Python 3.11 - 3.13** | Core business logic and server integration |
| **Model** | **Gemini 2.5 Flash** | Advanced natural language reasoning and content generation |
| **Storage API** | **FastMCP (Stdio)** | Model Context Protocol for secure local data & tool serving |
| **Local Serving** | **FastAPI & Uvicorn** | Web interface backends and ambient mode operations |
| **Package Manager**| **uv** | Pinned, reproducible dependency management and execution |
| **Automation** | **Make** | Unified developer command workflow targets |

---

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/<your-username>/onebook-ai.git
cd onebook-ai
```

### 2. Set Up Environment Variables
Create a `.env` file in the project folder with your credentials:
```env
GOOGLE_API_KEY=your_gemini_api_key_here
GOOGLE_GENAI_USE_VERTEXAI=False
GEMINI_MODEL=gemini-2.5-flash
```
*Get your API key from [Google AI Studio](https://aistudio.google.com/apikey).*

### 3. Install Dependencies
```bash
make install
```

### 4. Start the Interactive Playground UI
```bash
make playground
```
*Note: On Windows, access the playground directly at **http://127.0.0.1:18081**.*

---

## 📐 Architecture Diagram

```mermaid
graph TD
    START[User Input] --> SEC[Security Checkpoint Node]
    SEC -- "SECURITY_EVENT" --> SEC_ERR[Security Event Handler]
    SEC -- "pass" --> ORCH[Orchestrator Agent]
    
    ORCH -- "Delegate (AgentTool)" --> ROAD[Roadmap Agent]
    ORCH -- "Delegate (AgentTool)" --> TUT[Tutor Agent]
    ORCH -- "Delegate (AgentTool)" --> QUIZ[Quiz Agent]
    ORCH -- "Delegate (AgentTool)" --> EVAL[Evaluation Agent]
    ORCH -- "Delegate (AgentTool)" --> REC[Recommendation Agent]
    
    ROAD -- "save_learning_roadmap" --> MCP[MCP Database Server]
    TUT -- "search_study_library" --> MCP
    EVAL -- "update_student_profile" --> MCP
    REC -- "get_student_profile" --> MCP
    
    ORCH --> HITL{Roadmap Generated?}
    HITL -- "Yes" --> HITL_PAUSE[Human-in-the-loop: RequestInput]
    HITL_PAUSE -- "User approves/rejects" --> FINAL[Final Output Node]
    HITL -- "No" --> FINAL
    SEC_ERR --> FINAL
```

---

## ⚙️ How to Run

- **Interactive UI Testing (Playground)**:
  ```bash
  make playground
  ```
- **Local Server Mode (FastAPI)**:
  ```bash
  make run
  ```
- **Run Unit & Integration Tests**:
  ```bash
  make test
  ```

---

## 🧪 Sample Test Cases

### 1. Personalized Roadmap Creation (HITL Flow)
- **Input**: `"Create a gamified learning roadmap for learning Python Loops."`
- **Expected Action**: The Orchestrator routes the request to `roadmap_agent`. A custom roadmap is generated and saved to the MCP server. The workflow pauses at the HITL gate.
- **Check**: The UI displays a prompt asking: *"Do you approve this roadmap? (Reply 'yes' to unlock quests or describe changes)"*. Type `yes` to unlock the quests.

### 2. Tutor Assistance (MCP Study Library Search)
- **Input**: `"Explain what a loop is in programming with a simple analogy."`
- **Expected Action**: The Orchestrator routes the query to `tutor_agent`, which runs `search_study_library` on the MCP server, adapting the explanation with a simple analogy.
- **Check**: The UI outputs the concept explanation, analogy, and code snippet in a structured layout.

### 3. Quiz Evaluation & Profile Update (MCP Stats Update)
- **Input**: `"I have taken the quiz. Grade my answers: [0, 1, 0]."`
- **Expected Action**: The Orchestrator calls `evaluation_agent` to compare the answers. The agent calculates XP, calls `update_student_profile` on the MCP server to record progress, and details why answers were correct/incorrect.
- **Check**: The output displays a score out of 3, total XP points earned, and updated leveling statistics.

---

## 🔍 Troubleshooting

1. **Error: `[Errno 10048] address already in use`**
   - *Reason*: A previous playground instance is still running and blocking port 18081 or 8090.
   - *Fix*: Kill residual processes via PowerShell:
     ```powershell
     Get-Process -Id (Get-NetTCPConnection -LocalPort 18081, 8090 -ErrorAction SilentlyContinue).OwningProcess | Stop-Process -Force
     ```
2. **Error: `404 Model Not Found`**
   - *Reason*: The model specified in `.env` is retired or unsupported.
   - *Fix*: Make sure `GEMINI_MODEL=gemini-2.5-flash` (do not use `gemini-1.5-*`).
3. **Changes in code not appearing in playground**
   - *Reason*: Windows event loop conflicts with hot-reload in `adk web`.
   - *Fix*: Fully stop the playground server and relaunch it after making edits.

---

## 📍 Push to GitHub

1. Create a new repo at https://github.com/new
   - Name: `onebook-ai`
   - Visibility: Public or Private
   - Do NOT initialize with README (you already have one)

2. In your terminal, navigate into your project folder:
   ```bash
   cd onebook-ai
   git init
   git add .
   git commit -m "Initial commit: onebook-ai ADK agent"
   git branch -M main
   git remote add origin https://github.com/Pradeep007-1/onebook-ai.git
   git push -u origin main
   ```

3. Verify `.gitignore` includes:
   ```
   .env          ← your API key — must NEVER be pushed
   .venv/
   __pycache__/
   *.pyc
   .adk/
   ```

   ⚠️ **NEVER push `.env` to GitHub. Your API key will be exposed publicly.**

---

## 🔮 Future Enhancements

- **💻 React Web Dashboard**: A modern frontend dashboard built with Next.js and TailwindCSS for student statistics.
- **📱 Mobile App**: Companion iOS & Android applications built with Flutter for learning on the go.
- **🎙️ Voice Tutor**: High-fidelity real-time voice conversations using Gemini Live API.
- **📄 PDF Upload Support**: Adapt curriculum roadmaps automatically based on uploaded syllabi or textbook notes.
- **🥇 Global Leaderboards**: Introduce friendly competition with global and class-level weekly leaderboards.
- **👥 Peer Learning**: Enable peer study rooms and cooperative quests.
- **📈 AI Study Analytics**: Deep visual analysis of time spent, weak concepts, and retention performance.

---

## 🖼️ Assets

### Cover Page Banner
![Cover Page Banner](assets/cover_page_banner.png)

### Workflow Architecture Diagram
![Workflow Architecture Diagram](assets/architecture_diagram.png)

---

## 🎤 Demo Script
Refer to [DEMO_SCRIPT.txt](DEMO_SCRIPT.txt) for a complete spoken walkthrough of this application.
