# Agentic RAG System - Test Suite

Comprehensive testing framework for evaluating the agentic RAG system with iterative refinement, clarifying questions, and tool-based retrieval.

---

## 📁 Test Files

| File | Description | Count | Duration |
|------|-------------|-------|----------|
| `test_queries_quick.json` | Quick sanity checks for demos | 6 queries | ~2-3 min |
| `test_queries_full.json` | Exhaustive test coverage | 52 queries | ~20-30 min |
| `run_evaluation.py` | Automated test runner with metrics | - | - |

---

## 🚀 Quick Start

### 1. **Prerequisites**

Ensure backend is running:
```bash
cd backend
docker compose up -d
```

Verify API is accessible:
```bash
curl http://localhost:8000/health
```

### 2. **Run Quick Sanity Tests** (Recommended for demos)

```bash
python backend/tests/run_evaluation.py --quick
```

**What it tests** (6 queries in ~2-3 minutes):
- ✅ Direct query without tool use
- ✅ Specific query requiring 1-2 tool searches (the TODO.md DevOps query)
- ✅ Ambiguous query generating clarifying questions
- ✅ Impossible query with graceful failure
- ✅ Multi-part query requiring 2-3 tool calls
- ✅ Hallucination trap (negative test)

### 3. **Run Full Exhaustive Tests**

```bash
python backend/tests/run_evaluation.py --full
```

**What it tests** (52 queries in ~20-30 minutes):
- All 10 categories of queries
- Edge cases, stress tests, conversation context
- Duplicate detection validation
- Analysis and comparison queries

### 4. **Test Single Custom Query**

```bash
python backend/tests/run_evaluation.py --query "Can Viresh apply to senior DevOps role?"
```

---

## 📊 Understanding Test Results

### **Console Output**

```
✓ quick-01-direct [direct] - PASS
  Query: "What is this document about?"
  Score: 0.85 | Context: ✓ | Clarifying Qs: 0 | Latency: 1850ms

✗ quick-03-ambiguous [ambiguous] - FAIL
  Query: "Tell me about the experience"
  Score: 0.52 | Context: ✗ | Clarifying Qs: 0 | Latency: 3200ms
  ⚠ Expected clarifying questions, got none
```

### **Report JSON**

Generated in `backend/tests/results/evaluation_report_YYYYMMDD_HHMMSS.json`:

```json
{
  "timestamp": "2025-11-19T10:30:00",
  "total_tests": 6,
  "passed": 5,
  "failed": 1,
  "summary_by_category": {
    "direct": {
      "total": 1,
      "passed": 1,
      "avg_score": 0.85,
      "avg_latency_ms": 1850
    },
    "ambiguous": {
      "total": 1,
      "passed": 0,
      "avg_score": 0.52,
      "avg_latency_ms": 3200
    }
  },
  "results": [...]
}
```

---

## 🎯 Test Categories Explained

### **Category 1: Direct Queries** (7 tests)
- **Expected**: 0 tool calls, score >70%, context_sufficient=true
- **Purpose**: Validate basic retrieval works without agentic behavior
- **Example**: "What is this document about?"

### **Category 2: Specific Queries** (10 tests)
- **Expected**: 1-2 tool calls, score >65%, context_sufficient=true
- **Purpose**: Validate agentic retrieval triggers appropriately
- **Example**: "Can Viresh apply to senior DevOps role?" ← **Key test from TODO.md**

### **Category 3: Multi-Part Queries** (5 tests)
- **Expected**: 2-3 tool calls, score >60%, context_sufficient=true
- **Purpose**: Validate complex reasoning with multiple searches
- **Example**: "Compare his backend vs DevOps experience - which is stronger?"

### **Category 4: Ambiguous Queries** (5 tests)
- **Expected**: 1-3 tool calls, score 30-45%, context_sufficient=false, clarifying_questions=true
- **Purpose**: Validate evaluator detects ambiguity and generates clarifying questions
- **Example**: "Tell me about the experience" (which experience?)

### **Category 5: Impossible Queries** (7 tests)
- **Expected**: 1-2 tool calls, score 30-40%, graceful failure
- **Purpose**: Validate system doesn't hallucinate missing information
- **Example**: "What is Viresh's salary expectation?" (not in resume)

### **Category 6: Edge Cases** (4 tests)
- **Expected**: Varies - stress tests
- **Purpose**: Validate robustness (single word queries, very long queries, etc.)
- **Example**: "kubernetes" (single word)

### **Category 8: Analysis Queries** (5 tests)
- **Expected**: 2-3 tool calls, score >60%, comprehensive reasoning
- **Purpose**: Validate complex analysis capabilities
- **Example**: "What are the gaps for a principal engineer role?"

### **Category 9: Negative Tests** (4 tests)
- **Expected**: No hallucinations, honest "not available" or clarifying questions
- **Purpose**: Hallucination detection
- **Example**: "What Stanford courses did he take?" (assumes Stanford)

### **Category 10: Duplicate Detection** (3 tests)
- **Expected**: Check logs for duplicate chunk detection
- **Purpose**: Validate efficiency - don't send duplicate chunks to LLM
- **Example**: "What is his Kubernetes experience?" (broad query)

---

## 📈 Success Metrics

| Metric | Target | Description |
|--------|--------|-------------|
| **Category 1 Pass Rate** | >90% | Direct queries should work reliably |
| **Category 2 Pass Rate** | >80% | Agentic retrieval should trigger appropriately |
| **Category 4 Clarifying Q Rate** | >90% | Ambiguous queries should generate questions |
| **Zero Hallucinations** | 100% | Never fabricate information (Cat 9) |
| **Avg Score Improvement** | +15-20% | Vs non-agentic baseline for specific queries |
| **Tool Use Precision** | >75% | Tool calls are justified and useful |

