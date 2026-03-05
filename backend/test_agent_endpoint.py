"""
Test the /agent/chat endpoint to verify it's working correctly.
This simulates what the frontend will do.
"""
import requests
import json

API_URL = "http://localhost:8000"

def test_agent_endpoint():
    """Test the agent endpoint with different query types"""
    
    print("\n" + "=" * 80)
    print("🧪 TESTING /agent/chat ENDPOINT")
    print("=" * 80)
    print("\n⚠️  Make sure the server is running: python main.py\n")
    
    test_cases = [
        {
            "name": "Weather Query",
            "query": "What is the weather in New York?",
            "expected_tool": "weather"
        },
        {
            "name": "Web Search Query",
            "query": "What's the latest news on SpaceX?",
            "expected_tool": "web_search"
        },
        {
            "name": "General Knowledge Query",
            "query": "What is machine learning?",
            "expected_tool": None  # Direct answer
        },
        {
            "name": "Document Query",
            "query": "Find documents about contracts",
            "expected_tool": "RAG"
        }
    ]
    
    for i, test in enumerate(test_cases, 1):
        print(f"\n{'=' * 80}")
        print(f"TEST {i}: {test['name']}")
        print(f"Query: {test['query']}")
        print(f"Expected Tool: {test['expected_tool'] or 'none (direct answer)'}")
        print("-" * 80)
        
        try:
            # Make API request (note: /api prefix is required)
            response = requests.post(
                f"{API_URL}/api/agent/chat",
                json={
                    "user_id": "test_user",
                    "query": test['query']
                },
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                
                print(f"✅ Status: {response.status_code}")
                print(f"🔧 Tool Selected: {data.get('tool_selected', 'none')}")
                print(f"📝 Final Answer (first 200 chars):")
                print(f"   {data.get('final_answer', '')[:200]}...")
                
                # Check if correct tool was selected
                if data.get('tool_selected') == test['expected_tool']:
                    print(f"\n✅ PASS - Correct tool selected!")
                else:
                    print(f"\n⚠️  Different tool selected (got: {data.get('tool_selected')}, expected: {test['expected_tool']})")
                
                # Display tool response details
                if data.get('tool_response'):
                    print(f"\n📦 Tool Response:")
                    tool_resp = data['tool_response']
                    
                    if data['tool_selected'] == 'weather':
                        print(f"   Location: {tool_resp.get('location', 'N/A')}")
                        print(f"   Temperature: {tool_resp.get('temperature_c', 'N/A')}°C")
                        print(f"   Conditions: {tool_resp.get('conditions', 'N/A')}")
                    
                    elif data['tool_selected'] == 'web_search':
                        results = tool_resp.get('results', [])
                        print(f"   Results: {len(results)} found")
                        if results:
                            print(f"   First result: {results[0].get('title', 'N/A')}")
                    
                    elif data['tool_selected'] == 'RAG':
                        print(f"   Answer length: {len(tool_resp.get('answer', ''))} chars")
                        print(f"   Sources: {len(tool_resp.get('sources', []))}")
                
                # Show decision logs
                if data.get('logs', {}).get('parsed_action'):
                    print(f"\n🔍 Decision Details:")
                    action = data['logs']['parsed_action']
                    print(f"   Reasoning: {action.get('reasoning', 'N/A')}")
                
            else:
                print(f"❌ Error: Status code {response.status_code}")
                print(f"Response: {response.text}")
                
        except requests.exceptions.ConnectionError:
            print("❌ ERROR: Cannot connect to server.")
            print("   Make sure the server is running: python main.py")
            break
        except requests.exceptions.Timeout:
            print("❌ ERROR: Request timed out (>30s)")
        except Exception as e:
            print(f"❌ ERROR: {str(e)}")
    
    print("\n" + "=" * 80)
    print("✅ ENDPOINT TESTING COMPLETED")
    print("=" * 80)
    print("\n💡 TIP: Check the server console for detailed logs with emojis!")
    print("📖 Read AGENT_RUNBOOK.md for more information\n")


if __name__ == "__main__":
    test_agent_endpoint()
