import redis
import os
import json
import logging

logger = logging.getLogger()
logger.setLevel(logging.INFO)

redis_host = os.environ.get('REDIS_HOST', 'localhost')
redis_port = int(os.environ.get('REDIS_PORT', 6379))
redis_password = os.environ.get('REDIS_PASSWORD', None)
if redis_password == "":
    redis_password = None

SHARD_COUNT = 10
PACKET_ID = "1001"
TOTAL_AMOUNT = 10000000000 # 1 Billion cents (100 Million Yuan)
TOTAL_COUNT = 1000000     # 1 Million packets

def lambda_handler(event, context):
    try:
        r = redis.Redis(
            host=redis_host, 
            port=redis_port, 
            password=redis_password, 
            decode_responses=True,
            socket_connect_timeout=10
        )
        r.ping()
    except Exception as e:
        logger.error(f"Failed to connect to Redis: {e}")
        return {"statusCode": 500, "body": str(e)}

    action = event.get("action", "init")
    logger.info(f"Action: {action}")

    if action == "query":
        user_id = event.get("user_id")
        packet_id_query = event.get("packet_id", PACKET_ID)
        
        if not user_id:
            return {"statusCode": 400, "body": "Missing user_id"}
            
        found = False
        amount = 0
        shard = -1
        
        # Scan all shards
        for i in range(SHARD_COUNT):
            records_key = f"red_packet:{packet_id_query}:records:{i}"
            val = r.hget(records_key, user_id)
            if val:
                amount = int(val)
                shard = i
                found = True
                break
        
        if found:
            res = {
                "user_id": user_id,
                "amount_yuan": amount / 100.0,
                "amount_cents": amount,
                "shard": shard
            }
            logger.info(f"Found: {res}")
            return {"statusCode": 200, "body": json.dumps(res)}
        else:
            return {"statusCode": 404, "body": json.dumps({"error": "User not found in any shard"})}

    elif action == "init":
        logger.info(f"--- Initializing Packet: ID={PACKET_ID} ---")
        per_shard_count = TOTAL_COUNT // SHARD_COUNT
        per_shard_amount = TOTAL_AMOUNT // SHARD_COUNT
        
        results = []
        try:
            for i in range(SHARD_COUNT):
                key = f"red_packet:{PACKET_ID}:{i}"
                records_key = f"red_packet:{PACKET_ID}:records:{i}"
                
                pipe = r.pipeline()
                pipe.delete(key)
                pipe.delete(records_key)
                pipe.hset(key, mapping={
                    "stock": per_shard_count,
                    "money": per_shard_amount
                })
                pipe.execute()
                results.append(f"Shard {i} initialized")
                
            return {
                "statusCode": 200, 
                "body": json.dumps({"message": "Initialization Complete", "details": results})
            }
        except Exception as e:
            return {"statusCode": 500, "body": str(e)}
    
    else:
        return {"statusCode": 400, "body": f"Unknown action: {action}"}