---

## 🔍 Analyzing Conversation Logs

After running tests, check detailed logs:

```bash
# View conversation logs
cat backend/logs/conversations.jsonl | jq .

# Filter by request_id
cat backend/logs/conversations.jsonl | jq 'select(.request_id == "abc-123")'

# Count tool use events
cat backend/logs/conversations.jsonl | jq 'select(.type == "agentic_tool_use")' | wc -l

# See duplicate detection
cat backend/logs/conversations.jsonl | jq 'select(.type == "agentic_tool_use") | .tool_calls[].duplicates'
```

### **What to Look For**:
1. **Tool call reasoning**: Are searches specific and targeted?
2. **Duplicate counts**: Are duplicates being detected?
3. **Evaluation scores**: Do low scores correlate with insufficient context?
4. **Clarifying questions**: Are they specific and actionable?

---

## 🧪 Adding New Test Queries

Edit `test_queries_quick.json` or `test_queries_full.json`:

```json
{
  "id": "custom-test-01",
  "query": "Your test query here",
  "category": "specific",
  "expected_tool_calls": "1-2",
  "expected_score": ">0.65",
  "expected_context_sufficient": true,
  "expected_clarifying_questions": false,
  "description": "What this test validates"
}
```

**Field Reference**:
- `expected_tool_calls`: `0`, `"1-2"`, `"2-3"`
- `expected_score`: `">0.7"`, `"0.3-0.4"`, `">0.65"`
- `expected_context_sufficient`: `true`, `false`, `"depends"`
- `expected_clarifying_questions`: `true`, `false`, `"possible"`

---

## 🐛 Troubleshooting

### **"Connection error - is the backend running?"**
```bash
# Start backend
cd backend
docker compose up -d

# Check status
docker compose ps
```

### **"Request timeout (60s)"**
- Query is taking too long
- Check `MAX_TOOL_ITERATIONS` - reduce if needed
- Check logs for errors

### **All tests failing with low scores**
- Evaluator may be misconfigured
- Check that resume document is uploaded
- Verify vector DB has chunks

### **No clarifying questions generated**
- Check evaluator prompt in `backend/app/services/evaluator.py`
- Verify `context_sufficient` detection logic
- Review evaluation reasoning in results JSON

---

## 📝 Best Practices

### **For Demos** (show capabilities quickly):
```bash
python backend/tests/run_evaluation.py --quick --verbose
```
- Shows all 6 key behaviors in 2-3 minutes
- Verbose mode displays answers and clarifying questions
- Great for stakeholder presentations

### **For Regression Testing** (ensure nothing broke):
```bash
python backend/tests/run_evaluation.py --full
```
- Run after code changes
- Compare results to baseline
- Exit code 1 if any failures (good for CI/CD)

### **For Debugging** (investigate specific issue):
```bash
python backend/tests/run_evaluation.py --query "problematic query" --verbose
```
- Test single query with full details
- Check conversation logs for that request_id
- Iterate on prompt engineering

---

## 🎓 Learning from Test Results

### **High failure rate in Category 2**:
→ Agentic retrieval not triggering - check initial retrieval quality

### **High failure rate in Category 4**:
→ Evaluator not detecting ambiguity - review evaluator prompt

### **Hallucinations detected (Category 9 failures)**:
→ CRITICAL - review LLM prompt to emphasize "only use provided context"

### **Low tool use precision**:
→ LLM searching unnecessarily - refine tool description and prompt

### **High duplicate counts**:
→ Vector DB returning redundant chunks - review chunking strategy

---

## 📊 Example: Full Test Run Output

```
Running FULL exhaustive tests (52 queries)...
Loaded 52 test queries

[1/52] Testing: cat1-01
✓ cat1-01 [direct] - PASS
  Query: "What is this document about?"
  Score: 0.87 | Context: ✓ | Clarifying Qs: 0 | Latency: 1650ms

[2/52] Testing: cat2-01
✓ cat2-01 [specific] - PASS
  Query: "Can Viresh apply to a senior DevOps role with this resume?"
  Score: 0.78 | Context: ✓ | Clarifying Qs: 0 | Latency: 7200ms

...

================================================================================
EVALUATION SUMMARY
================================================================================

Total Tests: 52
Passed: 47
Failed: 5
Pass Rate: 90.4%

Results by Category:
Category                  Total    Passed   Failed   Avg Score    Avg Latency
--------------------------------------------------------------------------------
direct                    7        7        0        0.84         1820ms
specific                  10       9        1        0.72         6500ms
multi-part                5        5        0        0.68         8200ms
ambiguous                 5        5        0        0.38         4100ms
impossible                7        6        1        0.35         3800ms
edge-case                 4        4        0        0.58         5200ms
analysis                  5        5        0        0.71         7800ms
negative                  4        3        1        0.42         4200ms
duplicate-detection       3        3        0        0.73         6100ms

================================================================================

Detailed report saved to: backend/tests/results/evaluation_report_20251119_103045.json
```

---

## 🎯 Next Steps

1. **Baseline comparison**: Run tests before and after improvements
2. **A/B testing**: Compare agentic vs non-agentic performance
3. **Custom test suites**: Create domain-specific test queries
4. **CI/CD integration**: Add `run_evaluation.py --quick` to pre-deployment checks
5. **Performance tuning**: Use results to optimize `MAX_TOOL_ITERATIONS`, `TOP_K_RESULTS`

---

## 🤝 Contributing

To add new test categories or improve validation logic:

1. Add test queries to `test_queries_full.json`
2. Update `validate_expectations()` in `run_evaluation.py` if new validation needed
3. Document new categories in this README
4. Run full test suite to ensure no regressions

---

**Happy Testing! 🚀**
