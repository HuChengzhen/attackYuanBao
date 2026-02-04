-- grab_red_packet.lua
-- KEYS[1]: 红包池的 Key (例如: "red_packet:1001")
-- KEYS[2]: 已领取记录的 Key (例如: "red_packet:1001:records")
-- ARGV[1]: 用户 ID (例如: "user_888")

local packet_key = KEYS[1]
local records_key = KEYS[2]
local user_id = ARGV[1]

-- 1. 检查用户是否已经领取过 (防重复领取)
if redis.call("HEXISTS", records_key, user_id) == 1 then
    return -1 -- 错误码 -1: 代表已领取过
end

-- 2. 获取当前红包池状态
-- 假设 Hash 结构: { "stock": 剩余个数, "money": 剩余金额(单位:分) }
local stock = tonumber(redis.call("HGET", packet_key, "stock"))
local money = tonumber(redis.call("HGET", packet_key, "money"))

-- 3. 校验库存
if stock == nil or stock <= 0 then
    return -2 -- 错误码 -2: 红包已被抢完
end

-- 4. 计算本次领取的金额 (单位: 分)
local amount = 0

if stock == 1 then
    -- 如果是最后一个红包，直接拿走剩余所有金额
    amount = money
else
    -- 二倍均值算法: 随机范围 [1, 剩余人均金额 * 2)
    -- 剩余人均金额 = money / stock
    local max_amount = math.floor((money / stock) * 2)
    
    -- 保证至少 1 分钱
    if max_amount < 1 then max_amount = 1 end
    
    -- 生成随机金额
    -- redis.math.random(n) 返回 1 到 n 之间的整数
    amount = math.random(1, max_amount)
end

-- 5. 执行扣减
redis.call("HINCRBY", packet_key, "stock", -1)
redis.call("HINCRBY", packet_key, "money", -amount)

-- 6. 记录领取日志
redis.call("HSET", records_key, user_id, amount)

-- 7. 返回抢到的金额
return amount
