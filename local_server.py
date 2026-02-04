from aiohttp import web
import sys
import os
import json
import logging

# Ensure src is in path
sys.path.append(os.getcwd())

# Mock Environment Variables
os.environ["REDIS_HOST"] = "localhost"
os.environ["REDIS_PORT"] = "6379"
# Ensure password is empty/None for local redis
if "REDIS_PASSWORD" in os.environ:
    del os.environ["REDIS_PASSWORD"]

# Mock boto3 to prevent credential errors
import boto3
from unittest.mock import MagicMock
boto3.client = MagicMock()

# Import the Lambda Handler
from src import app

async def handle_grab(request):
    try:
        body = await request.json()
    except:
        body = {}
    
    # Construct Lambda Event
    event = {
        "body": json.dumps(body),
        "headers": {
            "X-Signature": request.headers.get("X-Signature", "")
        }
    }
    context = {}
    
    # Call Handler
    response = app.lambda_handler(event, context)
    
    return web.Response(
        body=response.get("body", "{}"),
        status=response.get("statusCode", 200),
        content_type='application/json'
    )

app_server = web.Application()
app_server.add_routes([web.post('/grab', handle_grab)])

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    print("🚀 Starting Local Server on http://localhost:8080")
    web.run_app(app_server, port=8080)
