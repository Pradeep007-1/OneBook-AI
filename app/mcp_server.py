import os
import json
from typing import Optional, List
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("OneBookAIDB")

DB_FILE = "student_db.json"

def load_db() -> dict:
    if not os.path.exists(DB_FILE):
        default_db = {
            "student_1": {
                "student_id": "student_1",
                "name": "Alex",
                "xp": 45,
                "level": 1,
                "streak": 2,
                "badges": ["Java Novice"],
                "completed_missions": [],
                "weak_topics": []
            }
        }
        with open(DB_FILE, "w") as f:
            json.dump(default_db, f, indent=2)
        return default_db
    try:
        with open(DB_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}

def save_db(db: dict):
    with open(DB_FILE, "w") as f:
        json.dump(db, f, indent=2)

@mcp.tool()
def get_student_profile(student_id: str) -> str:
    """Retrieve the student's profile including XP, Level, Streak, and Badges.

    Args:
        student_id: The unique identifier for the student.
    """
    db = load_db()
    profile = db.get(student_id)
    if not profile:
        profile = {
            "student_id": student_id,
            "name": "Guest Learner",
            "xp": 0,
            "level": 1,
            "streak": 0,
            "badges": [],
            "completed_missions": [],
            "weak_topics": []
        }
        db[student_id] = profile
        save_db(db)
    return json.dumps(profile, indent=2)

@mcp.tool()
def update_student_profile(
    student_id: str,
    xp_added: int,
    answers_correct: int,
    new_badge: Optional[str] = None
) -> str:
    """Update a student's profile with earned XP, quiz correctness, and optional badges.

    Args:
        student_id: The unique identifier for the student.
        xp_added: Amount of XP earned to add to the profile.
        answers_correct: Number of correct answers in the recent quiz.
        new_badge: Optional badge name to award the student.
    """
    db = load_db()
    profile = db.get(student_id)
    if not profile:
        profile = {
            "student_id": student_id,
            "name": "Guest Learner",
            "xp": 0,
            "level": 1,
            "streak": 0,
            "badges": [],
            "completed_missions": [],
            "weak_topics": []
        }
    
    # Update XP and check for Level Up
    profile["xp"] += xp_added
    old_level = profile["level"]
    new_level = (profile["xp"] // 100) + 1
    profile["level"] = new_level
    levelled_up = new_level > old_level
    
    # Update streak
    if answers_correct >= 2:
        profile["streak"] += 1
    else:
        profile["streak"] = 0  # reset streak
        
    # Award badges
    if new_badge and new_badge not in profile["badges"]:
        profile["badges"].append(new_badge)
        
    db[student_id] = profile
    save_db(db)
    
    result = {
        "student_id": student_id,
        "xp": profile["xp"],
        "level": profile["level"],
        "streak": profile["streak"],
        "badges": profile["badges"],
        "levelled_up": levelled_up
    }
    return json.dumps(result, indent=2)

@mcp.tool()
def search_study_library(query: str) -> str:
    """Search the OneBook study library for concept explanations and examples.

    Args:
        query: Search term (e.g. 'loops', 'arrays', 'data structures').
    """
    query = query.lower()
    library = {
        "loops": (
            "Loops (for, while) allow code execution repeatedly. "
            "Example in Python: `for i in range(5): print(i)` prints numbers 0 to 4. "
            "In Java: `for(int i=0; i<5; i++) { System.out.println(i); }`."
        ),
        "data structures": (
            "Data structures organize data for efficient access. "
            "Common ones include: Lists, Stacks, Queues, Trees, and Graphs. "
            "Stacks follow Last-In-First-Out (LIFO), whereas Queues follow First-In-First-Out (FIFO)."
        ),
        "java": (
            "Java is a strongly typed, object-oriented language. "
            "Key features: Platform independent (runs on JVM), Automatic garbage collection, and robust exception handling."
        ),
        "python": (
            "Python is an interpreted, high-level programming language. "
            "It emphasizes code readability and simple syntax. "
            "Dynamic typing and vast library support make it popular for AI, web dev, and scripting."
        )
    }
    
    matches = []
    for key, text in library.items():
        if key in query or query in key:
            matches.append(f"**{key.upper()}**: {text}")
            
    if not matches:
        return f"No direct library entries for '{query}'. Suggest searching for basic terms like 'loops', 'java', 'python', or 'data structures'."
    return "\n\n".join(matches)

@mcp.tool()
def save_learning_roadmap(student_id: str, roadmap_json: str) -> str:
    """Save a generated learning roadmap for a student.

    Args:
        student_id: The unique identifier for the student.
        roadmap_json: JSON string containing the topic, modules, and quests of the roadmap.
    """
    db = load_db()
    profile = db.get(student_id)
    if not profile:
        return "Student not found."
    try:
        roadmap_data = json.loads(roadmap_json)
        profile["active_roadmap"] = roadmap_data
        db[student_id] = profile
        save_db(db)
        return "Roadmap saved successfully."
    except Exception as e:
        return f"Failed to save roadmap: {str(e)}"

if __name__ == "__main__":
    mcp.run()
