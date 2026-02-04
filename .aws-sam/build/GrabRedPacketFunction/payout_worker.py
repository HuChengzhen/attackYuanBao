import json
import os
import logging
import requests
import boto3

# Configuration
logger = logging.getLogger()
logger.setLevel(logging.INFO)

PAYPAL_CLIENT_ID = os.environ.get('PAYPAL_CLIENT_ID', '')
PAYPAL_CLIENT_SECRET = os.environ.get('PAYPAL_CLIENT_SECRET', '')
PAYPAL_MODE = os.environ.get('PAYPAL_MODE', 'sandbox') # sandbox or live

BASE_URL = "https://api-m.sandbox.paypal.com" if PAYPAL_MODE == 'sandbox' else "https://api-m.paypal.com"

def get_access_token():
    if not PAYPAL_CLIENT_ID or not PAYPAL_CLIENT_SECRET:
        logger.error("PayPal credentials not configured.")
        return None
        
    url = f"{BASE_URL}/v1/oauth2/token"
    headers = {
        "Accept": "application/json",
        "Accept-Language": "en_US",
    }
    data = {"grant_type": "client_credentials"}
    
    try:
        response = requests.post(
            url, 
            headers=headers, 
            data=data, 
            auth=(PAYPAL_CLIENT_ID, PAYPAL_CLIENT_SECRET),
            timeout=5
        )
        response.raise_for_status()
        return response.json()['access_token']
    except Exception as e:
        logger.error(f"Failed to get PayPal token: {e}")
        return None

def send_payout(recipient_email, amount, currency="USD"):
    token = get_access_token()
    if not token:
        return False
    
    url = f"{BASE_URL}/v1/payments/payouts"
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}"
    }
    
    # Unique batch ID to prevent duplicates
    batch_id = f"batch_{recipient_email}_{amount}_{os.urandom(4).hex()}"
    
    payload = {
        "sender_batch_header": {
            "sender_batch_id": batch_id,
            "email_subject": "You have a Red Packet!"
        },
        "items": [
            {
                "recipient_type": "EMAIL",
                "amount": {
                    "value": str(amount),
                    "currency": currency
                },
                "note": "Thanks for playing Yuanbao Attack!",
                "sender_item_id": "item_1",
                "receiver": recipient_email
            }
        ]
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=10)
        logger.info(f"PayPal Response: {response.status_code} {response.text}")
        if response.status_code in [200, 201]:
            return True
        return False
    except Exception as e:
        logger.error(f"PayPal Payout Failed: {e}")
        return False

def lambda_handler(event, context):
    """
    SQS Worker for PayPal Payouts
    """
    for record in event['Records']:
        try:
            body = json.loads(record['body'])
            user_id = body.get('user_id')
            amount_cents = body.get('amount_cents')
            
            logger.info(f"Processing payout for {user_id}: {amount_cents} cents")
            
            # Simple check to see if user_id looks like an email
            if "@" not in user_id:
                logger.warning(f"User ID {user_id} is not a valid email. Skipping PayPal.")
                continue
                
            # Convert cents to dollars (or whatever currency)
            # Assuming 100 cents = 1 Unit. 
            # Note: PayPal might have minimum limits (e.g., $0.01 or more).
            amount_val = amount_cents / 100.0
            
            # Send Payout
            if send_payout(user_id, amount_val):
                logger.info(f"Payout successful for {user_id}")
            else:
                logger.error(f"Payout failed for {user_id}")
                # Optionally: Raise exception to trigger SQS retry (DLQ)
                # raise Exception("Payout Failed")
                
        except Exception as e:
            logger.error(f"Error processing record: {e}")
            
    return {"status": "success"}
