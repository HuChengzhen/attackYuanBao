![YuanBao](./YuanBao.jpg)

# Yuanbao Red Packet Attack Defense Demo (元宝红包高并发攻防演示)

这是一个基于 AWS Serverless (SAM) 和 Redis (Lua) 构建的高并发红包抢夺系统演示。该项目展示了如何处理高并发下的数据一致性问题（超卖）、公平算法（二倍均值法）以及基本的安全防御措施（签名校验、风控、限流）。

## 🚀 项目架构

该项目采用 Serverless 架构，利用 AWS Lambda 的弹性伸缩能力应对流量洪峰，并结合 Redis 原子操作保证数据一致性。

*   **计算层**: AWS Lambda (Python 3.9) - 处理业务逻辑。
*   **存储层**: Redis (ElastiCache) - 负责高并发下的库存扣减和金额计算。
*   **消息队列**: AWS SQS - 异步解耦“抢红包”和“发钱”动作，削峰填谷。
*   **网关**: Amazon API Gateway - 暴露 RESTful API。

### 核心流程

1.  **抢红包 (同步)**: 用户请求 -> API Gateway -> Lambda -> Redis (执行 Lua 脚本原子扣减) -> 返回抢夺结果。
2.  **发钱 (异步)**: Lambda (抢夺成功) -> 发送消息至 SQS -> Lambda Worker -> 模拟转账/发钱。

## ✨ 核心特性

*   **高并发一致性**: 使用 Redis Lua 脚本 (`src/grab_red_packet.lua`) 确保“检查库存-计算金额-扣减库存-记录日志”这一系列操作的原子性，彻底解决超卖问题。
*   **公平算法**: 采用 **二倍均值算法 (Double Average Algorithm)**，确保剩余金额的随机分配符合统计学上的公平性，既保留了随机乐趣，又避免了极端分布。
*   **多重防御体系**:
    *   **签名校验**: 防止请求篡改 (HMAC-SHA256)。
    *   **频率限制**: 基于 Redis 的滑动窗口或计数器限流，防止单用户刷接口。
    *   **简易风控**: 模拟识别高风险用户并进行拦截。
*   **异步削峰**: 将非核心路径的“入账”操作通过 SQS 异步化，提升接口响应速度。

## 📂 目录结构

```
.
├── template.yaml             # AWS SAM 基础设施即代码定义
├── DEPLOY.md                 # 英文部署文档
├── src/
│   ├── app.py                # 核心抢红包 Lambda 代码 (GrabRedPacketFunction)
│   ├── grab_red_packet.lua   # Redis Lua 原子脚本 (核心算法)
│   ├── payout_worker.py      # 异步发钱 Worker 代码 (PayoutWorkerFunction)
│   ├── init_app.py           # 初始化数据工具
│   └── requirements.txt      # Python 依赖
└── ...
```

## 🛠️ 快速开始

### 前置要求

*   AWS CLI 已配置。
*   AWS SAM CLI 已安装。
*   一个可访问的 Redis 实例 (本地 Docker 或 AWS ElastiCache)。

### 1. 本地开发与测试

如果你在本地运行 Redis (默认端口 6379):

```bash
# 启动本地 Redis
docker run -d -p 6379:6379 redis

# 初始化红包数据 (示例: ID为8888, 100个红包, 总金额100元/10000分)
redis-cli HSET red_packet:8888:0 stock 100 money 10000
```
*(注意: 代码中默认配置了 `SHARD_COUNT=10`，为了简化本地测试，你可能需要调整代码或手动设置对应分片的 Key，或者简单地将代码中的 SHARD_COUNT 改为 1)*

### 2. 部署到 AWS

```bash
# 编译构建
sam build

# 引导式部署
sam deploy --guided
```

在交互式配置中，你需要提供 Redis 的 Host 和 Port。如果使用 ElastiCache，请确保 Lambda 配置了正确的 VPC、Subnet 和 Security Group 以便访问 Redis。

### 3. 接口调用测试

部署完成后，你会获得一个 API Gateway 的 URL。

**抢红包请求:**

```bash
curl -X POST https://<API-ID>.execute-api.<REGION>.amazonaws.com/Prod/grab 
     -H "Content-Type: application/json" 
     -d '{"user_id": "user_1001", "packet_id": "8888"}'
```

**成功响应示例:**

```json
{
    "message": "Success",
    "user_id": "user_1001",
    "amount_yuan": 1.25,
    "amount_cents": 125,
    "shard": 3
}
```

## 🛡️ 安全防御演示

代码 (`src/app.py`) 中包含了一些被注释掉或简单的安全检查函数，用于演示防御思路：

*   `validate_signature`: 验证请求头中的 `X-Signature`。
*   `check_risk_control`: 模拟拒绝 `user_id` 尾号为 9 的用户。
*   `check_rate_limit`: 限制单用户每秒请求次数。

## 📝 License

MIT
# attackYuanBao
