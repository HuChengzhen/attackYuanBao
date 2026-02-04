import redis
import os

# Connect to Redis
try:
    r = redis.Redis(host='localhost', port=6379, decode_responses=True)
    r.ping()
except Exception as e:
    print(f"Error: Cannot connect to Redis.\n{e}")
    exit(1)

# Load Lua
with open('grab_red_packet.lua', 'r') as f:
    lua_script = f.read()

SHARD_COUNT = 10
PACKET_ID = "1001"
TOTAL_AMOUNT = 10000000000 # 1 Billion cents (100 Million Yuan)
TOTAL_COUNT = 1000000     # 1 Million packets

def init_red_packet():
    print(f"--- Initializing Packet: ID={PACKET_ID} ---")
    per_shard_count = TOTAL_COUNT // SHARD_COUNT
    per_shard_amount = TOTAL_AMOUNT // SHARD_COUNT
    
    for i in range(SHARD_COUNT):
        key = f"red_packet:{PACKET_ID}:{i}"
        records_key = f"red_packet:{PACKET_ID}:records:{i}"
        
        r.delete(key)
        r.delete(records_key)
        
        r.hset(key, mapping={
            "stock": per_shard_count,
            "money": per_shard_amount
        })
        print(f"  Shard {i}: Stock={per_shard_count}, Money={per_shard_amount/100}")
        
    print(f"--- Initialization Complete ---")

if __name__ == "__main__":
    init_red_packet()
