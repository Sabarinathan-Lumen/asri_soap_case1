import logging
import time
 
import zeep
 
from lxml import etree
from zeep import Client
from zeep.transports import Transport
 
from config import config
 
logger = logging.getLogger(__name__)
 
 
class ActivityService:
 
    def __init__(self, session, token):
 
        self.session = session
 
        self.token = token
 
        self.update_wsdl = config["SOAP"]["UPDATE_WSDL"]
 
        self.wsse_user = config["SOAP"]["WSSE_USER"]
 
    def retry_soap_call(
        self,
        soap_function,
        *args,
        retries=3,
        delay=5,
        **kwargs
    ):
 
        last_exception = None
 
        for attempt in range(1, retries + 1):
 
            try:
 
                logger.info(
                    f"SOAP attempt {attempt}/{retries}"
                )
 
                return soap_function(*args, **kwargs)
 
            except Exception as e:
 
                last_exception = e
 
                error_message = str(e)
 
                # Detect token/session expiry safely
                if (
                    "Unauthorized" in error_message
                    or "Security token" in error_message
                    or "authentication" in error_message.lower()
                    or "token expired" in error_message.lower()
                ):
 
                    logger.warning(
                        "SOAP token/session may have expired"
                    )
 
                logger.warning(
                    f"SOAP call failed on attempt "
                    f"{attempt}: {e}"
                )
 
                if attempt < retries:
 
                    logger.info(
                        f"Retrying in {delay} seconds..."
                    )
 
                    time.sleep(delay)
 
        logger.error(
            f"SOAP call failed after {retries} attempts"
        )
 
        raise last_exception
 
    def create_wsse_header(self):
 
        header_element = etree.Element(
            "{http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd}Security",
            attrib={
                "{http://schemas.xmlsoap.org/soap/envelope/}mustUnderstand": "1"
            }
        )
 
        user_token = etree.SubElement(
            header_element,
            "{http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd}UsernameToken"
        )
 
        user_token.set(
            "{http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-1.0.xsd}Id",
            "UsernameToken-Python-Request"
        )
 
        user_node = etree.SubElement(
            user_token,
            "{http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd}Username"
        )
 
        user_node.text = self.wsse_user
 
        pass_node = etree.SubElement(
            user_token,
            "{http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd}Password"
        )
 
        pass_node.set(
            "Type",
            "http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-username-token-profile-1.0#PasswordText"
        )
 
        pass_node.text = self.token
 
        return header_element
 
    def process_activity(self, plan_id, activity_id):
 
        transport = Transport(session=self.session)
 
        client = Client(
            wsdl=self.update_wsdl,
            transport=transport
        )
 
        wsse_header = self.create_wsse_header()
 
        logger.info(
            f"Generated WSSE header for {activity_id}"
        )
 
        # Verify existing activity
        try:
 
            existing_activity = self.retry_soap_call(
                client.service.getActivity,
                planID=plan_id,
                activityID=activity_id,
                _soapheaders=[wsse_header]
            )
 
            logger.info(
                f"Current activity status: "
                f"{getattr(existing_activity, 'status', 'UNKNOWN')}"
            )
 
        except Exception as e:
 
            logger.warning(
                f"Could not fetch current activity status: {e}"
            )
 
        payload = {
            "updateActivityStatusRequest": {
                "activityStatusUpdate": {
                    "planID": plan_id,
                    "activityID": activity_id,
                    "status": "Completed"
                }
            }
        }
 
        try:
 
            response = self.retry_soap_call(
                client.service.updateActivityStatus,
                **payload,
                _soapheaders=[wsse_header]
            )
 
            logger.info(
                f"Update successful for activity {activity_id}"
            )
 
            # Verify updated status
            verified_activity = self.retry_soap_call(
                client.service.getActivity,
                planID=plan_id,
                activityID=activity_id,
                _soapheaders=[wsse_header]
            )
 
            verified_status = getattr(
                verified_activity,
                "status",
                "UNKNOWN"
            )
 
            logger.info(
                f"Verified updated status: {verified_status}"
            )
 
            return verified_activity
 
        except zeep.exceptions.Fault as fault:
 
            logger.error(
                f"SOAP Fault for activity {activity_id}: "
                f"{fault.code} - {fault.message}"
            )
 
            raise
 
        except Exception as e:
 
            logger.exception(
                f"Unexpected error updating activity "
                f"{activity_id}: {e}"
            )
 
            raise