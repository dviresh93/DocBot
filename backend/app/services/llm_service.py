import anthropic
from typing import List, Dict, Any
from app.config import logger, ANTHROPIC_API_KEY, CLAUDE_MODEL

class LLMService:
    """Handles interactions with Claude LLM"""

    def __init__(self):
        logger.info("Initializing LLM Service with Claude")
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        self.model = CLAUDE_MODEL
        logger.info(f"LLM Service initialized with model: {self.model}")

    def generate_answer(
        self,
        query: str,
        retrieved_chunks: List[Dict[str, Any]],
        conversation_history: List[Dict[str, str]] = None
    ) -> str:
        """
        Generate answer using Claude based on query and retrieved context
        """
        import time
        logger.info(f"Generating answer for query: '{query[:100]}...'")
        logger.info(f"Using {len(retrieved_chunks)} retrieved chunks as context")
        if conversation_history:
            logger.info(f"Using conversation history with {len(conversation_history)} previous messages")

        # Build context from retrieved chunks
        context = self._build_context(retrieved_chunks)
        logger.debug(f"Context built: {len(context)} characters")

        # Create prompt with optional history
        prompt = self._create_rag_prompt(query, context, conversation_history)
        logger.debug(f"Prompt created: {len(prompt)} characters")

        try:
            start_time = time.time()

            # Call Claude API
            message = self.client.messages.create(
                model=self.model,
                max_tokens=2048,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            generation_time = time.time() - start_time

            answer = message.content[0].text
            logger.info(
                f"Generated answer in {generation_time:.2f}s - "
                f"{len(answer)} characters, "
                f"~{message.usage.input_tokens} input tokens, "
                f"~{message.usage.output_tokens} output tokens"
            )
            logger.debug(f"Answer preview: {answer[:200]}...")

            return answer

        except Exception as e:
            logger.error(f"Error generating answer with Claude: {str(e)}")
            raise

    def _build_context(self, chunks: List[Dict[str, Any]]) -> str:
        """Build context string from retrieved chunks"""
        context_parts = []
        for i, chunk in enumerate(chunks, 1):
            context_parts.append(f"[Context {i}]:\n{chunk['content']}\n")
        return "\n".join(context_parts)

    def _create_rag_prompt(
        self, query: str, context: str, conversation_history: List[Dict[str, str]] = None
    ) -> str:
        """Create RAG prompt for Claude with optional conversation history"""

        # Build conversation history section if provided
        history_section = ""
        if conversation_history:
            history_section = "\nConversation History:\n"
            for msg in conversation_history[-10:]:  # Last 5 exchanges (10 messages)
                role = "User" if msg["role"] == "user" else "Assistant"
                history_section += f"{role}: {msg['content']}\n"
            history_section += "\n"

        return f"""You are a helpful AI assistant that answers questions based on the provided context.

Context from the document:
{context}
{history_section}
Current User Question: {query}

Instructions:
- Answer the question based ONLY on the information provided in the context above
- If there is conversation history, use it to understand the user's current question in context
- If the context doesn't contain enough information to answer the question, say so clearly
- Be concise and accurate
- Cite which context section(s) you're using when relevant
- If you're unsure, express that uncertainty

Answer:"""

    def regenerate_answer(
        self,
        query: str,
        previous_answer: str,
        retrieved_chunks: List[Dict[str, Any]],
        evaluation_feedback: str
    ) -> str:
        """
        Regenerate answer based on evaluation feedback
        """
        import time
        logger.info(f"Regenerating answer based on feedback for query: '{query[:100]}...'")
        logger.debug(f"Feedback being used: {evaluation_feedback[:200]}...")

        # Build context from retrieved chunks
        context = self._build_context(retrieved_chunks)

        # Create refinement prompt
        prompt = self._create_refinement_prompt(
            query, previous_answer, context, evaluation_feedback
        )

        try:
            start_time = time.time()

            # Call Claude API
            message = self.client.messages.create(
                model=self.model,
                max_tokens=2048,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            regeneration_time = time.time() - start_time

            improved_answer = message.content[0].text
            logger.info(
                f"Regenerated answer in {regeneration_time:.2f}s - "
                f"{len(improved_answer)} characters, "
                f"~{message.usage.input_tokens} input tokens, "
                f"~{message.usage.output_tokens} output tokens"
            )
            logger.debug(f"Improved answer preview: {improved_answer[:200]}...")

            return improved_answer

        except Exception as e:
            logger.error(f"Error regenerating answer with Claude: {str(e)}")
            raise

    def _create_refinement_prompt(
        self, query: str, previous_answer: str, context: str, feedback: str
    ) -> str:
        """Create prompt for answer refinement based on evaluation feedback"""
        return f"""You are a helpful AI assistant. Your previous answer was evaluated and needs improvement.

Context from the document:
{context}

User Question: {query}

Your Previous Answer:
{previous_answer}

Evaluation Feedback:
{feedback}

Instructions:
- Review the evaluation feedback carefully
- Generate an IMPROVED answer that addresses the feedback
- Base your answer ONLY on the information provided in the context above
- If the context doesn't contain enough information, state this clearly
- Be concise, accurate, and directly address the user's question
- Focus on fixing the issues mentioned in the feedback

Improved Answer:"""

    def health_check(self) -> bool:
        """Check if LLM service is operational"""
        try:
            # Make a minimal API call to test connectivity
            message = self.client.messages.create(
                model=self.model,
                max_tokens=10,
                messages=[
                    {"role": "user", "content": "Say 'OK'"}
                ]
            )
            return True
        except Exception as e:
            logger.error(f"LLM health check failed: {str(e)}")
            return False
