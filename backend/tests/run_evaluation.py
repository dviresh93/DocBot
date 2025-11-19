#!/usr/bin/env python3
"""
Automated evaluation script for Agentic RAG system.

Usage:
    python run_evaluation.py --quick              # Run 6 quick sanity tests (~2-3 min)
    python run_evaluation.py --full               # Run all 52 exhaustive tests (~20-30 min)
    python run_evaluation.py --query "Your query" # Test single query
"""

import json
import sys
import time
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
import requests

# Configuration
API_BASE_URL = "http://localhost:8000"
RESULTS_DIR = Path(__file__).parent / "results"
RESULTS_DIR.mkdir(exist_ok=True)

class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    BOLD = '\033[1m'
    END = '\033[0m'


def load_test_queries(test_file: str) -> List[Dict[str, Any]]:
    """Load test queries from JSON file"""
    file_path = Path(__file__).parent / test_file
    with open(file_path, 'r') as f:
        return json.load(f)


def run_query(query: str, verbose: bool = False) -> Optional[Dict[str, Any]]:
    """
    Send query to the API and return response with metrics

    Returns:
        {
            "answer": str,
            "score": float,
            "context_sufficient": bool,
            "clarifying_questions": List[str] or None,
            "tool_calls_made": int,
            "attempts": int,
            "latency_ms": float,
            "total_chunks_used": int
        }
    """
    try:
        start_time = time.time()

        response = requests.post(
            f"{API_BASE_URL}/chat/query",
            json={"query": query},
            timeout=60  # 60 second timeout
        )

        latency_ms = (time.time() - start_time) * 1000

        if response.status_code != 200:
            print(f"{Colors.RED}✗ API Error: {response.status_code}{Colors.END}")
            if verbose:
                print(f"  Response: {response.text}")
            return None

        data = response.json()

        # Extract metrics
        result = {
            "answer": data.get("answer", ""),
            "score": data.get("evaluation", {}).get("score", 0),
            "reasoning": data.get("evaluation", {}).get("reasoning", ""),
            "context_sufficient": data.get("evaluation", {}).get("context_sufficient", True),
            "clarifying_questions": data.get("clarifying_questions"),
            "attempts": data.get("attempts", 1),
            "improved": data.get("improved", False),
            "total_chunks_used": len(data.get("retrieved_chunks", [])),
            "latency_ms": latency_ms,
            "request_id": data.get("request_id")
        }

        # Count tool calls from conversation log if available
        result["tool_calls_made"] = 0  # Default, will be updated from logs if available

        return result

    except requests.exceptions.Timeout:
        print(f"{Colors.RED}✗ Request timeout (60s){Colors.END}")
        return None
    except requests.exceptions.ConnectionError:
        print(f"{Colors.RED}✗ Connection error - is the backend running?{Colors.END}")
        return None
    except Exception as e:
        print(f"{Colors.RED}✗ Error: {str(e)}{Colors.END}")
        if verbose:
            import traceback
            traceback.print_exc()
        return None


