"""
Test script for the signature tool.
Run this to verify signature tool works correctly.
"""
import asyncio
import sys
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

from app.agents.hybrid_agent import HybridAgent


async def test_signature_tool():
    """Test signature tool with various queries"""
    
    print("\n" + "=" * 80)
    print("🧪 TESTING SIGNATURE TOOL")
    print("=" * 80)
    
    agent = HybridAgent()
    
    test_queries = [
        "Sign this document as John Smith",
        "I want to sign the contract as Sarah Johnson",
        "Add my signature as Michael Chen to this agreement",
        "Please sign as Dr. Emily Davis"
    ]
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n{'=' * 80}")
        print(f"TEST {i}: {query}")
        print("=" * 80)
        
        try:
            result = await agent.run(query=query, user_id="test_user")
            
            print(f"\n📊 RESULT:")
            print(f"  Status: {result['status']}")
            print(f"  Tool Selected: {result['tool_selected']}")
            print(f"  Final Answer: {result['final_answer'][:200]}...")
            
            if result.get('tool_response'):
                print(f"\n✍️  Signature Details:")
                tool_resp = result['tool_response']
                if 'name' in tool_resp:
                    print(f"    Name: {tool_resp['name']}")
                    print(f"    Date: {tool_resp.get('date', 'N/A')}")
                    print(f"    Time: {tool_resp.get('time', 'N/A')}")
                    print(f"    Document: {tool_resp.get('document', 'N/A')}")
                    print(f"    Signature ID: {tool_resp.get('signature_id', 'N/A')}")
            
            # Verify correct tool selection
            if result['tool_selected'] == 'signature':
                print(f"\n✅ SUCCESS - Signature tool correctly selected!")
            else:
                print(f"\n⚠️  Different tool selected: {result['tool_selected']}")
            
        except Exception as e:
            print(f"\n❌ ERROR: {str(e)}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 80)
    print("✅ SIGNATURE TOOL TEST COMPLETED")
    print("=" * 80)


if __name__ == "__main__":
    print("\n🚀 Starting signature tool test...")
    print("📝 This will test if the agent correctly creates digital signatures\n")
    
    asyncio.run(test_signature_tool())
