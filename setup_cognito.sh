#!/bin/bash

# Setup Cognito User Pool for MCP Server OAuth Authentication
# Based on AWS AgentCore documentation

set -e

# Configuration
export REGION=${REGION:-us-west-2}
export USERNAME=${USERNAME:-testuser}
export PASSWORD=${PASSWORD:-MyPassword123!}

echo "🔧 Setting up Cognito User Pool for OAuth authentication..."
echo "Region: $REGION"
echo "Username: $USERNAME"

# Create User Pool and capture Pool ID directly
echo "📝 Creating Cognito User Pool..."
export POOL_ID=$(aws cognito-idp create-user-pool \
  --pool-name "CostExplorerMCPUserPool" \
  --policies '{"PasswordPolicy":{"MinimumLength":8}}' \
  --region $REGION | jq -r '.UserPool.Id')

echo "✅ User Pool created: $POOL_ID"

# Create App Client and capture Client ID directly
echo "📝 Creating App Client..."
export CLIENT_ID=$(aws cognito-idp create-user-pool-client \
  --user-pool-id $POOL_ID \
  --client-name "CostExplorerMCPClient" \
  --no-generate-secret \
  --explicit-auth-flows "ALLOW_USER_PASSWORD_AUTH" "ALLOW_REFRESH_TOKEN_AUTH" \
  --region $REGION | jq -r '.UserPoolClient.ClientId')

echo "✅ App Client created: $CLIENT_ID"

# Create User
echo "📝 Creating test user..."
aws cognito-idp admin-create-user \
  --user-pool-id $POOL_ID \
  --username $USERNAME \
  --region $REGION \
  --message-action SUPPRESS > /dev/null

echo "✅ User created: $USERNAME"

# Set Permanent Password
echo "📝 Setting permanent password..."
aws cognito-idp admin-set-user-password \
  --user-pool-id $POOL_ID \
  --username $USERNAME \
  --password $PASSWORD \
  --region $REGION \
  --permanent > /dev/null

echo "✅ Password set for user"

# Authenticate User and capture Access Token
echo "📝 Authenticating user and getting access token..."
export BEARER_TOKEN=$(aws cognito-idp initiate-auth \
  --client-id "$CLIENT_ID" \
  --auth-flow USER_PASSWORD_AUTH \
  --auth-parameters USERNAME=$USERNAME,PASSWORD=$PASSWORD \
  --region $REGION | jq -r '.AuthenticationResult.AccessToken')

echo "✅ Access token obtained"

# Output the required values
echo ""
echo "🎉 Cognito setup completed successfully!"
echo "================================================"
echo "Pool ID: $POOL_ID"
echo "Discovery URL: https://cognito-idp.$REGION.amazonaws.com/$POOL_ID/.well-known/openid-configuration"
echo "Client ID: $CLIENT_ID"
echo "Bearer Token: $BEARER_TOKEN"
echo ""
echo "💾 Saving configuration to cognito_config.env..."

# Save configuration to file
cat > cognito_config.env << EOF
export POOL_ID="$POOL_ID"
export CLIENT_ID="$CLIENT_ID"
export BEARER_TOKEN="$BEARER_TOKEN"
export REGION="$REGION"
export USERNAME="$USERNAME"
export DISCOVERY_URL="https://cognito-idp.$REGION.amazonaws.com/$POOL_ID/.well-known/openid-configuration"
EOF

echo "✅ Configuration saved to cognito_config.env"
echo ""
echo "📋 Next steps:"
echo "1. Source the configuration: source cognito_config.env"
echo "2. Configure AgentCore with OAuth: agentcore configure --authorizer-config '{...}'"
echo "3. Deploy with OAuth: agentcore launch"
echo "4. Test with Bearer token: BEARER_TOKEN=\$BEARER_TOKEN python test_agentcore_mcp_client.py"