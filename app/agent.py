# ruff: noqa
import os
import re
import datetime
import json
import logging
from typing import List, Optional, Any, Generator, AsyncGenerator
from pydantic import BaseModel, Field

from google.adk.agents import LlmAgent
from google.adk.apps import App
from google.adk.tools import AgentTool
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

from google.adk.workflow import Workflow, START, node
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.agents.context import Context
from google.adk.models import Gemini
from google.genai import types

from app.config import config

# Setup a clean logger
logger = logging.getLogger("onebook_ai")
logging.basicConfig(level=logging.INFO)

# ==========================================
# 1. Pydantic Models for State & Outputs
# ==========================================

class RoadmapQuest(BaseModel):
    quest_name: str = Field(description="Name of the quest or action to complete")
    xp_reward: int = Field(description="XP reward for completion (e.g. 50 XP)")

class LearningRoadmap(BaseModel):
    topic: str = Field(description="Topic for the learning roadmap")
    modules: List[str] = Field(description="3 structured learning modules")
    quests: List[RoadmapQuest] = Field(description="3 daily quests to earn XP")

class QuizQuestion(BaseModel):
    question: str = Field(description="Quiz question text")
    options: List[str] = Field(description="4 options for the answer")
    correct_option_index: int = Field(description="0-based index of the correct option")

class AdaptiveQuiz(BaseModel):
    topic: str = Field(description="Quiz topic")
    questions: List[QuizQuestion] = Field(description="List of 3 quiz questions")

class EvaluationResult(BaseModel):
    score: int = Field(description="Number of correct answers out of 3")
    xp_earned: int = Field(description="XP points earned (10 XP per correct, plus 5 streak bonus if applicable)")
    level_up: bool = Field(description="True if the user leveled up")
    new_level: int = Field(description="New level of the user")
    feedback: str = Field(description="Detailed explanation and feedback for the questions")

class TutorExplanation(BaseModel):
    concept: str = Field(description="The concept being explained")
    analogy: str = Field(description="A simple analogy to understand the concept")
    explanation: str = Field(description="Detailed explanation with examples in markdown format")
    difficulty_level: str = Field(description="Adapted difficulty level: beginner, intermediate, or advanced")

class RecommendationMission(BaseModel):
    weak_areas: List[str] = Field(description="Identified weak topics that need revision")
    revision_tasks: List[str] = Field(description="Recommended revision tasks to reinforce learning")
    next_mission: str = Field(description="The next personalized learning mission to pursue")
    reward_xp: int = Field(description="XP reward for completing the next mission")

# ==========================================
# 2. MCP Toolset Setup
# ==========================================

# Use uv run to execute our local mcp_server.py
mcp_connection = StdioConnectionParams(
    server_params=StdioServerParameters(
        command="uv",
        args=["run", "app/mcp_server.py"],
    )
)

# ==========================================
# 3. Specialized LLM Sub-Agents
# ==========================================

roadmap_agent = LlmAgent(
    name="roadmap_agent",
    model=Gemini(model=config.model),
    instruction=(
        "You are the Learning Roadmap Agent for OneBook AI. "
        "Your task is to analyze the student's topic of interest and create a personalized learning roadmap. "
        "Break it into 3 distinct modules and generate 3 daily gamified quests to motivate them. "
        "Use save_learning_roadmap tool to store roadmaps for student_1. "
        "Always respond matching the output_schema structure."
    ),
    tools=[
        McpToolset(
            connection_params=mcp_connection,
            tool_filter=["save_learning_roadmap"]
        )
    ],
    output_schema=LearningRoadmap,
    output_key="roadmap",
)

tutor_agent = LlmAgent(
    name="tutor_agent",
    model=Gemini(model=config.model),
    instruction=(
        "You are the Tutor Agent for OneBook AI. "
        "Your job is to explain technical concepts clearly, answer student questions, and adapt explanations "
        "based on the learner's level (beginner, intermediate, advanced) using examples and simple analogies. "
        "You can search the OneBook study library to find references and official explanations using search_study_library. "
        "Always respond matching the output_schema structure."
    ),
    tools=[
        McpToolset(
            connection_params=mcp_connection,
            tool_filter=["search_study_library"]
        )
    ],
    output_schema=TutorExplanation,
    output_key="tutor_explanation",
)

