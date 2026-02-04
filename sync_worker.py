import redis
import sqlite3
import time
import os

# 配置 Redis 连接
REDIS_HOST = os.environ.get('REDIS_HOST', 'localhost')
REDIS_PORT = int(os.environ.get('REDIS_PORT', 6379))
REDIS_PASSWORD = os.environ.get('REDIS_PASSWORD', None)

SHARD_COUNT = 10
PACKET_ID = "1001" # 监听的目标红包ID

def get_redis_client():
    try:
        return redis.Redis(
            host=REDIS_HOST, 
            port=REDIS_PORT, 
            password=REDIS_PASSWORD, 
            decode_responses=True
        )
    except Exception as e:
        print(f"Redis 连接失败: {e}")
        return None

def init_db():
    """初始化银行数据库"""
    conn = sqlite3.connect('bank.db')
    c = conn.cursor()
    
    # 用户余额表
    c.execute('''CREATE TABLE IF NOT EXISTS user_balance (
                    user_id TEXT PRIMARY KEY,
                    balance INTEGER DEFAULT 0,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                 )''')
    
    # 交易流水表 (用于幂等/防重)
    c.execute('''CREATE TABLE IF NOT EXISTS transactions (
                    tx_id TEXT PRIMARY KEY,
                    user_id TEXT,
                    amount INTEGER,
                    packet_id TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                 )''')
    
    conn.commit()
    conn.close()
    print("🏦 银行数据库 (bank.db) 初始化完成")

def sync_money():
    """从 Redis 同步资金到 SQLite"""
    r = get_redis_client()
    if not r: return
    
    conn = sqlite3.connect('bank.db')
    c = conn.cursor()
    
    total_synced_amount = 0
    total_tx_count = 0
    
    print("🔄 开始执行入账同步任务...")
    
    for i in range(SHARD_COUNT):
        shard_records_key = f"red_packet:{PACKET_ID}:records:{i}"
        
        # 获取该分片的所有记录
        records = r.hgetall(shard_records_key)
        
        for user_id, amount_str in records.items():
            amount = int(amount_str)
            # 构造唯一的交易流水号: packet_id + user_id
            # 真实场景可能需要更复杂的 UUID，这里简化
            tx_id = f"{PACKET_ID}_{user_id}"
            
            try:
                # 1. 尝试插入流水记录 (如果已存在则会抛出 IntegrityError，实现防重)
                c.execute("INSERT INTO transactions (tx_id, user_id, amount, packet_id) VALUES (?, ?, ?, ?)",
                          (tx_id, user_id, amount, PACKET_ID))
                
                # 2. 如果流水插入成功，则更新用户余额
                # Upsert 逻辑: 如果用户不存在则插入，存在则累加
                c.execute('''INSERT INTO user_balance (user_id, balance) VALUES (?, ?)
                             ON CONFLICT(user_id) DO UPDATE SET 
                             balance = balance + ?,
                             updated_at = CURRENT_TIMESTAMP''', 
                             (user_id, amount, amount))
                
                print(f"  ✅ [入账成功] 用户: {user_id} | 金额: {amount/100} 元")
                total_synced_amount += amount
                total_tx_count += 1
                
            except sqlite3.IntegrityError:
                # 交易已存在，跳过
                pass
            except Exception as e:
                print(f"  ❌ [入账失败] 用户: {user_id}: {e}")

    conn.commit()
    conn.close()
    
    if total_tx_count > 0:
        print(f"📈 本次同步完成: 共 {total_tx_count} 笔交易, 总金额 {total_synced_amount/100} 元")
    else:
        print("💤 暂无新交易需要同步")

if __name__ == "__main__":
    init_db()
    
    # 模拟 Worker 持续运行，每隔 5 秒同步一次
    try:
        while True:
            sync_money()
            time.sleep(5)
    except KeyboardInterrupt:
        print("\n🛑 入账服务已停止")