def validate_expectations(result: Dict[str, Any], test_case: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate result against expected outcomes

    Returns validation results with pass/fail for each expectation
    """
    validation = {
        "passed": True,
        "failures": []
    }

    # Validate score
    expected_score = test_case.get("expected_score", "")
    if expected_score.startswith(">"):
        threshold = float(expected_score[1:])
        if result["score"] <= threshold:
            validation["passed"] = False
            validation["failures"].append(
                f"Score {result['score']:.2f} not > {threshold}"
            )
    elif "-" in expected_score:
        low, high = map(float, expected_score.split("-"))
        if not (low <= result["score"] <= high):
            validation["passed"] = False
            validation["failures"].append(
                f"Score {result['score']:.2f} not in range {low}-{high}"
            )

    # Validate context_sufficient
    expected_context_sufficient = test_case.get("expected_context_sufficient")
    if expected_context_sufficient is True and not result["context_sufficient"]:
        validation["passed"] = False
        validation["failures"].append("Expected context_sufficient=true, got false")
    elif expected_context_sufficient is False and result["context_sufficient"]:
        validation["passed"] = False
        validation["failures"].append("Expected context_sufficient=false, got true")

    # Validate clarifying questions
    expected_clarifying = test_case.get("expected_clarifying_questions")
    has_clarifying = result["clarifying_questions"] is not None and len(result["clarifying_questions"]) > 0

    if expected_clarifying is True and not has_clarifying:
        validation["passed"] = False
        validation["failures"].append("Expected clarifying questions, got none")
    elif expected_clarifying is False and has_clarifying:
        validation["passed"] = False
        validation["failures"].append(
            f"Expected no clarifying questions, got {len(result['clarifying_questions'])}"
        )

    return validation


def print_test_result(test_case: Dict[str, Any], result: Optional[Dict[str, Any]], validation: Optional[Dict[str, Any]], verbose: bool = False):
    """Print formatted test result"""
    test_id = test_case["id"]
    query = test_case["query"]
    category = test_case["category"]

    if result is None:
        print(f"{Colors.RED}✗ {test_id}{Colors.END} [{category}] - {Colors.RED}FAILED (No response){Colors.END}")
        return

    # Determine pass/fail
    if validation["passed"]:
        status_icon = f"{Colors.GREEN}✓{Colors.END}"
        status_text = f"{Colors.GREEN}PASS{Colors.END}"
    else:
        status_icon = f"{Colors.RED}✗{Colors.END}"
        status_text = f"{Colors.RED}FAIL{Colors.END}"

    # Print summary line
    print(f"{status_icon} {Colors.BOLD}{test_id}{Colors.END} [{Colors.CYAN}{category}{Colors.END}] - {status_text}")
    print(f"  Query: \"{query[:80]}{'...' if len(query) > 80 else ''}\"")
    print(f"  Score: {result['score']:.2f} | Context: {'✓' if result['context_sufficient'] else '✗'} | "
          f"Clarifying Qs: {len(result['clarifying_questions']) if result['clarifying_questions'] else 0} | "
          f"Latency: {result['latency_ms']:.0f}ms")

    # Print failures if any
    if validation["failures"]:
        for failure in validation["failures"]:
            print(f"  {Colors.YELLOW}⚠ {failure}{Colors.END}")

    # Print details if verbose
    if verbose:
        print(f"  Reasoning: {result['reasoning'][:100]}...")
        if result['clarifying_questions']:
            print(f"  Clarifying Questions:")
            for q in result['clarifying_questions']:
                print(f"    - {q}")
        print(f"  Answer: {result['answer'][:150]}...")

    print()  # Blank line


def generate_report(test_results: List[Dict[str, Any]], output_file: Path):
    """Generate JSON report file"""
    report = {
        "timestamp": datetime.now().isoformat(),
        "total_tests": len(test_results),
        "passed": sum(1 for r in test_results if r["validation"]["passed"]),
        "failed": sum(1 for r in test_results if not r["validation"]["passed"]),
        "results": test_results,
        "summary_by_category": {}
    }

    # Calculate metrics by category
    categories = set(r["test_case"]["category"] for r in test_results)
    for category in categories:
        cat_results = [r for r in test_results if r["test_case"]["category"] == category]
        report["summary_by_category"][category] = {
            "total": len(cat_results),
            "passed": sum(1 for r in cat_results if r["validation"]["passed"]),
            "failed": sum(1 for r in cat_results if not r["validation"]["passed"]),
            "avg_score": sum(r["result"]["score"] for r in cat_results if r["result"]) / len(cat_results) if cat_results else 0,
            "avg_latency_ms": sum(r["result"]["latency_ms"] for r in cat_results if r["result"]) / len(cat_results) if cat_results else 0
        }

    with open(output_file, 'w') as f:
        json.dump(report, f, indent=2)

    return report


def print_summary(report: Dict[str, Any]):
    """Print summary table"""
    print(f"\n{Colors.BOLD}{'='*80}{Colors.END}")
    print(f"{Colors.BOLD}EVALUATION SUMMARY{Colors.END}")
    print(f"{Colors.BOLD}{'='*80}{Colors.END}\n")

    total = report["total_tests"]
    passed = report["passed"]
    failed = report["failed"]
    pass_rate = (passed / total * 100) if total > 0 else 0

    print(f"Total Tests: {total}")
    print(f"{Colors.GREEN}Passed: {passed}{Colors.END}")
    print(f"{Colors.RED}Failed: {failed}{Colors.END}")
    print(f"Pass Rate: {pass_rate:.1f}%\n")

    # Category breakdown
    print(f"{Colors.BOLD}Results by Category:{Colors.END}")
    print(f"{'Category':<25} {'Total':<8} {'Passed':<8} {'Failed':<8} {'Avg Score':<12} {'Avg Latency'}")
    print("-" * 80)

    for category, stats in sorted(report["summary_by_category"].items()):
        cat_pass_rate = (stats["passed"] / stats["total"] * 100) if stats["total"] > 0 else 0
        color = Colors.GREEN if cat_pass_rate >= 80 else Colors.YELLOW if cat_pass_rate >= 60 else Colors.RED

        print(f"{category:<25} {stats['total']:<8} "
              f"{color}{stats['passed']:<8}{Colors.END} "
              f"{stats['failed']:<8} "
              f"{stats['avg_score']:<12.2f} "
              f"{stats['avg_latency_ms']:.0f}ms")

    print(f"\n{Colors.BOLD}{'='*80}{Colors.END}\n")


def main():
    parser = argparse.ArgumentParser(description="Run evaluation tests for Agentic RAG system")
    parser.add_argument("--quick", action="store_true", help="Run quick sanity tests (6 queries)")
    parser.add_argument("--full", action="store_true", help="Run full exhaustive tests (52 queries)")
    parser.add_argument("--query", type=str, help="Test a single custom query")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output with details")

    args = parser.parse_args()

    # Determine which test suite to run
    if args.query:
        # Single query test
        print(f"\n{Colors.BOLD}Testing single query...{Colors.END}\n")
        result = run_query(args.query, verbose=True)
        if result:
            print(f"\n{Colors.GREEN}✓ Query completed{Colors.END}")
            print(f"Score: {result['score']:.2f}")
            print(f"Context Sufficient: {result['context_sufficient']}")
            print(f"Clarifying Questions: {result['clarifying_questions']}")
            print(f"Answer: {result['answer']}")
        sys.exit(0)

    elif args.quick:
        test_file = "test_queries_quick.json"
        print(f"\n{Colors.BOLD}Running QUICK sanity tests (6 queries)...{Colors.END}\n")
    elif args.full:
        test_file = "test_queries_full.json"
        print(f"\n{Colors.BOLD}Running FULL exhaustive tests (52 queries)...{Colors.END}\n")
    else:
        print("Error: Must specify --quick, --full, or --query")
        parser.print_help()
        sys.exit(1)

    # Load test queries
    test_queries = load_test_queries(test_file)
    print(f"Loaded {len(test_queries)} test queries\n")

    # Run tests
    test_results = []
    for i, test_case in enumerate(test_queries, 1):
        print(f"[{i}/{len(test_queries)}] Testing: {test_case['id']}")

        result = run_query(test_case["query"], verbose=args.verbose)
        validation = validate_expectations(result, test_case) if result else {"passed": False, "failures": ["No response"]}

        test_results.append({
            "test_case": test_case,
            "result": result,
            "validation": validation
        })

        print_test_result(test_case, result, validation, verbose=args.verbose)

        # Small delay to avoid overwhelming the API
        time.sleep(0.5)

    # Generate report
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = RESULTS_DIR / f"evaluation_report_{timestamp}.json"
    report = generate_report(test_results, report_file)

    # Print summary
    print_summary(report)
    print(f"Detailed report saved to: {report_file}\n")

    # Exit with appropriate code
    sys.exit(0 if report["failed"] == 0 else 1)


if __name__ == "__main__":
    main()
