import logging

import cx_Oracle
import pandas as pd

from config import config

logger = logging.getLogger(__name__)

QUERY = '''
Select oss.PLAN_ID,
       oss.ID activityID,
       stg.value order_number,
       poi.name
from OSS_ACTIVITY_INSTANCE oss
join SC_PROJECT_ORDER_INSTANCE poi
    ON oss.PLAN_ID=poi.PLAN_ID
    and OSS.IS_LATEST_VERSION = 1
join oss_attribute_store o1
    on poi.objid = o1.parent_id
join ASRI_SAO_SYNC_BI_STG STG
    on stg.origpiid=o1.value
    and o1.code = 'OrigPIID'
WHERE poi.name like '%Service Order%'
and oss.STATE in ('In Progress','Rework In Progress')
and poi.is_latest_version = 1
'''


class DatabaseService:

    def __init__(self):

        self.username = config["DATABASE"]["USERNAME"]
        self.password = config["DATABASE"]["PASSWORD"]
        self.hostname = config["DATABASE"]["HOSTNAME"]
        self.port = config["DATABASE"]["PORT"]
        self.service_name = config["DATABASE"]["SERVICE_NAME"]

    def get_connection(self):

        dsn = cx_Oracle.makedsn(
            self.hostname,
            self.port,
            service_name=self.service_name
        )

        return cx_Oracle.connect(
            user=self.username,
            password=self.password,
            dsn=dsn
        )

    def fetch_orders(self):

        connection = self.get_connection()

        try:

            df = pd.read_sql(QUERY, connection)

            logger.info(f"Fetched {len(df)} orders")

            return df

        finally:
            connection.close()