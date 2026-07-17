import logging
import os
 
from services.auth_service import AuthService
from services.database_service import DatabaseService
from services.activity_service import ActivityService
 
# Ensure the logs directory exists using os.path for platform independence
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")
LOG_FILE = os.path.join(LOG_DIR, "asri_sts.log")
os.makedirs(LOG_DIR, exist_ok=True)
 
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)
 
# SOAP debug logs
logging.getLogger("zeep").setLevel(logging.DEBUG)
 
logging.getLogger(
    "zeep.transports"
).setLevel(logging.DEBUG)
 
logger = logging.getLogger(__name__)
 
 
def main():
 
    logger.info("Starting ASRI Enterprise Automation")
 
    auth_service = AuthService()
 
    token, session = auth_service.get_valid_session()
 
    db_service = DatabaseService()
 
    orders = db_service.fetch_orders()
 
    if orders.empty:
        logger.warning("No records found")
        return
 
    activity_service = ActivityService(session, token)
 
    for _, row in orders.iterrows():
 
        try:
 
            logger.info(
                f"Processing PLAN_ID={row['PLAN_ID']} "
                f"ACTIVITYID={row['ACTIVITYID']}"
            )
 
            response = activity_service.process_activity(
                row["PLAN_ID"],
                row["ACTIVITYID"]
            )
 
            logger.info(f"SOAP response: {response}")
 
        except Exception as e:
            logger.exception(
                f"Failed processing activity "
                f"{row['ACTIVITYID']}: {e}"
            )
 
    logger.info("Processing completed")
 
 
if __name__ == "__main__":
    main()