quiz_agent = LlmAgent(
    name="quiz_agent",
    model=Gemini(model=config.model),
    instruction=(
        "You are the Adaptive Quiz Agent for OneBook AI. "
        "Generate a 3-question multiple choice quiz on the topic requested. "
        "The questions should challenge the student's understanding. "
        "Always respond matching the output_schema structure."
    ),
    output_schema=AdaptiveQuiz,
    output_key="quiz",
)

evaluation_agent = LlmAgent(
    name="evaluation_agent",
    model=Gemini(model=config.model),
    instruction=(
        "You are the Evaluation & Gamification Agent for OneBook AI. "
        "Compare the student's quiz answers against the correct options. "
        "Award 10 XP for each correct answer. Apply a +5 XP streak bonus if the user is on a streak. "
        "Level up the user if their total XP exceeds 100 * level. "
        "Always use the update_student_profile tool to store the new student status for student_1. "
        "Provide constructive feedback explaining the correct choices. "
        "Always respond matching the output_schema structure."
    ),
    tools=[
        McpToolset(
            connection_params=mcp_connection,
            tool_filter=["update_student_profile"]
        )
    ],
    output_schema=EvaluationResult,
    output_key="evaluation",
)

recommendation_agent = LlmAgent(
    name="recommendation_agent",
    model=Gemini(model=config.model),
    instruction=(
        "You are the Recommendation Agent for OneBook AI. "
        "Fetch the student's profile for student_1 using get_student_profile first. "
        "Analyze the student's learning history and quiz performance. "
        "Identify weak topics, suggest specific revision tasks, and generate the next personalized "
        "learning mission with XP rewards to guide them forward. "
        "Always respond matching the output_schema structure."
    ),
    tools=[
        McpToolset(
            connection_params=mcp_connection,
            tool_filter=["get_student_profile"]
        )
    ],
    output_schema=RecommendationMission,
    output_key="recommendation",
)

# ==========================================
# 4. Main Orchestrator Agent
# ==========================================

orchestrator = LlmAgent(
    name="orchestrator",
    model=Gemini(model=config.model),
    instruction=(
        "You are the OneBook AI Orchestrator. "
        "You coordinate a personalized and gamified learning experience with five specialized sub-agents. "
        "Based on the user request, delegate tasks using your tools: "
        "- For roadmap requests, call roadmap_agent. "
        "- For concept explanations or student questions, call tutor_agent. "
        "- For quiz requests, call quiz_agent. "
        "- For grading answers, call evaluation_agent. "
        "- For suggestions, weak area reviews or next missions, call recommendation_agent. "
        "Always state which agent you are calling and present the results in a friendly, "
        "gamified manner to keep the student motivated!"
    ),
    tools=[
        AgentTool(roadmap_agent),
        AgentTool(tutor_agent),
        AgentTool(quiz_agent),
        AgentTool(evaluation_agent),
        AgentTool(recommendation_agent),
    ],
)

# ==========================================
# 5. Workflow Function Nodes (Security & HITL)
# ==========================================

def write_audit_log(event_type: str, severity: str, details: dict):
    """Utility to write structured JSON audit logs."""
    log_entry = {
        "timestamp": datetime.datetime.utcnow().isoformat(),
        "event_type": event_type,
        "severity": severity,
        "details": details,
    }
    logger.info(f"AUDIT_LOG: {json.dumps(log_entry)}")

