from fastapi import FastAPI, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from database import SessionLocal, UserTable, ProjectTable, TaskTable, init_db
from pydantic import BaseModel
from typing import List, Optional
from fastapi.middleware.cors import CORSMiddleware
from datetime import date
import auth
from scheduler import start_scheduler
from spatial_utils import get_h3_index, get_nearby_indices

# Initialize the DB (Run this once)
init_db()

# Start the background scheduler for deadlines
scheduler = start_scheduler()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Adjust as needed
    allow_methods=["*"],
    allow_headers=["*"],
)


# Dependency to get the database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class Profile(BaseModel):
    name: str
    surname: str
    role_name: str

    class Config:
        from_attributes = True


# Pydantic Models for Project
class ProjectBase(BaseModel):
    title: str
    description: Optional[str] = None
    performer: Optional[str] = None
    resources: Optional[str] = None
    deadline: Optional[date] = None # Changed to date
    budget: Optional[str] = None
    priority: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = "Active"
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class ProjectCreate(ProjectBase):
    pass


class Project(ProjectBase):
    id: int
    h3_index: Optional[str] = None

    class Config:
        from_attributes = True


# Pydantic Models for Task
class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    status: Optional[str] = "Pending"
    project_id: int
    assigned_to: Optional[int] = None
    is_visible: Optional[bool] = True


class TaskCreate(TaskBase):
    pass


class Task(TaskBase):
    id: int

    class Config:
        from_attributes = True


# --- Auth Endpoints ---

@app.post("/login")
def login(login_data: dict, db: Session = Depends(get_db)):
    username = login_data.get("username") # Assuming name for now
    password = login_data.get("password")
    
    user = db.query(UserTable).filter(UserTable.name == username).first()
    if not user or not auth.verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = auth.create_session(user.id)
    return {"access_token": token, "token_type": "bearer", "role": user.role_name}


@app.get("/user-profile", response_model=Profile)
def get_user(current_user: UserTable = Depends(auth.get_current_user)):
    return current_user


@app.get("/")
def read_root():
    return {"status": "Database connected and API is running"}


# --- Project Endpoints ---

@app.post("/projects/", response_model=Project)
def create_project(
    project: ProjectCreate, 
    db: Session = Depends(get_db),
    current_user: UserTable = Depends(auth.require_admin_or_planner)
):
    project_data = project.dict()
    # Automatically generate H3 index if coordinates are provided
    if project_data.get("latitude") is not None and project_data.get("longitude") is not None:
        project_data["h3_index"] = get_h3_index(project_data["latitude"], project_data["longitude"])
        
    db_project = ProjectTable(**project_data, created_by=current_user.id)
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    return db_project


@app.get("/projects/nearby", response_model=List[Project])
def read_nearby_projects(
    lat: float,
    lng: float,
    radius_cells: int = Query(1, ge=0, le=5),
    db: Session = Depends(get_db)
):
    """
    Search for projects near a given location using H3 indices.
    radius_cells: Search radius in terms of H3 cells (approx 0.17km per cell at res 9).
    """
    center_h3 = get_h3_index(lat, lng)
    if not center_h3:
        raise HTTPException(status_code=400, detail="Invalid coordinates")
        
    nearby_h3_indices = get_nearby_indices(center_h3, radius_cells)
    
    projects = db.query(ProjectTable).filter(ProjectTable.h3_index.in_(nearby_h3_indices)).all()
    return projects


