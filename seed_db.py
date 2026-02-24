import sys
import os

# Add the project directory to sys.path so we can import from database.py
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal, engine, RoleTable, UserTable, init_db

def seed_data():
    init_db()
    db = SessionLocal()

    # 1. Create Roles
    roles = ["Админ", "Планировщик", "Исполнитель", "Главный исполнитель"]
    role_objs = {}
    
    for role_name in roles:
        role = db.query(RoleTable).filter(RoleTable.role_name == role_name).first()
        if not role:
            new_role = RoleTable(role_name=role_name)
            db.add(new_role)
            db.commit()
            db.refresh(new_role)
            role = new_role
            print(f"Created role: {role_name}")
        role_objs[role_name] = role

    # 2. Create Users (One for each role for testing)
    from auth import hash_password
    
    users_data = [
        {"name": "Алишер", "surname": "Сериков", "role": "Админ", "password": "admin_password"},
        {"name": "Улан", "surname": "Джакишев", "role": "Планировщик", "password": "planner_password"},
        {"name": "Жасмин", "surname": "Курманова", "role": "Исполнитель", "password": "performer_password"},
        {"name": "Алина", "surname": "Миратовна", "role": "Главный исполнитель", "password": "main_password"},
    ]

    admin_user = None

    for u_data in users_data:
        user = db.query(UserTable).filter(UserTable.name == u_data["name"]).first()
        if not user:
            role = role_objs.get(u_data["role"])
            if role:
                user = UserTable(
                    name=u_data["name"], 
                    surname=u_data["surname"], 
                    role_id=role.id,
                    password_hash=hash_password(u_data["password"])
                )
                db.add(user)
                db.commit()
                db.refresh(user)
                print(f"Created user: {u_data['name']} with role {u_data['role']}")
            else:
                 print(f"Role not found: {u_data['role']}")
        
        if u_data["role"] == "Админ":
            admin_user = user
    
    # 3. Create sample projects if needed
    from database import ProjectTable
    from datetime import date, timedelta
    
    if admin_user:
        from spatial_utils import get_h3_index
        sample_projects = [
            {
                "title": "Build UI Components",
                "description": "Create reusable React components",
                "deadline": date.today() + timedelta(days=5),
                "status": "Active",
                "latitude": 43.2389,
                "longitude": 76.8897, # Almaty
            },
            {
                "title": "Database Optimization",
                "description": "Fix slow queries",
                "deadline": date.today() - timedelta(days=1), # Overdue!
                "status": "Active",
                "latitude": 51.1694,
                "longitude": 71.4491, # Astana
            }
        ]
        
        for p_data in sample_projects:
            project = db.query(ProjectTable).filter(ProjectTable.title == p_data["title"]).first()
            if not project:
                if p_data.get("latitude") and p_data.get("longitude"):
                    p_data["h3_index"] = get_h3_index(p_data["latitude"], p_data["longitude"])
                new_project = ProjectTable(
                    **p_data,
                    created_by=admin_user.id
                )
                db.add(new_project)
                print(f"Created sample project: {p_data['title']}")
        
        db.commit()
    
    db.close()

if __name__ == "__main__":
    seed_data()
