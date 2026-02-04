#!/bin/bash
set -e

# Configuration
REGION="ap-east-1"
PROJECT_NAME="yuanbao-red-packet"
# Use EXISTING Resources
VPC_ID="vpc-01f5ea347f7d6c6b0"
SUBNET_ID="subnet-0a8f68bdfa5d90d8d"
SG_ID="sg-0f73a929625bd4530"

echo "--- Starting AWS ElastiCache Setup in ${REGION} (Using Existing VPC) ---"

# Check dependencies
if ! command -v jq &> /dev/null;
then
    echo "Error: 'jq' is not installed."
    exit 1
fi

echo "Using Existing VPC: $VPC_ID"
echo "Using Existing Subnet: $SUBNET_ID"
echo "Using Existing SG: $SG_ID"

# 4. Create ElastiCache Subnet Group
echo "Creating ElastiCache Subnet Group..."
SUBNET_GROUP_NAME="$PROJECT_NAME-subnet-group"
if aws elasticache describe-cache-subnet-groups --cache-subnet-group-name $SUBNET_GROUP_NAME --region $REGION >/dev/null 2>&1;
then
    echo " -> Subnet Group $SUBNET_GROUP_NAME already exists."
else
    aws elasticache create-cache-subnet-group \
        --cache-subnet-group-name $SUBNET_GROUP_NAME \
        --cache-subnet-group-description "Subnet group for Yuanbao Redis" \
        --subnet-ids $SUBNET_ID \
        --region $REGION >/dev/null
    echo " -> Subnet Group Created: $SUBNET_GROUP_NAME"
fi

# 5. Create Cache Cluster
CLUSTER_ID="$PROJECT_NAME-cluster"
echo "Creating ElastiCache Cluster..."

if aws elasticache describe-cache-clusters --cache-cluster-id $CLUSTER_ID --region $REGION >/dev/null 2>&1;
then
    echo " -> Cache Cluster $CLUSTER_ID already exists."
else
    aws elasticache create-cache-cluster \
        --cache-cluster-id $CLUSTER_ID \
        --engine redis \
        --cache-node-type cache.t3.micro \
        --num-cache-nodes 1 \
        --cache-subnet-group-name $SUBNET_GROUP_NAME \
        --security-group-ids $SG_ID \
        --region $REGION >/dev/null
    echo " -> Cache Cluster Creation Initiated..."
fi

# 6. Wait for Available
echo "Waiting for Redis to become available (polling every 30s)..."
aws elasticache wait cache-cluster-available --cache-cluster-id $CLUSTER_ID --region $REGION
echo " -> Redis is active!"

# 7. Get Endpoint
ENDPOINT=$(aws elasticache describe-cache-clusters --cache-cluster-id $CLUSTER_ID --show-cache-node-info --region $REGION | jq -r '.CacheClusters[0].CacheNodes[0].Endpoint.Address')
PORT=$(aws elasticache describe-cache-clusters --cache-cluster-id $CLUSTER_ID --show-cache-node-info --region $REGION | jq -r '.CacheClusters[0].CacheNodes[0].Endpoint.Port')

echo ""
echo "=========================================="
echo "       INFRASTRUCTURE SETUP COMPLETE      "
echo "=========================================="
echo "Redis Endpoint:   $ENDPOINT"
echo "Redis Port:       $PORT"
echo "=========================================="