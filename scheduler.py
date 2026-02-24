from apscheduler.schedulers.background import BackgroundScheduler
from database import SessionLocal, ProjectTable
from datetime import date
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def check_and_update_deadlines():
    """Check all projects and update status to 'Problematic' if deadline has passed"""
    db = SessionLocal()
    try:
        today = date.today()
        
        # Find all projects that are not already problematic and have passed deadlines
        overdue_projects = db.query(ProjectTable).filter(
            ProjectTable.status != "Problematic",
            ProjectTable.deadline < today
        ).all()
        
        count = 0
        for project in overdue_projects:
            project.status = "Problematic"
            count += 1
            logger.info(f"Project '{project.title}' (ID: {project.id}) marked as Problematic. Deadline was {project.deadline}")
        
        if count > 0:
            db.commit()
            logger.info(f"Updated {count} overdue project(s) to Problematic status")
        else:
            logger.info("No overdue projects found")
            
    except Exception as e:
        logger.error(f"Error checking deadlines: {e}")
        db.rollback()
    finally:
        db.close()


def start_scheduler():
    """Start the background scheduler for deadline checks"""
    scheduler = BackgroundScheduler()
    
    # Run deadline check every hour
    scheduler.add_job(
        check_and_update_deadlines,
        'interval',
        hours=1,
        id='deadline_checker',
        name='Check project deadlines and update status'
    )
    
    # Also run immediately on startup
    check_and_update_deadlines()
    
    scheduler.start()
    logger.info("Deadline checker scheduler started (running every hour)")
    
    return scheduler
