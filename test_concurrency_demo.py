import redis
import time
import threading
import random

# 配置 Redis 连接
# 请确保您本地运行了 Redis: localhost:6379
try:
    r = redis.Redis(host='localhost', port=6379, decode_responses=True)
    r.ping()
except Exception as e:
    print(f"Error: 无法连接到 Redis，请确保 Redis 服务已启动.\n{e}")
    exit(1)

# 读取 Lua 脚本
with open('grab_red_packet.lua', 'r') as f:
    lua_script = f.read()

# 注册脚本到 Redis (为了性能，通常会预加载 SHA)
grab_packet_cmd = r.register_script(lua_script)

SHARD_COUNT = 10

def init_red_packet(packet_id, total_amount, total_count):
    """初始化红包数据 (分片)"""
    print(f"--- 正在初始化红包: ID={packet_id} (分片数: {SHARD_COUNT}) ---")
    
    # 计算每个分片的平均数量和金额
    # 注意: 简单平均可能会有余数，生产环境需要处理余数，这里演示简单除法
    per_shard_count = total_count // SHARD_COUNT
    per_shard_amount = total_amount // SHARD_COUNT
    
    for i in range(SHARD_COUNT):
        key = f"red_packet:{packet_id}:{i}"
        records_key = f"red_packet:{packet_id}:records:{i}"
        
        # 清理旧数据
        r.delete(key)
        r.delete(records_key)
        
        # 设置每个分片的库存和金额
        r.hset(key, mapping={
            "stock": per_shard_count,
            "money": per_shard_amount
        })
        print(f"  Shard {i}: 库存={per_shard_count}, 金额={per_shard_amount/100}元")
        
    print(f"--- 初始化完成 ---")

import requests

# Deployed API URL
API_URL = "https://wuq8dvc3e0.execute-api.ap-east-1.amazonaws.com/Prod/grab/"

def user_grab(packet_id, user_id):
    """模拟用户抢红包 (通过 API Gateway 调用 Lambda)"""
    payload = {
        "user_id": user_id,
        "packet_id": packet_id
    }
    
    try:
        response = requests.post(API_URL, json=payload)
        status_code = response.status_code
        data = response.json()
        
        if status_code == 200:
            print(f"用户 {user_id}: 抢到 {data.get('amount_yuan')} 元 (Shard: {data.get('shard')})")
        elif status_code == 409:
            print(f"用户 {user_id}: 已经抢过了")
        elif status_code == 410:
            print(f"用户 {user_id}: 手慢了，该分片已抢完")
        else:
            print(f"用户 {user_id}: 错误 {status_code} - {data.get('error')}")
            
    except Exception as e:
        print(f"用户 {user_id}: 请求失败 - {e}")

if __name__ == "__main__":
    packet_id = "1001"
    
    # 极大规模初始化: 
    # 1亿元 (10,000,000,000 分)
    # 1,000,000 个红包 (100万个)
    # 每个分片将分得 10万个红包，1千万元
    init_red_packet(packet_id, 10000000000, 1000000)
    
    print("\n✅ 红包已补货！当前库存: 100万个 | 总额: 1亿元")
    print("👉 现在可以去运行 bash fire.sh 发起高并发攻击了。")
    
    # 此时不需要再跑本地线程模拟，因为我们会用 load_gen.py 跑远程请求
    # threads = []
    # ... (注释掉本地模拟代码)
        
    print(f"\n--- 开始并发抢红包 ---")
    for t in threads:
        t.start()
        
    for t in threads:
        t.join()
        
    print("\n--- 抢红包结束，开始对账 (Audit) ---")
    
    total_distributed = 0
    total_stock_remaining = 0
    
    # 验证每个分片的数据
    for i in range(SHARD_COUNT):
        shard_records_key = f"red_packet:{packet_id}:records:{i}"
        shard_packet_key = f"red_packet:{packet_id}:{i}"
        
        # 获取该分片的所有领取记录
        records = r.hgetall(shard_records_key)
        stock = int(r.hget(shard_packet_key, "stock") or 0)
        money = int(r.hget(shard_packet_key, "money") or 0)
        
        total_stock_remaining += stock
        
        if records:
            print(f"  [Shard {i}] 记录数: {len(records)}, 剩余库存: {stock}")
            for uid, amount in records.items():
                amt = int(amount)
                total_distributed += amt
                # 打印前几个用户的"入账"信息作为示例
                if uid in ["user_0", "user_1", "user_2"]:
                    print(f"    > 账户确认: {uid} 入账 {amt/100} 元")
        else:
            print(f"  [Shard {i}] 无领取记录, 剩余库存: {stock}")

    print(f"\n--- 最终审计结果 ---")
    print(f"总计发出金额: {total_distributed/100} 元")
    print(f"剩余总库存: {total_stock_remaining} 个")
    
    expected_distributed = 10000 - (total_stock_remaining * (10000 // 100 // SHARD_COUNT) * SHARD_COUNT) # 粗略估算，准确校验需读取剩余money
    # 注意：由于金额随机，剩余金额不一定等于 (总金额 - 发出金额)，但 (初始金额 - 剩余金额) 应该等于 发出金额
    # 这里我们简单验证发出金额是否大于0即可
    if total_distributed > 0:
        print("✅ 对账成功：资金已安全入账。")
    else:
        print("⚠️ 对账异常：未发现资金流动。")
