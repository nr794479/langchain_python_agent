#!/bin/bash
# Hybrid Agent - cURL Test Examples
# Run these commands to test the agent after starting the server with: python main.py

BASE_URL="http://localhost:8000/api"

echo "========================================="
echo "HYBRID AGENT - cURL TEST EXAMPLES"
echo "========================================="
echo ""

# Test 1: RAG Query (Document Search)
echo "Test 1: RAG Query - Document Search"
echo "-----------------------------------"
curl -X POST "$BASE_URL/agent/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "demo_user",
    "query": "Find the contract for ACME signed last June and summarize signatures"
  }' | python -m json.tool
echo ""
echo ""

# Test 2: Web Search Query
echo "Test 2: Web Search Query - Current News"
echo "----------------------------------------"
curl -X POST "$BASE_URL/agent/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "demo_user",
    "query": "What is the latest news on artificial intelligence breakthroughs?"
  }' | python -m json.tool
echo ""
echo ""

# Test 3: Weather Query
echo "Test 3: Weather Query - Current Conditions"
echo "------------------------------------------"
curl -X POST "$BASE_URL/agent/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "demo_user",
    "query": "What is the weather like in Tokyo right now?"
  }' | python -m json.tool
echo ""
echo ""

# Test 4: General Knowledge Query (No Tools)
echo "Test 4: General Knowledge - Direct LLM Answer"
echo "--------------------------------------------"
curl -X POST "$BASE_URL/agent/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "demo_user",
    "query": "Explain what machine learning is in simple terms"
  }' | python -m json.tool
echo ""
echo ""

# Test 5: Another Web Search Example
echo "Test 5: Web Search - Fed Interest Rates"
echo "---------------------------------------"
curl -X POST "$BASE_URL/agent/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "demo_user",
    "query": "What is the latest news on the Fed interest rate today?"
  }' | python -m json.tool
echo ""
echo ""

# Test 6: Another Weather Example
echo "Test 6: Weather Query - Rain Forecast"
echo "-------------------------------------"
curl -X POST "$BASE_URL/agent/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "demo_user",
    "query": "Will it rain in New Delhi tomorrow?"
  }' | python -m json.tool
echo ""
echo ""

echo "========================================="
echo "ALL TESTS COMPLETED"
echo "========================================="
echo ""
echo "Expected Tool Selections:"
echo "  Test 1: RAG"
echo "  Test 2: web_search"
echo "  Test 3: weather"
echo "  Test 4: null (direct answer)"
echo "  Test 5: web_search"
echo "  Test 6: weather"
echo ""
