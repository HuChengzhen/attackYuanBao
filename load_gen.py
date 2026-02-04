import asyncio
import aiohttp
import time
import random
import os
import signal
import logging

# 目标 URL (本地模拟环境)
URL = "https://yuanbao.tencent.com/api/v1/marketing/redpacket/open" 
PACKET_ID = "1001"

# 真实请求头 (模拟真实移动端用户)
headers = {
  'Accept': 'application/json, text/plain, */*',
  'Accept-Language': 'zh-CN,zh;q=0.9,zh-TW;q=0.8',
  'Connection': 'keep-alive',
  'Content-Type': 'application/json',
  'Origin': 'https://yuanbao.tencent.com',
  'Referer': 'https://yuanbao.tencent.com/chat/naQivTmsDa/066d407e-aeab-4e70-b825-47d05bdbfbfc',
  'Sec-Fetch-Dest': 'empty',
  'Sec-Fetch-Mode': 'cors',
  'Sec-Fetch-Site': 'same-origin',
  'T-UserID': 'Wb3qedZQATm0l3Te',
  'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36',
  'X-AgentID': 'naQivTmsDa/066d407e-aeab-4e70-b825-47d05bdbfbfc',
  'X-HY106': '',
  'X-HY92': '45a7e4bbee0a401c708346bb0300000d01a204',
  'X-HY93': '1a20408320a100bcee0a401c708346bbc485ad9ec5',
  'X-ID': 'Wb3qedZQATm0l3Te',
  'X-Instance-ID': '5',
  'X-Language': 'zh-CN',
  'X-Platform': 'mac',
  'X-Requested-With': 'XMLHttpRequest',
  'X-Source': 'web',
  'X-WebVersion': '2.56.0',
  'X-device-id': '1a20408320a100bcee0a401c708346bbc485ad9ec5',
  'X-os_version': 'Mac OS(10.15.7)-Blink',
  'X-webdriver': '0',
  'X-ybuitest': '0',
  'sec-ch-ua': '"Not(A:Brand";v="8", "Chromium";v="144", "Google Chrome";v="144"',
  'sec-ch-ua-mobile': '?0',
  'sec-ch-ua-platform': '"macOS"',
  'x-commit-tag': 'bfa4be7c',
  'Cookie': 'sensorsdata2015jssdkcross=%7B%22distinct_id%22%3A%22198418adf3d40-026a673e28086da-17525636-1930176-198418adf3e15d2%22%2C%22first_id%22%3A%22%22%2C%22props%22%3A%7B%22%24latest_traffic_source_type%22%3A%22%E8%87%AA%E7%84%B6%E6%90%9C%E7%B4%A2%E6%B5%81%E9%87%8F%22%7D%2C%22identities%22%3A%22eyIkaWRlbnRpdHlfY29va2llX2lkIjoiMTk4NDE4YWRmM2Q0MC0wMjZhNjczZTI4MDg2ZGEtMTc1MjU2MzYtMTkzMDE3Ni0xOTg0MThhZGYzZTE1ZDIifQ%3D%3D%22%2C%22history_login_id%22%3A%7B%22name%22%3A%22%22%2C%22value%22%3A%22%22%7D%7D; _qimei_uuid42=1a20408320a100bcee0a401c708346bbc485ad9ec5; _qimei_i_3=79d278d0960c06da9393fd39588376e2f3e7a5f044085181b4dc2a0b2f90736d336233973989e2a685a4; _qimei_fingerprint=526b209f3ff38c7e1a9d664611ff7c26; _qimei_h38=45a7e4bbee0a401c708346bb0300000d01a204; _ga=GA1.1.87049755.1770166211; hy_source=web; _gcl_au=1.1.63813207.1770166211; _qimei_i_1=53fa2586900b578ec5c5ac650e8422e4f7eff7f612530086b2dd7a582593206c6163639539d8e0dcd2b6dfdb; hy_user=Wb3qedZQATm0l3Te; hy_token=8tE8bq6InCxff5mUqQZfc9aGHP6NPD80Cr/k258SiLJ0SRKVmpnUylkLLyDfCVTF4Qy7QgHciGXYITIeIhDcQEkni8T3r1tcURa+R1gwH96DTlu+WV2WsgFndtnkBbCiVzk5HLMaBd3gAV7T7m8ZIFjpppqGkGBCfIYNiCE+S5oRGbnWfx/y7Vwlzrtii8lsoe9KGpnY24vB6FH230xW42DKMShMDi7lid0htxJeaD8oAT9iPRllx6a9O8HMDebIEkXjZKj2lloXJlJj/ntZbexK6MXp+c0nsggwwX3SDSBlsiCEmoV1DuB9jr+MLFY7iyeOjl9j+1jXzJfMj/4TeJIgGCSdX7CGBTbvO87YQS47Q4VPOPzeirQ/uIb4QKqXwVwMmr8w1FJp/GSwD3cME9pMbU0eLYCiRH5buvZfjt/e3jOSKtx3OjpseNcChLMcR7P6JYOydPsRQqF/YRD21RkNrKVPowlcd+9Z9D6fMEerG1wtwB3j8nXx8LRAE/0Bmd+hzpC5dF0HHrPRPJgLEz1iYiOE1QUUBpFpKcYuXiDC35egyJ+sGD1HLv/fQlmE; _ga_6P1G7NCG3R=GS2.1.s1770176873$o2$g1$t1770178255$j60$l0$h1574148086'
}


