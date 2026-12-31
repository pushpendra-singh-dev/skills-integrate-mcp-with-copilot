"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
import copy
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import RLock

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

# Seed data used when persistent data is not available yet.
INITIAL_ACTIVITIES = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    }
}

ACTIVITIES_FILE = Path(__file__).parent / "data" / "activities.json"
activities_lock = RLock()


def save_activities() -> None:
    """Persist the activity data atomically."""
    ACTIVITIES_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None

    try:
        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=ACTIVITIES_FILE.parent,
            prefix=f".{ACTIVITIES_FILE.name}.",
            delete=False,
        ) as temporary_file:
            json.dump(activities, temporary_file, ensure_ascii=False, indent=2)
            temporary_file.write("\n")
            temporary_path = Path(temporary_file.name)

        os.replace(temporary_path, ACTIVITIES_FILE)
    except (OSError, TypeError, ValueError) as exc:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise RuntimeError(f"Unable to persist activity data: {exc}") from exc


def load_activities() -> dict:
    """Load persisted activities, or initialize them from the seed data."""
    if not ACTIVITIES_FILE.exists():
        seed = copy.deepcopy(INITIAL_ACTIVITIES)
        ACTIVITIES_FILE.parent.mkdir(parents=True, exist_ok=True)
        try:
            with ACTIVITIES_FILE.open("w", encoding="utf-8") as activity_file:
                json.dump(seed, activity_file, ensure_ascii=False, indent=2)
                activity_file.write("\n")
        except OSError as exc:
            raise RuntimeError(
                f"Unable to initialize activity data: {exc}"
            ) from exc
        return seed

    try:
        with ACTIVITIES_FILE.open("r", encoding="utf-8") as activity_file:
            loaded = json.load(activity_file)
    except (json.JSONDecodeError, OSError) as exc:
        raise RuntimeError(
            f"Unable to load activity data from {ACTIVITIES_FILE}: {exc}"
        ) from exc

    if not isinstance(loaded, dict):
        raise RuntimeError("Activity data must contain a JSON object")
    return loaded


activities = load_activities()


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    with activities_lock:
        return copy.deepcopy(activities)


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(activity_name: str, email: str):
    """Sign up a student for an activity."""
    with activities_lock:
        if activity_name not in activities:
            raise HTTPException(status_code=404, detail="Activity not found")

        activity = activities[activity_name]

        if email in activity["participants"]:
            raise HTTPException(
                status_code=400,
                detail="Student is already signed up"
            )

        activity["participants"].append(email)
        try:
            save_activities()
        except RuntimeError as exc:
            activity["participants"].remove(email)
            raise HTTPException(status_code=500, detail=str(exc)) from exc

        return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(activity_name: str, email: str):
    """Unregister a student from an activity."""
    with activities_lock:
        if activity_name not in activities:
            raise HTTPException(status_code=404, detail="Activity not found")

        activity = activities[activity_name]

        if email not in activity["participants"]:
            raise HTTPException(
                status_code=400,
                detail="Student is not signed up for this activity"
            )

        activity["participants"].remove(email)
        try:
            save_activities()
        except RuntimeError as exc:
            activity["participants"].append(email)
            raise HTTPException(status_code=500, detail=str(exc)) from exc

        return {"message": f"Unregistered {email} from {activity_name}"}
