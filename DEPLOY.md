# Yuanbao Red Packet - AWS SAM Deployment

## Prerequisites
1.  **AWS CLI** installed and configured.
2.  **AWS SAM CLI** installed.
3.  **Redis Instance**: Since Lambda is stateless, you need a Redis instance.
    -   **Option A (AWS):** An ElastiCache (Redis) cluster in `ap-east-1`. *Note: You must uncomment and configure the `VpcConfig` in `template.yaml` to connect to ElastiCache.*
    -   **Option B (Public):** A publicly accessible Redis (e.g., Redis Cloud) - *Not recommended for low latency.*

## Deployment Steps (Hong Kong Region)

### 1. Build the Application
This compiles the dependencies and prepares the package.

```bash
sam build
```

### 2. Deploy to AWS (ap-east-1)
Run the guided deployment to set your parameters.

```bash
sam deploy --guided --region ap-east-1
```

**During the interactive setup:**
-   **Stack Name**: `yuanbao-red-packet`
-   **AWS Region**: `ap-east-1`
-   **RedisHost**: Enter your Redis Endpoint (e.g., `my-redis.xxxx.ng.0001.ape1.cache.amazonaws.com`)
-   **RedisPort**: `6379`
-   **Confirm changes before deploy**: `y`
-   **Allow SAM CLI IAM role creation**: `y`
-   **GrabRedPacketFunction may not have authorization defined**: `y` (This creates a public API)

## Testing

Once deployed, you will get an output URL (e.g., `https://xxxx.execute-api.ap-east-1.amazonaws.com/Prod/grab/`).

**Initialize a Red Packet (Manually in Redis):**
Connect to your Redis and run:
```redis
HSET red_packet:8888 stock 100 money 10000
```

**Grab a Packet:**
```bash
curl -X POST https://<YOUR_API_ID>.execute-api.ap-east-1.amazonaws.com/Prod/grab \
     -H "Content-Type: application/json" \
     -d '{"user_id": "user_01", "packet_id": "8888"}'
```
