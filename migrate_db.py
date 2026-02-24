from database import engine
from sqlalchemy import text
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def migrate_db():
    queries = [
        # Add password_hash to users
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash VARCHAR;",
        
        # Update projects table
        "UPDATE projects SET deadline = NULL WHERE deadline = '';",
        "ALTER TABLE projects ADD COLUMN IF NOT EXISTS created_by INTEGER REFERENCES users(id);",
        "ALTER TABLE projects ALTER COLUMN deadline TYPE DATE USING deadline::DATE;",
        
        # Add is_visible to tasks
        "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS is_visible BOOLEAN DEFAULT TRUE;",
    ]
    
    with engine.connect() as conn:
        for query in queries:
            try:
                logger.info(f"Executing: {query}")
                conn.execute(text(query))
                conn.commit()
                logger.info("Success!")
            except Exception as e:
                logger.error(f"Failed to execute '{query}': {e}")
                conn.rollback()

if __name__ == "__main__":
    migrate_db()
    print("\nMigration check complete. Now run seed_db.py to populate passwords and test data.")
