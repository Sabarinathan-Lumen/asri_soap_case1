import zeep
from zeep import Client
from zeep.transports import Transport
from requests import Session
from lxml import etree
import json
import os
from datetime import datetime, timedelta

# --- CONFIGURATION ---
# Login Service (Step 2)
LOGIN_WSDL = "http://amd-odoprod.level3.com:80/dop/security/LoginService?wsdl"
LOGIN_USER = "your-login-user"
LOGIN_PASS = "your-login-password"

# Update Service (Step 4)
UPDATE_WSDL = "http://amd-odoprod.level3.com/aff/DynamicProcessManagerSvc?wsdl"
WSSE_USER = "AFFSuper"

# Token cache file
TOKEN_CACHE_FILE = "token_cache.json"
TOKEN_VALIDITY_HOURS = 24

def get_valid_token():
    """
    Get a valid token. Checks cache first, if expired or missing, gets a new one.
    Returns the token and session object.
    """
    # Check if we have a cached token
    if os.path.exists(TOKEN_CACHE_FILE):
        try:
            with open(TOKEN_CACHE_FILE, 'r') as f:
                cache = json.load(f)
            
            # Check if token is still valid (< 24 hours old)
            token_time = datetime.fromisoformat(cache['timestamp'])
            if datetime.now() - token_time < timedelta(hours=TOKEN_VALIDITY_HOURS):
                print(f"✓ Using cached token (expires in {(timedelta(hours=TOKEN_VALIDITY_HOURS) - (datetime.now() - token_time)).seconds // 3600} hours)")
                # Create session with cached cookies if available
                session = Session()
                if 'cookies' in cache:
                    session.cookies.update(cache['cookies'])
                return cache['token'], session
            else:
                print("⚠ Cached token expired, getting new token...")
        except Exception as e:
            print(f"⚠ Error reading cache: {e}, getting new token...")
    
    # Get a new token
    print("--- Getting New Token (Valid for 24hrs) ---")
    try:
        session = Session()
        transport = Transport(session=session)
        login_client = Client(wsdl=LOGIN_WSDL, transport=transport)
        
        # Login to get token
        login_response = login_client.service.login(
            userID=LOGIN_USER,
            password=LOGIN_PASS
        )
        
        print("✓ Login successful!")
        print(f"Login Response: {login_response}")
        
        # Cache the token
        cache_data = {
            'token': str(login_response) if login_response else 'session_established',
            'timestamp': datetime.now().isoformat(),
            'cookies': dict(session.cookies)
        }
        
        with open(TOKEN_CACHE_FILE, 'w') as f:
            json.dump(cache_data, f, indent=2)
        
        print(f"✓ Token cached to {TOKEN_CACHE_FILE}")
        return cache_data['token'], session
        
    except Exception as e:
        print(f"✗ Login failed: {e}")
        raise

def clear_token_cache():
    """Clear the cached token to force a new login."""
    if os.path.exists(TOKEN_CACHE_FILE):
        os.remove(TOKEN_CACHE_FILE)
        print(f"✓ Token cache cleared")
    else:
        print("⚠ No token cache found")

