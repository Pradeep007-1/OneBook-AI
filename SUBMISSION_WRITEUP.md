# 🏆 OneBook AI — Kaggle AI Agents Capstone Submission

## Executive Summary
**OneBook AI** is a state-of-the-art, gamified multi-agent learning platform designed using **Google Agent Development Kit (ADK) 2.0** and the **Gemini 2.5 Flash** model. It addresses the global crisis of student disengagement in online learning by orchestrating specialized AI agents to deliver hyper-personalized roadmaps, adaptive quizzes, real-time tutoring, and gamified progress tracking. 

---

## 1. Problem Statement
Many current online learning platforms suffer from low engagement because they lack personalization, adaptive learning, and continuous motivation. The key challenges in digital education include:
- **Lack of Personalization**: Standard static study courses ignore individual student backgrounds, goals, and interests.
- **Absence of Adaptive Tutoring**: Traditional platforms fail to dynamically diagnose specific student misunderstandings and adjust concept explanations accordingly.
- **Low Learner Drive**: Text-heavy curricula lack motivating mechanics, failing to keep self-learners consistently engaged over time.

OneBook AI solves these problems by modeling the learning lifecycle as a stateful, gamified journey, governed by a team of collaborative AI agents that adjust material to student levels and award XP, levels, and badges.

---

## 2. Solution Architecture
OneBook AI is structured as an event-driven workflow graph that manages security, orchestration, specialized worker agents, human intervention, and database persistence:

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

## 3. Why Multi-Agent Architecture?
Instead of relying on a single, monolithic LLM prompt to handle the entire platform logic, OneBook AI utilizes a multi-agent system coordinating five specialized worker agents. This approach provides significant benefits:

- **Modularity**: Each agent has a focused system prompt and dedicated Pydantic output schema, keeping functions clean and distinct.
- **Response Quality**: By narrowing each agent's scope (e.g. grading vs roadmap generation), we reduce prompt complexity and significantly improve output accuracy.
- **Scalability**: New specialized sub-agents (like code execution or language agents) can be introduced as tools to the Orchestrator without altering existing agents.
- **Maintainability**: Individual agents can be isolated, debugged, and updated independently, ensuring developer velocity.
- **Clear Tool Access**: Sub-agents only connect to the specific MCP server endpoints they need, enforcing the principle of least privilege.

---

## 4. Technical Implementation & Core Concepts

The codebase utilizes Google ADK 2.0 features to implement a production-ready agent topology:

