#!/bin/bash

# Configure AgentCore with OAuth authentication
set -e

# Source the Cognito configuration
source cognito_config.env

echo "🔧 Configuring AgentCore with OAuth authentication..."
echo "Pool ID: $POOL_ID"
echo "Client ID: $CLIENT_ID"
echo "Discovery URL: $DISCOVERY_URL"

# Create OAuth authorizer configuration JSON - use allowedClients instead of allowedAudience
OAUTH_CONFIG=$(cat << EOF
{
  "customJWTAuthorizer": {
    "discoveryUrl": "$DISCOVERY_URL",
    "allowedClients": ["$CLIENT_ID"]
  }
}
EOF
)

echo "📝 OAuth Configuration:"
echo "$OAUTH_CONFIG"

# Configure AgentCore with OAuth
echo "🔄 Running agentcore configure with OAuth..."
agentcore configure \
  -e agentcore_mcp_server.py \
  --protocol MCP \
  --authorizer-config "$OAUTH_CONFIG" \
  --non-interactive

echo "✅ AgentCore configured with OAuth authentication"
echo ""
echo "📋 Next steps:"
echo "1. Deploy: agentcore launch --auto-update-on-conflict"
echo "2. Test: BEARER_TOKEN=\$BEARER_TOKEN python test_agentcore_mcp_client.py"