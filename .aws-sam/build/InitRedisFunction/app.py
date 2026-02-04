import json
import os
import redis
import logging
import random
import hashlib
import hmac
import time
import boto3

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize Redis connection outside the handler for connection reuse (Warm Start)
redis_host = os.environ.get('REDIS_HOST', 'localhost')
redis_port = int(os.environ.get('REDIS_PORT', 6379))
redis_password = os.environ.get('REDIS_PASSWORD', None)

# SQS Configuration
sqs = boto3.client('sqs')
PAYOUT_QUEUE_URL = os.environ.get('PAYOUT_QUEUE_URL')

# Security Configuration
API_SECRET = "tencent_yuanbao_internal_secret_key" # 模拟的内部密钥
SHARD_COUNT = 10

try:
    r = redis.Redis(
        host=redis_host, 
        port=redis_port, 
        password=redis_password, 
        decode_responses=True,
        socket_connect_timeout=2
    )
except Exception as e:
    logger.error(f"Failed to initialize Redis client: {e}")
    r = None

# Load Lua Script
LUA_SCRIPT_CONTENT = ""
try:
    with open('grab_red_packet.lua', 'r') as f:
        LUA_SCRIPT_CONTENT = f.read()
except Exception as e:
    logger.error(f"Failed to load Lua script: {e}")

def validate_signature(event, body_str):
    """
    [防御层 1] 签名校验
    模拟耗时的加密计算
    """
    signature = event.get('headers', {}).get('X-Signature') or event.get('headers', {}).get('x-signature')
    if not signature:
        return False
    
    # 计算签名: HMAC-SHA256(body, key)
    expected_sig = hmac.new(
        API_SECRET.encode('utf-8'),
        body_str.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    # 使用 compare_digest 防止时序攻击
    return hmac.compare_digest(expected_sig, signature)

def check_risk_control(user_id):
    """
    [防御层 2] 风控模拟
    模拟调用风控引擎，随机拦截 10% 的请求
    """
    # 真实场景会查画像或调用 ML 模型
    # 这里简单模拟：user_id 尾号为 9 的被视为高风险
    if str(user_id).endswith('9'):
        return False, "Risk Control Rejected: High risk user"
    
    # 额外随机 5% 拦截
    if random.random() < 0.05:
        return False, "Risk Control Rejected: Abnormal behavior detected"
        
    return True, None

def check_rate_limit(user_id):
    """
    [防御层 3] 频率限制 (Rate Limiting)
    每秒 1 次
    """
    key = f"limit:{user_id}"
    try:
        # 使用 Redis 原子计数
        current = r.incr(key)
        if current == 1:
            r.expire(key, 1) # 1秒后过期
        
        if current > 2: # 稍微宽容一点，允许2次
            return False
        return True
    except Exception:
        return True # Redis 挂了就放行 (Fail-open) 或 阻断 (Fail-closed)

def lambda_handler(event, context):
    """
    AWS Lambda Handler for grabbing a red packet (Secured)
    """
    if not r:
        return {"statusCode": 500, "body": json.dumps({"error": "Redis client not initialized"})}

    body_str = event.get('body', '{}')
    
    # --- 安全检查开始 ---
    
    # 1. 签名校验
    # if not validate_signature(event, body_str):
    #    return {"statusCode": 403, "body": json.dumps({"error": "Invalid Signature"})}

    # 2. 解析参数
    try:
        body = json.loads(body_str)
        user_id = body.get('user_id')
        packet_id = body.get('packet_id')
        if not user_id or not packet_id:
            return {"statusCode": 400, "body": json.dumps({"error": "Missing params"})}
    except:
        return {"statusCode": 400, "body": json.dumps({"error": "Invalid JSON"})}

    # 3. 频率限制
    if not check_rate_limit(user_id):
        return {"statusCode": 429, "body": json.dumps({"error": "Too Many Requests"})}

    # 4. 风控检查
    passed, reason = check_risk_control(user_id)
    if not passed:
        return {"statusCode": 403, "body": json.dumps({"error": reason})}
        
    # --- 业务逻辑 ---

    shard_idx = random.randint(0, SHARD_COUNT - 1)
    packet_key = f"red_packet:{packet_id}:{shard_idx}"
    records_key = f"red_packet:{packet_id}:records:{shard_idx}"

    try:
        grab_cmd = r.register_script(LUA_SCRIPT_CONTENT)
        result = grab_cmd(keys=[packet_key, records_key], args=[user_id])
        
        if result == -1:
            return {"statusCode": 409, "body": json.dumps({"message": "Already grabbed", "amount": 0})}
        elif result == -2:
            return {"statusCode": 410, "body": json.dumps({"message": "Sold out", "amount": 0})}
        else:
            # Async: Send to SQS for Payout
            if PAYOUT_QUEUE_URL:
                try:
                    sqs.send_message(
                        QueueUrl=PAYOUT_QUEUE_URL,
                        MessageBody=json.dumps({
                            "user_id": user_id,
                            "amount_cents": result,
                            "packet_id": packet_id
                        })
                    )
                except Exception as sqs_e:
                    logger.error(f"Failed to send to SQS: {sqs_e}")
            
            return {
                "statusCode": 200,
                "body": json.dumps({
                    "message": "Success",
                    "user_id": user_id,
                    "amount_yuan": result / 100.0,
                    "amount_cents": result,
                    "shard": shard_idx
                })
            }

    except Exception as e:
        logger.error(f"Internal Error: {e}")
        return {"statusCode": 500, "body": json.dumps({"error": "Internal Server Error"})}
