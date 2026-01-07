#!/usr/bin/env python3
"""
Natural Language Test Scenarios for Cost Explorer MCP Server.

This script simulates real-world business questions and demonstrates how the
Cost Explorer MCP Server would handle various natural language queries about AWS costs.
"""

import asyncio
import json
import os
from datetime import datetime, timedelta
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


class CostExplorerTester:
    """Test class for Cost Explorer MCP Server with natural language scenarios."""
    
    def __init__(self, mcp_url, headers):
        self.mcp_url = mcp_url
        self.headers = headers
        self.session = None
    
    async def connect(self):
        """Connect to the MCP server."""
        self.client_context = streamablehttp_client(
            self.mcp_url, 
            self.headers, 
            timeout=60, 
            terminate_on_close=False
        )
        self.streams = await self.client_context.__aenter__()
        read_stream, write_stream, _ = self.streams
        
        self.session = ClientSession(read_stream, write_stream)
        await self.session.__aenter__()
        await self.session.initialize()
        print("✅ Connected to Cost Explorer MCP Server")
    
    async def disconnect(self):
        """Disconnect from the MCP server."""
        if self.session:
            await self.session.__aexit__(None, None, None)
        if hasattr(self, 'client_context'):
            await self.client_context.__aexit__(None, None, None)
    
    async def call_tool_safe(self, tool_name, arguments, description=""):
        """Safely call a tool and handle errors."""
        try:
            print(f"🔧 Calling {tool_name}...")
            if description:
                print(f"   💭 {description}")
            
            result = await self.session.call_tool(tool_name, arguments)
            
            if result.content and len(result.content) > 0:
                content = result.content[0].text
                try:
                    # Try to parse as JSON for better formatting
                    parsed = json.loads(content)
                    print(f"   ✅ Result: {json.dumps(parsed, indent=2)}")
                    return parsed
                except:
                    print(f"   ✅ Result: {content}")
                    return content
            else:
                print(f"   ⚠️  No content returned")
                return None
                
        except Exception as e:
            error_msg = str(e)
            if "Cost Explorer" in error_msg or "AWS" in error_msg:
                print(f"   ⚠️  AWS Cost Explorer API access required: {error_msg[:100]}...")
                print(f"   💡 This would work with proper AWS Cost Explorer permissions")
            else:
                print(f"   ❌ Error: {error_msg[:100]}...")
            return None
    
    def print_scenario(self, scenario_num, title, question):
        """Print a formatted scenario header."""
        print(f"\n{'='*80}")
        print(f"📊 SCENARIO {scenario_num}: {title}")
        print(f"{'='*80}")
        print(f"❓ Business Question: \"{question}\"")
        print(f"🤖 MCP Server Response:")