# 并发协程数量 
# 拟人化模式下，并发数代表“在线用户数”，QPS 会低于纯压测模式
CONCURRENCY = 500 
DURATION = 60 # 持续 60 秒

# 统计数据
total_requests = 0
success_count = 0
status_codes = {}
start_time = time.time()
running = True

def handle_sigint(signum, frame):
    global running
    print("\n🛑 正在停止测试...")
    running = False

signal.signal(signal.SIGINT, handle_sigint)

async def worker(session, worker_id):
    """
    模拟单个用户的行为循环
    """
    global total_requests, success_count
    
    # 每个用户有独特的 ID
    user_id = f"user_{random.randint(100000, 999999)}"
    
    while running:
        # 1. 模拟思考时间 (Think Time)
        # 用户不会在一秒内疯狂点击，通常会有 0.5s - 3.0s 的间隔
        # 使用随机分布模拟不同手速的用户
        think_time = random.uniform(0.1, 1.5) 
        await asyncio.sleep(think_time)
        
        if not running: break

        payload = {
            "user_id": user_id, 
            "packet_id": PACKET_ID,
            "timestamp": int(time.time() * 1000)
        }
        
        try:
            # 2. 发起请求
            async with session.post(URL, json=payload, headers=REAL_HEADERS, ssl=False) as response:
                total_requests += 1
                
                code = response.status
                if code not in status_codes:
                    status_codes[code] = 0
                status_codes[code] += 1
                
                if code == 200:
                    success_count += 1
                    # 模拟用户抢到后的兴奋延迟（不再立即抢下一个）
                    await asyncio.sleep(random.uniform(1.0, 3.0))
                elif code == 429:
                    # 模拟用户被限流后的等待
                    await asyncio.sleep(2.0)
                
                await response.read()
                
        except Exception as e:
            pass

async def monitor():
    global total_requests, running
    last_count = 0
    while running:
        await asyncio.sleep(1)
        current_count = total_requests
        qps = current_count - last_count
        
        stats = ", ".join([f"{k}: {v}" for k, v in status_codes.items()])
        
        print(f"🚀 在线用户: {CONCURRENCY} | 真实QPS: {qps}/s | 总请求: {current_count} | 抢到: {success_count}")
        if stats:
            print(f"   📊 状态分布: {{{stats}}}")
            
        last_count = current_count
        
        if time.time() - start_time > DURATION:
            print("\n⏱️ 演练结束...")
            running = False

async def main():
    print(f"🔥 启动高保真用户行为模拟...")
    print(f"🎯 目标靶场: {URL}")
    print(f"👥 模拟在线用户数: {CONCURRENCY}")
    print(f"⏱️ 持续时间: {DURATION}秒")
    print("---------------------------------------------------")
    
    connector = aiohttp.TCPConnector(limit=0, ttl_dns_cache=300)
    
    async with aiohttp.ClientSession(connector=connector) as session:
        tasks = []
        for i in range(CONCURRENCY):
            tasks.append(asyncio.create_task(worker(session, i)))
        
        monitor_task = asyncio.create_task(monitor())
        await asyncio.gather(*tasks, monitor_task, return_exceptions=True)

if __name__ == "__main__":
    try:
        import uvloop
        asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())
        print("✅ 使用 uvloop 内核")
    except ImportError:
        pass
        
    asyncio.run(main())
