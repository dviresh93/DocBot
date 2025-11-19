import anthropic
import json
from typing import Dict, Any, List, Optional
from app.config import logger, ANTHROPIC_API_KEY, CLAUDE_MODEL
from app.models import EvaluationResult

class LLMEvaluator:
    """LLM-as-a-judge to evaluate the quality of generated answers"""

    def __init__(self):
        logger.info("Initializing LLM Evaluator")
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        self.model = CLAUDE_MODEL
        logger.info("LLM Evaluator initialized")

    def evaluate_answer(
        self,
        query: str,
        answer: str,
        retrieved_chunks: List[Dict[str, Any]],
        return_metadata: bool = False
    ):
        """
        Evaluate if the answer adequately addresses the user's query
        Returns evaluation score, reasoning, and suggestions
        """
        import time
        logger.info(f"Evaluating answer for query: '{query[:100]}...'")
        logger.debug(f"Answer being evaluated: {answer[:200]}...")

        # Build context from chunks
        context = self._build_context(retrieved_chunks)

        # Create evaluation prompt
        prompt = self._create_evaluation_prompt(query, answer, context)
        logger.debug(f"Evaluation prompt created: {len(prompt)} characters")

        try:
            start_time = time.time()

            # Call Claude for evaluation
            message = self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            evaluation_time = time.time() - start_time
            evaluation_text = message.content[0].text
            logger.debug(f"Raw evaluation response: {evaluation_text}")

            # Parse evaluation result
            result = self._parse_evaluation(evaluation_text)
            logger.info(
                f"Evaluation complete in {evaluation_time:.2f}s - "
                f"Score: {result.score:.2f}, Passed: {result.passed}, "
                f"~{message.usage.input_tokens} input tokens, "
                f"~{message.usage.output_tokens} output tokens"
            )
            logger.debug(f"Evaluation reasoning: {result.reasoning}")
            if result.suggestions:
                logger.debug(f"Suggestions: {', '.join(result.suggestions)}")

            if return_metadata:
                metadata = {
                    "tokens": {
                        "input": message.usage.input_tokens,
                        "output": message.usage.output_tokens
                    },
                    "duration_ms": evaluation_time * 1000
                }
                return result, metadata
            else:
                return result

        except Exception as e:
            logger.error(f"Error during evaluation: {str(e)}")
            # Return a default evaluation on error
            return EvaluationResult(
                score=0.5,
                reasoning=f"Evaluation failed: {str(e)}",
                passed=False,
                suggestions=["Unable to evaluate - system error occurred"],
                context_sufficient=True,
                clarifying_questions=None
            )

    def _build_context(self, chunks: List[Dict[str, Any]]) -> str:
        """Build context string from retrieved chunks"""
        context_parts = []
        for i, chunk in enumerate(chunks, 1):
            context_parts.append(f"[Context {i}]: {chunk['content'][:200]}...")
        return "\n".join(context_parts)

    def _create_evaluation_prompt(
        self,
        query: str,
        answer: str,
        context: str
    ) -> str:
        """Create prompt for LLM-as-a-judge evaluation"""
        return f"""You are an expert evaluator assessing the quality of an AI assistant's ANSWER to a user's question.

IMPORTANT: You are evaluating the ANSWER quality, NOT the quality of the retrieved context. The context is just reference material that was available to the assistant.

Original User Query: {query}

Retrieved Context (for reference only):
{context}

Generated Answer (THIS is what you're evaluating):
{answer}

Evaluate the ANSWER based on these criteria:

1. **Relevance** (Primary): Does the answer directly and clearly address what the user asked?
   - Focus on whether the answer responds to the question, not whether the context is perfect
   - A good answer can acknowledge limitations in available information

2. **Correctness**: Is the answer factually accurate?
   - If based on context: does it correctly interpret and use the information?
   - If admitting lack of info: is it honest about what's not known?
   - Don't penalize for context gaps if the answer honestly addresses them

3. **Completeness**: Does the answer fully address the query within the constraints of available information?
   - A complete answer may be "I don't have enough information about X" if context lacks it
   - Judge completeness relative to what's answerable, not what's ideal

4. **Clarity**: Is the answer well-structured and easy to understand?
   - Clear language, logical flow, appropriate detail level

5. **Appropriate Use of Context**: Does the answer properly use available context?
   - Uses context when relevant and available
   - Doesn't fabricate information beyond context
   - Acknowledges when context is insufficient
   - NOTE: This is about how the answer USES context, not whether context itself is good

EVALUATION GUIDELINES:
- A high-quality answer that says "The context doesn't contain information about X" should score WELL if it's truthful
- Don't penalize answers for poor retrieval; evaluate how well they work with what they have
- Focus on: Did the assistant provide a helpful, honest, accurate response to the user?

**CRITICAL - Context Sufficiency Check**:
If the answer explicitly states it CANNOT answer the question due to insufficient/incomplete retrieved context:
1. Set "context_sufficient" to false
2. Score should be LOW (0.3-0.4) - This represents a SYSTEM FAILURE where the user's need was not met
3. Generate 1-2 specific, actionable "clarifying_questions" that would help reformulate the search query

NOTE: The system uses agentic retrieval - it can search multiple times for information. If the answer STILL says it lacks information after searching, this is a FAILURE that needs clarification from the user.

Example clarifying questions (be specific to the query):
- "Which specific aspect of [topic] are you most interested in?"
- "Are you looking for information about [option A] or [option B]?"
- "What time period/version/role are you asking about?"
- "Could you clarify what you mean by [ambiguous term]?"

IMPORTANT: Clarifying questions should help narrow down the search, not be generic. They should guide the user to provide context that would help retrieve the RIGHT information.

If the answer DOES provide substantive information (even if partial), set "context_sufficient" to true and score based on answer quality.

Provide your evaluation in the following JSON format:
{{
  "score": <float between 0.0 and 1.0>,
  "reasoning": "<detailed explanation focusing on ANSWER quality, not retrieval quality>",
  "passed": <true if score >= 0.7, false otherwise>,
  "suggestions": [
    "<specific suggestion for improving the ANSWER>",
    "<another specific suggestion>"
  ],
  "context_sufficient": <true if answer provided substantive information, false if it stated insufficient context>,
  "clarifying_questions": [
    "<specific question to help user narrow down the search>",
    "<another specific clarifying question>"
  ] OR null if context_sufficient is true
}}

Return ONLY the JSON object, no additional text."""

    def _parse_evaluation(self, evaluation_text: str) -> EvaluationResult:
        """Parse evaluation response into EvaluationResult"""
        try:
            # Try to extract JSON from the response
            # Handle cases where LLM might add markdown code blocks
            evaluation_text = evaluation_text.strip()
            if evaluation_text.startswith("```json"):
                evaluation_text = evaluation_text[7:]
            if evaluation_text.startswith("```"):
                evaluation_text = evaluation_text[3:]
            if evaluation_text.endswith("```"):
                evaluation_text = evaluation_text[:-3]

            evaluation_data = json.loads(evaluation_text.strip())

            return EvaluationResult(
                score=float(evaluation_data.get("score", 0.5)),
                reasoning=evaluation_data.get("reasoning", "No reasoning provided"),
                passed=bool(evaluation_data.get("passed", False)),
                suggestions=evaluation_data.get("suggestions", []),
                context_sufficient=bool(evaluation_data.get("context_sufficient", True)),
                clarifying_questions=evaluation_data.get("clarifying_questions")
            )

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse evaluation JSON: {str(e)}")
            logger.error(f"Raw text: {evaluation_text}")

            # Fallback: create evaluation from text analysis
            return self._fallback_evaluation(evaluation_text)

    def _fallback_evaluation(self, text: str) -> EvaluationResult:
        """Fallback evaluation when JSON parsing fails"""
        logger.warning("Using fallback evaluation parsing")

        # Simple heuristic: look for positive/negative indicators
        positive_words = ["good", "excellent", "accurate", "complete", "correct"]
        negative_words = ["poor", "incomplete", "inaccurate", "missing", "wrong"]

        text_lower = text.lower()
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)

        score = 0.5
        if positive_count > negative_count:
            score = 0.7
        elif negative_count > positive_count:
            score = 0.3

        return EvaluationResult(
            score=score,
            reasoning=text[:500],  # Use first 500 chars as reasoning
            passed=score >= 0.7,
            suggestions=["Please review the answer manually"],
            context_sufficient=True,  # Default to true in fallback
            clarifying_questions=None
        )