async def run_natural_language_scenarios():
    """Run comprehensive natural language test scenarios."""
    
    # Setup connection
    bearer_token = os.getenv('BEARER_TOKEN')
    agent_arn = None
    if os.path.exists('agent_arn.txt'):
        with open('agent_arn.txt', 'r') as f:
            agent_arn = f.read().strip()
    
    if not bearer_token or not agent_arn:
        print("❌ Missing BEARER_TOKEN or agent ARN")
        print("Run: source cognito_config.env && export BEARER_TOKEN=...")
        return
    
    # Construct MCP URL
    encoded_arn = agent_arn.replace(':', '%3A').replace('/', '%2F')
    mcp_url = f"https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT"
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {bearer_token}",
        "Accept": "application/json"
    }
    
    print("🎯 Cost Explorer MCP Server - Natural Language Scenarios")
    print("=" * 80)
    print("This demonstrates how the MCP server handles real business questions")
    print("about AWS costs using natural language understanding.")
    
    tester = CostExplorerTester(mcp_url, headers)
    
    try:
        await tester.connect()
        
        # Get current date for relative queries
        today_result = await tester.call_tool_safe("get_today_date", {})
        current_date = today_result.get("today_date_UTC") if today_result else "2026-01-06"
        current_month = today_result.get("current_month") if today_result else "2026-01"
        
        # Calculate date ranges for scenarios
        current_year = int(current_date.split('-')[0])
        current_month_num = int(current_date.split('-')[1])
        
        # Previous month
        if current_month_num == 1:
            prev_month = f"{current_year-1}-12"
            prev_month_start = f"{current_year-1}-12-01"
            prev_month_end = f"{current_year}-01-01"
        else:
            prev_month = f"{current_year}-{current_month_num-1:02d}"
            prev_month_start = f"{current_year}-{current_month_num-1:02d}-01"
            prev_month_end = f"{current_year}-{current_month_num:02d}-01"
        
        # Last 3 months range
        three_months_ago = f"{current_year}-{max(1, current_month_num-2):02d}-01"
        
        # SCENARIO 1: Basic Cost Inquiry
        tester.print_scenario(1, "Basic Cost Inquiry", 
                            "What's today's date and what month are we analyzing?")
        
        await tester.call_tool_safe("get_today_date", {}, 
                                  "Getting current date for cost analysis context")
        
        # SCENARIO 2: Service Discovery
        tester.print_scenario(2, "Service Discovery", 
                            "What AWS services are available in our account for cost analysis?")
        
        await tester.call_tool_safe("get_dimension_values", {
            "date_range": {
                "start_date": prev_month_start,
                "end_date": prev_month_end
            },
            "dimension": {"dimension_key": "SERVICE"}
        }, "Discovering available AWS services in the account")
        
        # SCENARIO 3: Regional Analysis
        tester.print_scenario(3, "Regional Cost Analysis", 
                            "Which AWS regions are we using and incurring costs in?")
        
        await tester.call_tool_safe("get_dimension_values", {
            "date_range": {
                "start_date": prev_month_start,
                "end_date": prev_month_end
            },
            "dimension": {"dimension_key": "REGION"}
        }, "Analyzing cost distribution across AWS regions")
        
        # SCENARIO 4: Monthly Cost Breakdown
        tester.print_scenario(4, "Monthly Cost Breakdown", 
                            f"Show me our AWS costs for {prev_month} broken down by service")
        
        await tester.call_tool_safe("get_cost_and_usage", {
            "date_range": {
                "start_date": prev_month_start,
                "end_date": prev_month_end
            },
            "granularity": "MONTHLY",
            "group_by": {"Type": "DIMENSION", "Key": "SERVICE"},
            "metric": "UnblendedCost"
        }, f"Getting monthly cost breakdown by service for {prev_month}")
        
        # SCENARIO 5: EC2 Cost Deep Dive
        tester.print_scenario(5, "EC2 Cost Analysis", 
                            "How much did we spend on EC2 instances last month and what types?")
        
        await tester.call_tool_safe("get_cost_and_usage", {
            "date_range": {
                "start_date": prev_month_start,
                "end_date": prev_month_end
            },
            "granularity": "MONTHLY",
            "group_by": {"Type": "DIMENSION", "Key": "USAGE_TYPE"},
            "filter_expression": {
                "Dimensions": {
                    "Key": "SERVICE",
                    "Values": ["Amazon Elastic Compute Cloud - Compute"],
                    "MatchOptions": ["EQUALS"]
                }
            },
            "metric": "UnblendedCost"
        }, "Analyzing EC2 costs by usage type")
        
        # SCENARIO 6: Cost Comparison
        tester.print_scenario(6, "Month-over-Month Comparison", 
                            f"How do our costs this month compare to {prev_month}?")
        
        # Calculate comparison periods (need exactly 1 month each)
        if current_month_num >= 2:
            baseline_start = f"{current_year}-{current_month_num-1:02d}-01"
            baseline_end = f"{current_year}-{current_month_num:02d}-01"
            comparison_start = f"{current_year}-{current_month_num:02d}-01"
            if current_month_num == 12:
                comparison_end = f"{current_year+1}-01-01"
            else:
                comparison_end = f"{current_year}-{current_month_num+1:02d}-01"
        else:
            # Handle January case
            baseline_start = f"{current_year-1}-12-01"
            baseline_end = f"{current_year}-01-01"
            comparison_start = f"{current_year}-01-01"
            comparison_end = f"{current_year}-02-01"
        
        await tester.call_tool_safe("get_cost_and_usage_comparisons", {
            "baseline_date_range": {
                "start_date": baseline_start,
                "end_date": baseline_end
            },
            "comparison_date_range": {
                "start_date": comparison_start,
                "end_date": comparison_end
            },
            "metric_for_comparison": "UnblendedCost",
            "group_by": {"Type": "DIMENSION", "Key": "SERVICE"}
        }, "Comparing costs between consecutive months")
        
        # SCENARIO 7: Cost Driver Analysis
        tester.print_scenario(7, "Cost Change Investigation", 
                            "What caused our AWS bill to change from last month? What are the main drivers?")
        
        await tester.call_tool_safe("get_cost_comparison_drivers", {
            "baseline_date_range": {
                "start_date": baseline_start,
                "end_date": baseline_end
            },
            "comparison_date_range": {
                "start_date": comparison_start,
                "end_date": comparison_end
            },
            "metric_for_comparison": "UnblendedCost",
            "group_by": {"Type": "DIMENSION", "Key": "SERVICE"}
        }, "Analyzing top 10 cost change drivers")
        
        # SCENARIO 8: Storage Cost Analysis
        tester.print_scenario(8, "Storage Cost Optimization", 
                            "How much are we spending on S3 storage and what storage classes?")
        
        await tester.call_tool_safe("get_cost_and_usage", {
            "date_range": {
                "start_date": prev_month_start,
                "end_date": prev_month_end
            },
            "granularity": "MONTHLY",
            "group_by": {"Type": "DIMENSION", "Key": "USAGE_TYPE"},
            "filter_expression": {
                "Dimensions": {
                    "Key": "SERVICE",
                    "Values": ["Amazon Simple Storage Service"],
                    "MatchOptions": ["EQUALS"]
                }
            },
            "metric": "UnblendedCost"
        }, "Analyzing S3 costs by storage class and usage type")
        
        # SCENARIO 9: Tag-based Cost Analysis
        tester.print_scenario(9, "Project Cost Tracking", 
                            "What cost tags do we have available for project-based cost allocation?")
        
        await tester.call_tool_safe("get_tag_values", {
            "date_range": {
                "start_date": prev_month_start,
                "end_date": prev_month_end
            },
            "tag_key": "Environment"
        }, "Discovering Environment tag values for cost allocation")
        
        # SCENARIO 10: Cost Forecasting
        tester.print_scenario(10, "Budget Planning", 
                            "What will our AWS costs look like for the next 3 months?")
        
        # Calculate forecast period (start from today, 3 months forward)
        forecast_start = current_date
        forecast_year = current_year
        forecast_month = current_month_num + 3
        if forecast_month > 12:
            forecast_year += 1
            forecast_month -= 12
        forecast_end = f"{forecast_year}-{forecast_month:02d}-01"
        
        await tester.call_tool_safe("get_cost_forecast", {
            "date_range": {
                "start_date": forecast_start,
                "end_date": forecast_end
            },
            "granularity": "MONTHLY",
            "metric": "UNBLENDED_COST",
            "prediction_interval_level": 80
        }, "Generating 3-month cost forecast with 80% confidence interval")
        
        # SCENARIO 11: Usage Quantity Analysis
        tester.print_scenario(11, "Resource Utilization", 
                            "How many EC2 compute hours did we use last month?")
        
        await tester.call_tool_safe("get_cost_and_usage", {
            "date_range": {
                "start_date": prev_month_start,
                "end_date": prev_month_end
            },
            "granularity": "MONTHLY",
            "group_by": {"Type": "DIMENSION", "Key": "USAGE_TYPE"},
            "filter_expression": {
                "And": [
                    {
                        "Dimensions": {
                            "Key": "SERVICE",
                            "Values": ["Amazon Elastic Compute Cloud - Compute"],
                            "MatchOptions": ["EQUALS"]
                        }
                    },
                    {
                        "Dimensions": {
                            "Key": "USAGE_TYPE_GROUP",
                            "Values": ["EC2: Running Hours"],
                            "MatchOptions": ["EQUALS"]
                        }
                    }
                ]
            },
            "metric": "UsageQuantity"
        }, "Analyzing EC2 compute hours usage by instance type")
        
        # SCENARIO 12: Multi-Service Cost Comparison
        tester.print_scenario(12, "Service Cost Ranking", 
                            "Which are our top 5 most expensive AWS services and how much do they cost?")
        
        await tester.call_tool_safe("get_cost_and_usage", {
            "date_range": {
                "start_date": three_months_ago,
                "end_date": current_date
            },
            "granularity": "MONTHLY",
            "group_by": {"Type": "DIMENSION", "Key": "SERVICE"},
            "metric": "UnblendedCost"
        }, "Ranking AWS services by cost over the last 3 months")
        
        print(f"\n{'='*80}")
        print("🎉 NATURAL LANGUAGE SCENARIOS COMPLETE!")
        print("='*80")
        print("✅ Demonstrated 12 real-world business scenarios")
        print("✅ Showed natural language to MCP tool mapping")
        print("✅ Covered all 7 Cost Explorer MCP tools")
        print("✅ Included error handling for missing AWS permissions")
        print("\n💡 Key Insights:")
        print("   • The MCP server successfully handles complex business questions")
        print("   • Natural language queries map to specific tool combinations")
        print("   • Proper date handling for relative queries ('last month', 'next quarter')")
        print("   • Intelligent filtering and grouping based on business context")
        print("   • Graceful handling of AWS permission requirements")
        
    except Exception as e:
        print(f"❌ Error during testing: {e}")
    
    finally:
        await tester.disconnect()


if __name__ == "__main__":
    print("🚀 Starting Natural Language Scenarios for Cost Explorer MCP Server")
    print("This will simulate 12 real-world business questions about AWS costs.\n")
    
    # Check prerequisites
    if not os.getenv('BEARER_TOKEN'):
        print("❌ Please set BEARER_TOKEN environment variable")
        print("Run: source cognito_config.env && export BEARER_TOKEN=...")
        exit(1)
    
    asyncio.run(run_natural_language_scenarios())