1. **ADK 2.0 Workflow Graph**: The core structure is defined in [app/agent.py](app/agent.py#L355-L365). Nodes and edges manage state propagation, sequential steps, and conditional branching based on routes.
2. **LlmAgent**: Five specialized child agents are defined in [app/agent.py](app/agent.py#L48-L157):
   - `roadmap_agent`: Breaks down learning topics into structural modules.
   - `tutor_agent`: Responds to questions using analogies adapted to student experience.
   - `quiz_agent`: Creates challenging, adaptive multiple-choice questions.
   - `evaluation_agent`: Assesses quiz replies and calculates gamified rewards.
   - `recommendation_agent`: Analyzes learning histories to schedule new quests.
3. **AgentTool Delegation**: The central `orchestrator` agent in [app/agent.py](app/agent.py#L182-L188) uses `AgentTool` to dynamically delegate complex subtasks, acting as a router and preserving session context.
4. **Model Context Protocol (MCP) Server**: A custom stdio server is implemented in [app/mcp_server.py](app/mcp_server.py) using `FastMCP` to decouple user state management and library search from the primary LLM logic.
5. **Context & State Sharing**: The workflow stores intermediate outputs in the context state (`ctx.state`), letting subsequent nodes reuse roadmaps and quiz scores.

---

## 5. Security & Guardrails

To protect student data and uphold academic integrity, the platform implements a robust security layer directly at the entry node:

- **PII Scrubbing**: Regex patterns in `security_checkpoint` redact email addresses and telephone numbers from incoming queries to ensure personal data is never forwarded to external API endpoints.
- **Prompt Injection Detection**: Scans user input for malicious directives (e.g. *"ignore previous instructions"*) and blocks threats by routing to a `SECURITY_EVENT` handler.
- **Academic Integrity Guard**: Detects cheating-related keywords (e.g., *"cheat on exam"*, *"hack my test"*) and immediately refuses processing.
- **Audit Logging**: Emits structured JSON logs containing event types, severity levels (`INFO`, `WARNING`, `CRITICAL`), and outcomes to help administrators monitor usage.

---

## 6. MCP Server & Tool Design

Decoupling state management from the agent execution layer is handled by our FastMCP server. It exposes four key tools to the sub-agents:

- `get_student_profile(student_id)`: Fetches persistent student statistics (XP, Level, Streak, Badge array) from a local JSON database. Used by the `recommendation_agent`.
- `update_student_profile(student_id, xp_added, answers_correct, new_badge)`: Commits updated stats, streak metrics, and new badges to the database. Used by the `evaluation_agent`.
- `search_study_library(query)`: Performs keyword-based retrieval on our reference learning database. Used by the `tutor_agent`.
- `save_learning_roadmap(student_id, roadmap_json)`: Persists structured learning roadmaps. Used by the `roadmap_agent`.

---

## 7. Human-in-the-Loop (HITL) Gate

To ensure students are active participants and maintain control over their education, we designed a Human-in-the-loop gate:
- When the `roadmap_agent` drafts a personalized study plan, the workflow halts at `human_approval_node`.
- The node yields a `RequestInput` event, pausing the server and asking the user in the UI: *"Do you approve this roadmap? (yes/no)"*.
- The student's confirmation is required to write the roadmap to the MCP server and unlock daily quests, ensuring alignment with student expectations.

---

## 8. Key Challenges & Technical Workarounds

1. **Windows Hot-Reload Constraints**: On Windows, Uvicorn's hot-reload conflicts with the event loops required to manage local MCP subprocesses.
   - *Workaround*: Explicitly disabled uvicorn's reload flag on Windows and wrote clean powershell/bash cleanup scripts in our `Makefile` to stop and start fresh server processes on port 18081 and 8090.
2. **Pydantic Validation of Graph Edges**: In ADK 2.0, sequential tuples in the `edges` list cannot accommodate custom conditional routes as 3-tuples without failing Pydantic model validation.
   - *Workaround*: Restructured the edges using a `RoutingMap` dictionary, mapping routing signals to specific node targets.

---

## 9. Impact & Value Proposition

OneBook AI delivers significant, measurable educational benefits:
- **😊 Higher Learner Engagement**: Integrated gamification (XP, levels, and badges) builds intrinsic motivation, driving users to complete study targets.
- **🎯 Personalized Learning Experiences**: Students receive roadmaps and quests designed specifically around their topic of choice.
- **💡 Adaptive AI Tutoring**: Explanations dynamically adapt to beginner, intermediate, or advanced profiles, reducing student frustration.
- **🧠 Better Knowledge Retention**: Tailored MCQ testing and tutor-generated analogies reinforce core conceptual recall.
- **🧩 Reduced Cognitive Overload**: Curricula are broken down into bite-sized modules and sequential daily quests instead of massive textbooks.
- **🔌 Scalable Architecture**: Decoupling the data layer (MCP) and security layers from core logic ensures that features can easily be scaled or customized.
- **📈 Improved Learning Outcomes**: Weak-concept review recommendations focus user effort on revision tasks where they need it most.

---

## 10. Future Work
- **React-Based Dashboard**: Build a graphical dashboard to visualize streaks and xp.
- **Gemini Live Audio Integration**: Integrate real-time audio tutoring for interactive, spoken lessons.
- **Document Ingestion**: Support PDF and text file uploads to automatically adapt the MCP study library.

---

## 11. Conclusion
OneBook AI successfully demonstrates the practical implementation of **Google Agent Development Kit (ADK) 2.0** features including multi-agent architecture, secure input check guardrails, FastMCP server integration, and human-in-the-loop (HITL) execution controls. 

By structuring AI as a coordinated team of specialized agents, OneBook AI provides a blueprint for digital education that is engaging, adaptive, scalable, and effective, paving the way for the future of personalized learning.
