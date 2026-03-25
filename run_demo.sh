#!/bin/bash
set -e
source /root/repo/.venv/bin/activate

echo "=== SNIPPET 1: Gemini Basic Call ==="
python snippet1_gemini.py 2>&1 || echo "FAILED (expected - GEMINI_API_KEY not set)"

echo ""
echo "=== SNIPPET 2: Claude Basic Call ==="
python snippet2_claude.py 2>&1 || echo "FAILED"

echo ""
echo "=== SNIPPET 3: HuggingFace Basic Call ==="
python snippet3_hf.py 2>&1 || echo "FAILED (expected - HF_TOKEN not set)"

echo ""
echo "=== SNIPPET 4: Cohere Basic Call ==="
python snippet4_cohere.py 2>&1 || echo "FAILED (expected - COHERE_API_KEY not set)"

echo ""
echo "=== SNIPPET 5: Groq Basic Call ==="
python snippet5_groq.py 2>&1 || echo "FAILED (expected - GROQ_API_KEY not set)"

echo ""
echo "=== SNIPPET 6: OpenRouter Basic Call ==="
python snippet6_openrouter.py 2>&1 || echo "FAILED (expected - OPENROUTER_API_KEY not set)"

echo ""
echo "=== SNIPPET 7: Full Benchmark (Weave) ==="
python snippet7_benchmark_fixed.py 2>&1 || echo "FAILED"

echo ""
echo "=== ALL DONE ==="
