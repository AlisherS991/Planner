from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Date, Boolean, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

# Replace 'postgres', 'password', and 'db_name' with your real credentials
DATABASE_URL = "postgresql://roker:0080@localhost:5432/planner"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# This creates the table structure in PostgreSQL
class RoleTable(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True, index=True)
    role_name = Column(String, unique=True)


class UserTable(Base):
    __tablename__ = "users"  # Matching your Postgres "Users" (watch case sensitivity)
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    surname = Column(String)
    role_id = Column(Integer, ForeignKey("roles.id"))
    password_hash = Column(String)  # For authentication

    # This allows us to access user.role.role_name easily
    role = relationship("RoleTable")

    @property
    def role_name(self):
        return self.role.role_name if self.role else "no_role"

class ProjectTable(Base):
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True) # Renamed from name
    description = Column(String)
    performer = Column(String) # New field
    resources = Column(String) # New field
    deadline = Column(Date) # Changed to Date type for proper date handling
    budget = Column(String) # New field
    priority = Column(String) # New field
    notes = Column(String) # New field
    status = Column(String, default="Active")
    created_by = Column(Integer, ForeignKey("users.id"))  # Track who created the project
    
    # H3 Spatial Indexing
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    h3_index = Column(String, index=True, nullable=True)

    tasks = relationship("TaskTable", back_populates="project")
    creator = relationship("UserTable", foreign_keys=[created_by])


class TaskTable(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    description = Column(String)
    status = Column(String, default="Pending")
    project_id = Column(Integer, ForeignKey("projects.id"))
    assigned_to = Column(Integer, ForeignKey("users.id")) # link to UserTable
    is_visible = Column(Boolean, default=True)  # For microtask visibility management

    project = relationship("ProjectTable", back_populates="tasks")
    assignee = relationship("UserTable", foreign_keys=[assigned_to])


# Create the tables in the database
def init_db():
    Base.metadata.create_all(bind=engine)