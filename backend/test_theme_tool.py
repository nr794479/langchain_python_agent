"""
Test script for the theme tool.
Run this to verify theme tool works correctly.
"""
import asyncio
import sys
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

from app.agents.hybrid_agent import HybridAgent


async def test_theme_tool():
    """Test theme tool with various queries"""
    
    print("\n" + "=" * 80)
    print("🧪 TESTING THEME TOOL")
    print("=" * 80)
    
    agent = HybridAgent()
    
    test_queries = [
        "Switch to dark mode",
        "Enable light theme",
        "Change to blue theme",
        "I want purple mode",
        "Make it dark please",
        "Switch back to light"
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
                print(f"\n🎨 Theme Details:")
                tool_resp = result['tool_response']
                if 'theme' in tool_resp:
                    print(f"    Theme: {tool_resp['theme']}")
                    print(f"    Action: {tool_resp.get('action', 'N/A')}")
                    print(f"    Original Request: {tool_resp.get('original_request', 'N/A')}")
            
            # Verify correct tool selection
            if result['tool_selected'] == 'theme':
                print(f"\n✅ SUCCESS - Theme tool correctly selected!")
            else:
                print(f"\n⚠️  Different tool selected: {result['tool_selected']}")
            
        except Exception as e:
            print(f"\n❌ ERROR: {str(e)}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 80)
    print("✅ THEME TOOL TEST COMPLETED")
    print("=" * 80)
    print("\n💡 Now test in frontend:")
    print("   1. Start backend: python main.py")
    print("   2. Start frontend: npm run dev")
    print("   3. Type: 'Switch to dark mode'")
    print("   4. Watch the theme change! 🎨")


if __name__ == "__main__":
    print("\n🚀 Starting theme tool test...")
    print("📝 This will test if the agent correctly handles theme changes\n")
    
    asyncio.run(test_theme_tool())