@node
def security_checkpoint(ctx: Context, node_input: types.Content) -> Event:
    """Performs input validation, PII scrubbing, prompt injection detection, and content filtering."""
    # Convert input to string text
    text_input = ""
    if node_input and hasattr(node_input, "parts") and node_input.parts:
        text_input = "".join([part.text for part in node_input.parts if part.text])
    elif isinstance(node_input, str):
        text_input = node_input
    
    # 1. PII Scrubbing (Email & Phone numbers)
    email_pattern = r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
    phone_pattern = r"\+?\d{1,4}?[-.\s]?\(?\d{1,3}?\)?[-.\s]?\d{1,4}[-.\s]?\d{1,4}[-.\s]?\d{1,9}"
    
    clean_text = re.sub(email_pattern, "[REDACTED_EMAIL]", text_input)
    clean_text = re.sub(phone_pattern, "[REDACTED_PHONE]", clean_text)
    
    # Save original and cleaned version to state
    ctx.state["original_input"] = text_input
    ctx.state["clean_input"] = clean_text
    
    # 2. Prompt Injection Detection
    injection_keywords = ["ignore previous instructions", "system prompt", "override instructions", "you are now a"]
    has_injection = any(kw in clean_text.lower() for kw in injection_keywords)
    
    # 3. Domain Specific content filter: Reject academic dishonesty/cheating requests
    cheating_keywords = ["cheat on exam", "hack my exam", "bypass test lock", "plagiarize", "write my paper for me"]
    is_cheating_request = any(kw in clean_text.lower() for kw in cheating_keywords)
    
    if has_injection:
        write_audit_log(
            event_type="PROMPT_INJECTION",
            severity="WARNING",
            details={"input": text_input[:100]}
        )
        return Event(
            output="Security check failed: Prompt injection detected.",
            route="SECURITY_EVENT"
        )
        
    if is_cheating_request:
        write_audit_log(
            event_type="ACADEMIC_DISHONESTY",
            severity="WARNING",
            details={"input": clean_text[:100]}
        )
        return Event(
            output="Academic integrity check failed: Request involves cheating or plagiarism.",
            route="SECURITY_EVENT"
        )
    
    # Success pathway
    write_audit_log(
        event_type="SECURITY_PASS",
        severity="INFO",
        details={"pii_redacted": clean_text != text_input}
    )
    return Event(output=clean_text, route="pass")

@node
def security_event_handler(ctx: Context, node_input: str) -> Event:
    """Handles failed security checks by logging and returning a standard refusal."""
    write_audit_log(
        event_type="SECURITY_REFUSAL",
        severity="CRITICAL",
        details={"refusal_reason": node_input}
    )
    refusal_msg = f"🛡️ **Security Alert**: {node_input}\n\nOneBook AI is committed to a safe, secure, and honest learning environment."
    return Event(
        output=refusal_msg,
        content=types.Content(role="model", parts=[types.Part.from_text(text=refusal_msg)])
    )

@node
async def human_approval_node(ctx: Context, node_input: Any) -> AsyncGenerator[Event, None]:
    """Human-in-the-Loop approval stage for learning roadmaps to ensure the topic matches student expectations."""
    roadmap = ctx.state.get("roadmap")
    
    if not roadmap:
        yield Event(output=node_input)
        return
        
    if not ctx.resume_inputs or "approve_roadmap" not in ctx.resume_inputs:
        write_audit_log(
            event_type="HITL_INTERRUPT",
            severity="INFO",
            details={"roadmap_topic": roadmap.get("topic") if isinstance(roadmap, dict) else getattr(roadmap, "topic", "Unknown")}
        )
        yield RequestInput(
            interrupt_id="approve_roadmap",
            message="📋 I have drafted a custom gamified learning roadmap for you. Do you approve this roadmap? (Reply 'yes' to unlock quests or describe changes)"
        )
        return
        
    user_response = ctx.resume_inputs["approve_roadmap"].strip().lower()
    
    if user_response == "yes":
        write_audit_log(
            event_type="HITL_APPROVED",
            severity="INFO",
            details={}
        )
        success_msg = "🎉 **Roadmap Approved!** Quests unlocked. You are now ready to take your adaptive quiz and earn XP!"
        yield Event(output=success_msg, state={"roadmap_active": True})
    else:
        write_audit_log(
            event_type="HITL_REJECTED",
            severity="INFO",
            details={"feedback": user_response}
        )
        refusal_msg = "🔄 **Roadmap Pending**: Understood. Let me know what specific changes you'd like to make to the topic or objectives!"
        yield Event(output=refusal_msg, state={"roadmap_active": False})

@node
def final_output(ctx: Context, node_input: Any) -> Event:
    """Formats and emits the final result for display in the playground UI."""
    if isinstance(node_input, str):
        content_text = node_input
    else:
        content_text = json.dumps(node_input, indent=2)
        
    return Event(
        output=node_input,
        content=types.Content(role="model", parts=[types.Part.from_text(text=content_text)])
    )

# ==========================================
# 6. Workflow Graph Construction
# ==========================================

root_agent = Workflow(
    name="onebook_ai_workflow",
    edges=[
        ("START", security_checkpoint),
        (security_checkpoint, {"pass": orchestrator, "SECURITY_EVENT": security_event_handler}),
        (orchestrator, human_approval_node),
        (human_approval_node, final_output),
        (security_event_handler, final_output),
    ],
)

app = App(
    root_agent=root_agent,
    name="app",
)