@app.get("/projects/", response_model=List[Project])
def read_projects(
    skip: int = 0, 
    limit: int = 100, 
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(ProjectTable)
    if search:
        query = query.filter(
            (ProjectTable.title.ilike(f"%{search}%")) |
            (ProjectTable.description.ilike(f"%{search}%")) |
            (ProjectTable.performer.ilike(f"%{search}%"))
        )
    projects = query.offset(skip).limit(limit).all()
    return projects


@app.get("/projects/{project_id}", response_model=Project)
def read_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(ProjectTable).filter(ProjectTable.id == project_id).first()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@app.delete("/projects/{project_id}")
def delete_project(
    project_id: int, 
    db: Session = Depends(get_db),
    current_user: UserTable = Depends(auth.require_main_performer_or_admin)
):
    project = db.query(ProjectTable).filter(ProjectTable.id == project_id).first()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    db.delete(project)
    db.commit()
    return {"message": "Project deleted successfully"}


@app.patch("/projects/{project_id}/status", response_model=Project)
def update_project_status(
    project_id: int, 
    status_data: dict, 
    db: Session = Depends(get_db),
    current_user: UserTable = Depends(auth.require_main_performer_or_admin)
):
    project = db.query(ProjectTable).filter(ProjectTable.id == project_id).first()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    
    new_status = status_data.get('status')
    if new_status:
        project.status = new_status
        db.commit()
        db.refresh(project)
    
    return project


# --- Task Transportation ---

@app.patch("/projects/{project_id}/transport")
def transport_tasks(
    project_id: int, 
    transport_data: dict, 
    db: Session = Depends(get_db),
    current_user: UserTable = Depends(auth.require_main_performer_or_admin)
):
    project = db.query(ProjectTable).filter(ProjectTable.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    target_status = transport_data.get("status") # e.g., "Plan" or "Actual"
    if not target_status:
        raise HTTPException(status_code=400, detail="Missing target status")
    
    project.status = target_status
    
    # Hide microtasks if transported back to Plan
    is_visible = target_status != "Plan"
    
    db.query(TaskTable).filter(TaskTable.project_id == project_id).update(
        {"is_visible": is_visible}
    )
    
    db.commit()
    return {"message": f"Project transported to {target_status}. Tasks visibility: {is_visible}"}


# --- Task Endpoints ---

@app.post("/tasks/", response_model=Task)
def create_task(
    task: TaskCreate, 
    db: Session = Depends(get_db),
    current_user: UserTable = Depends(auth.get_current_user) # Any auth user can create mini-tasks?
):
    # Check if project exists
    project = db.query(ProjectTable).filter(ProjectTable.id == task.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    db_task = TaskTable(**task.dict())
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


@app.get("/tasks/", response_model=List[Task])
def read_tasks(
    skip: int = 0, 
    limit: int = 100, 
    project_id: Optional[int] = None, 
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: UserTable = Depends(auth.get_current_user)
):
    query = db.query(TaskTable)
    if project_id:
        query = query.filter(TaskTable.project_id == project_id)
    
    if search:
        query = query.filter(
            (TaskTable.title.ilike(f"%{search}%")) |
            (TaskTable.description.ilike(f"%{search}%"))
        )
    
    # Simple performers can only see visible tasks
    if current_user.role_name == "Исполнитель":
        query = query.filter(TaskTable.is_visible == True)
        
    tasks = query.offset(skip).limit(limit).all()
    return tasks


@app.patch("/tasks/{task_id}", response_model=Task)
def update_task(
    task_id: int, 
    task_data: dict, 
    db: Session = Depends(get_db),
    current_user: UserTable = Depends(auth.require_main_performer_or_admin)
):
    task = db.query(TaskTable).filter(TaskTable.id == task_id).first()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Update task fields
    if 'status' in task_data:
        task.status = task_data['status']
    if 'title' in task_data:
        task.title = task_data['title']
    if 'description' in task_data:
        task.description = task_data['description']
    
    db.commit()
    db.refresh(task)
    return task


@app.delete("/tasks/{task_id}")
def delete_task(
    task_id: int, 
    db: Session = Depends(get_db),
    current_user: UserTable = Depends(auth.require_main_performer_or_admin)
):
    task = db.query(TaskTable).filter(TaskTable.id == task_id).first()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    db.delete(task)
    db.commit()
    return {"message": "Task deleted successfully"}