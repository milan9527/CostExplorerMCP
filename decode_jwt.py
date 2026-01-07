#!/usr/bin/env python3
"""
Decode JWT token to see the audience claim.
"""

import base64
import json
import os


def decode_jwt_payload(token):
    """Decode JWT payload without verification."""
    try:
        # Split the token
        parts = token.split('.')
        if len(parts) != 3:
            return None
        
        # Decode the payload (second part)
        payload = parts[1]
        
        # Add padding if needed
        padding = 4 - len(payload) % 4
        if padding != 4:
            payload += '=' * padding
        
        # Decode base64
        decoded = base64.urlsafe_b64decode(payload)
        return json.loads(decoded)
    except Exception as e:
        print(f"Error decoding JWT: {e}")
        return None


def main():
    bearer_token = os.getenv('BEARER_TOKEN')
    if not bearer_token:
        print("❌ No BEARER_TOKEN environment variable")
        return
    
    payload = decode_jwt_payload(bearer_token)
    if payload:
        print("🔍 JWT Token Payload:")
        print(json.dumps(payload, indent=2))
        
        if 'aud' in payload:
            print(f"\n🎯 Audience (aud) claim: {payload['aud']}")
        else:
            print("\n⚠️  No 'aud' claim found in token")
            
        if 'client_id' in payload:
            print(f"🔑 Client ID claim: {payload['client_id']}")
    else:
        print("❌ Failed to decode JWT token")


if __name__ == "__main__":
    main()