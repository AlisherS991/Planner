from database import engine, Base, ProjectTable, TaskTable
from sqlalchemy import text

def fix_database():
    print("Dropping all tables...")
    with engine.connect() as connection:
        # We need to drop in order of dependencies or use CASCADE
        connection.execute(text("DROP TABLE IF EXISTS tasks CASCADE"))
        connection.execute(text("DROP TABLE IF EXISTS projects CASCADE"))
        connection.execute(text("DROP TABLE IF EXISTS users CASCADE"))
        connection.execute(text("DROP TABLE IF EXISTS roles CASCADE"))
        connection.commit()
    
    print("Recreating all tables...")
    Base.metadata.create_all(bind=engine)
    print("Database schema successfully synced with models!")

if __name__ == "__main__":
    fix_database()