def automate_asri():
    # --- STEP 1: Data (Live Record) ---
    # CPE Service Order-1344690-3798623
    orders = [

        
        {
            "plan_id": "6554BBE2B33B45B1A6DE9834219203851695131063",
            "activity_id": "0E18B177207A4120A244D0E4B2899ACF"
        },
        {
            "plan_id": "7EC69E3A80B044B884BA3721188FE1A11779202655",
            "activity_id": "E4DF9C1B3AC840A19EB88B23DEE84CA6"
        },
        {
            "plan_id": "872DE80A05344A31B02E81AAFF58F1AF1694478314",
            "activity_id": "8D678D458E884B709A9A84397DC2E066"
        },
        {
            "plan_id": "AC66A9C3DD184395AFA8A52FDB4515921777998660",
            "activity_id": "8FC3807471584EA0818E7ACD8328BA51"
        },
        {
            "plan_id": "AD3AFB054D5641A79809157A4203A50F1697612936",
            "activity_id": "F05F793EEE8B46DE8101320DF52C313C"
        },
        {
            "plan_id": "B648D01CBC0A4F5C885ECB25560DC86D1694181519",
            "activity_id": "6C5B44459336426E8FD391D0FFFBA0AE"
        },
        {
            "plan_id": "B7B7B08FBDEB4C979D3A406B8F370C511692893567",
            "activity_id": "B66C317CF1A64C5DB7B8889DCD4478CD"
        },
        {
            "plan_id": "CCE00E31E0F243D19906B8C754E1F9071777301099",
            "activity_id": "E067F9B9D7B14A648FA2E58EBFE8382D"
        },
        {
            "plan_id": "D02636A4A68341489D13856FA5717A3F1531496606",
            "activity_id": "0CBABE43F7C94D51BFFB2F2533401EF3"
        }
       
    ]

    # --- STEP 2: Get/Reuse Token (Valid for 24hrs) ---
    print("--- STEP 1: Token Authentication ---")
    try:
        token, session = get_valid_token()
    except Exception as e:
        print(f"✗ Authentication failed: {e}")
        return

    # --- STEP 3-6: Loop and Update ---
    print("\n--- STEP 2: Starting Update Loop ---")
    
    # Create the client for the update service with authenticated session
    transport = Transport(session=session)
    update_client = Client(wsdl=UPDATE_WSDL, transport=transport)

    # We manually build the Security Header using the token from login
    # The token from the login service is used as the password
    header_element = etree.Element(
        "{http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd}Security",
        attrib={"{http://schemas.xmlsoap.org/soap/envelope/}mustUnderstand": "1"}
    )
    user_token_elem = etree.SubElement(header_element, "{http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd}UsernameToken")
    user_token_elem.set("{http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-1.0.xsd}Id", "UsernameToken-Python-Request")
    
    user_node = etree.SubElement(user_token_elem, "{http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd}Username")
    user_node.text = WSSE_USER
    
    pass_node = etree.SubElement(user_token_elem, "{http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd}Password")
    pass_node.set("Type", "http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-username-token-profile-1.0#PasswordText")
    # Use the token from login as the password
    pass_node.text = token

    for order in orders:
        print(f"\nProcessing Plan ID: {order['plan_id']}...")
        print(f"Activity ID: {order['activity_id']}")

        # STEP 4: Check current status first
        try:
            print(f"  → Checking current status...")
            current_activity = update_client.service.getActivity(
                planID=order['plan_id'],
                activityID=order['activity_id'],
                _soapheaders=[header_element]
            )
            
            if current_activity and hasattr(current_activity, 'status'):
                current_status = current_activity.status
                current_state = current_activity.state if hasattr(current_activity, 'state') else 'N/A'
                print(f"  → Current status: {current_status} | State: {current_state}")
                
                if str(current_status).lower() == 'completed' and str(current_state).lower() == 'completed':
                    print(f"  ⚠ SKIPPED: Activity is already fully Completed (completed on {current_activity.completeDate if hasattr(current_activity, 'completeDate') else 'N/A'})")
                    continue
            else:
                print(f"  ⚠ Could not retrieve current status, proceeding with update...")
                
        except Exception as e:
            print(f"  ⚠ Status check failed: {e}")
            print(f"  → Proceeding with update attempt...")

        # STEP 5: Update Activity Status
        print(f"  → Updating activity status to 'Completed'...")
        payload = {
            'updateActivityStatusRequest': {
                'activityStatusUpdate': {
                    'planID': order['plan_id'],
                    'activityID': order['activity_id'],
                    'status': 'Completed'
                }
            }
        }

        try:
            response = update_client.service.updateActivityStatus(
                **payload, 
                _soapheaders=[header_element]
            )
            print(f"    ✓ Activity status updated")

        except zeep.exceptions.Fault as fault:
            print(f"    ✗ Activity status update failed")
            print(f"      Fault Code: {fault.code}")
            print(f"      Fault Message: {fault.message}")
        except Exception as e:
            print(f"    ✗ ERROR: {e}")
        
        # STEP 6: Update Forecast Status (this updates the 'state' field that the portal displays!)
        print(f"  → Updating state to 'Completed' via forecast status...")
        forecast_payload = {
            'updateActivityStatusRequest': {
                'activityStatusUpdate': {
                    'planID': order['plan_id'],
                    'activityID': order['activity_id'],
                    'status': 'Completed'  # Use 'Completed' (not 'COMPLETED') to update state field
                }
            }
        }

        try:
            forecast_response = update_client.service.updateActivityForecastStatus(
                **forecast_payload,
                _soapheaders=[header_element]
            )
            print(f"    ✓ State updated to Completed")
            print(f"\n  ✓✓✓ SUCCESS: Activity fully completed! Portal should now show Completed.")

        except zeep.exceptions.Fault as fault:
            print(f"    ✗ State update failed")
            print(f"      Fault Code: {fault.code}")
            print(f"      Fault Message: {fault.message}")
        except Exception as e:
            print(f"    ✗ ERROR: {e}")

if __name__ == "__main__":
    # To see the actual XML being sent (for comparison with SOAP UI), uncomment these 2 lines:
    # import logging.config
    # logging.basicConfig(level=logging.DEBUG)
    
    import sys
    
    # Check for command line arguments
    if len(sys.argv) > 1:
        if sys.argv[1] == '--clear-cache':
            clear_token_cache()
            sys.exit(0)
        elif sys.argv[1] == '--help':
            print("Usage:")
            print("  python app.py              - Run automation (uses cached token if valid)")
            print("  python app.py --clear-cache - Clear token cache and force new login")
            print("  python app.py --help       - Show this help message")
            sys.exit(0)
    
    automate_asri()