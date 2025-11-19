import anthropic
import json
from typing import List, Dict, Any, Tuple
from app.config import logger, ANTHROPIC_API_KEY, CLAUDE_MODEL, MAX_TOOL_ITERATIONS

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
        conversation_history: List[Dict[str, str]] = None,
        return_metadata: bool = False
    ):
        """
        Generate answer using Claude based on query and retrieved context

        Args:
            query: User's question
            retrieved_chunks: Retrieved context chunks
            conversation_history: Optional conversation history
            return_metadata: If True, returns (answer, metadata) tuple; if False, returns answer string

        Returns:
            If return_metadata=False: answer string
            If return_metadata=True: (answer, metadata_dict) tuple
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

            if return_metadata:
                metadata = {
                    "prompt": prompt,
                    "tokens": {
                        "input": message.usage.input_tokens,
                        "output": message.usage.output_tokens
                    },
                    "duration_ms": generation_time * 1000
                }
                return answer, metadata
            else:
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
        evaluation_feedback: str,
        return_metadata: bool = False
    ):
        """
        Regenerate answer based on evaluation feedback

        Args:
            query: User's question
            previous_answer: Previous answer that needs improvement
            retrieved_chunks: Retrieved context chunks
            evaluation_feedback: Feedback from evaluator
            return_metadata: If True, returns (answer, metadata) tuple; if False, returns answer string

        Returns:
            If return_metadata=False: answer string
            If return_metadata=True: (answer, metadata_dict) tuple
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

            if return_metadata:
                metadata = {
                    "prompt": prompt,
                    "tokens": {
                        "input": message.usage.input_tokens,
                        "output": message.usage.output_tokens
                    },
                    "duration_ms": regeneration_time * 1000
                }
                return improved_answer, metadata
            else:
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

    def generate_answer_with_agentic_retrieval(
        self,
        query: str,
        initial_chunks: List[Dict[str, Any]],
        vector_store,  # VectorStore instance to call for additional searches
        conversation_history: List[Dict[str, str]] = None,
        request_id: str = None
    ) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Generate answer with agentic retrieval using tool use.
        LLM can decide to search for more context if needed.

        Args:
            query: User's question
            initial_chunks: Initial retrieved chunks
            vector_store: VectorStore instance for additional searches
            conversation_history: Optional conversation history
            request_id: Request ID for logging

        Returns:
            Tuple of (answer, all_chunks_used, tool_use_log)
        """
        import time
        logger.info(f"[{request_id}] Starting agentic answer generation with tool use")

        # Define the search_documents tool
        tools = [
            {
                "name": "search_documents",
                "description": "Search the vector database for specific information. Use this when you need more context to answer the user's question comprehensively. Be specific in your search query to find relevant information.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "search_query": {
                            "type": "string",
                            "description": "Specific search query to find relevant information. Be precise and focused."
                        },
                        "reasoning": {
                            "type": "string",
                            "description": "Brief explanation of why you need this additional information"
                        }
                    },
                    "required": ["search_query", "reasoning"]
                }
            }
        ]

        all_chunks = initial_chunks.copy()
        tool_use_log = []
        messages = []

        # Build initial prompt with conversation history
        initial_context = self._build_context(initial_chunks)
        initial_prompt = self._create_agentic_rag_prompt(query, initial_context, conversation_history)
        messages.append({"role": "user", "content": initial_prompt})

        # Iterative tool use loop
        for iteration in range(MAX_TOOL_ITERATIONS + 1):  # +1 for final answer generation
            try:
                start_time = time.time()

                logger.info(f"[{request_id}] Agentic iteration {iteration + 1}/{MAX_TOOL_ITERATIONS + 1}")

                # Call Claude with tools
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=2048,
                    tools=tools,
                    messages=messages
                )

                iteration_time = time.time() - start_time
                logger.info(
                    f"[{request_id}] Iteration {iteration + 1} completed in {iteration_time:.2f}s - "
                    f"Stop reason: {response.stop_reason}"
                )

                # Check if LLM wants to use a tool
                if response.stop_reason == "tool_use":
                    # Find the tool use block
                    tool_use_block = next(
                        (block for block in response.content if block.type == "tool_use"),
                        None
                    )

                    if tool_use_block and tool_use_block.name == "search_documents":
                        search_query = tool_use_block.input["search_query"]
                        reasoning = tool_use_block.input.get("reasoning", "No reasoning provided")

                        logger.info(
                            f"[{request_id}] LLM requested search: '{search_query}' "
                            f"(Reasoning: {reasoning})"
                        )

                        # Execute the tool: search vector DB
                        new_chunks = vector_store.query(search_query)

                        # Detect duplicates before adding
                        duplicates = self._detect_chunk_duplicates(all_chunks, new_chunks)
                        unique_new_chunks = [c for c in new_chunks if c not in duplicates]

                        logger.info(
                            f"[{request_id}] Retrieved {len(new_chunks)} chunks, "
                            f"{len(duplicates)} duplicates, {len(unique_new_chunks)} unique new chunks"
                        )

                        # Add unique chunks to collection
                        all_chunks.extend(unique_new_chunks)

                        # Log tool use
                        tool_use_log.append({
                            "iteration": iteration + 1,
                            "search_query": search_query,
                            "reasoning": reasoning,
                            "chunks_retrieved": len(new_chunks),
                            "duplicates": len(duplicates),
                            "unique_new_chunks": len(unique_new_chunks)
                        })

                        # Add assistant's tool use to conversation
                        messages.append({"role": "assistant", "content": response.content})

                        # Add tool result to conversation
                        tool_result_content = self._format_tool_result(unique_new_chunks, duplicates)
                        messages.append({
                            "role": "user",
                            "content": [{
                                "type": "tool_result",
                                "tool_use_id": tool_use_block.id,
                                "content": tool_result_content
                            }]
                        })

                        # Continue to next iteration
                        continue

                # LLM generated final answer (no more tool use or max iterations reached)
                final_answer = ""
                for block in response.content:
                    if hasattr(block, "text"):
                        final_answer += block.text

                if not final_answer:
                    logger.warning(f"[{request_id}] No text content in final response")
                    final_answer = "I apologize, but I couldn't generate a proper answer."

                logger.info(
                    f"[{request_id}] Agentic generation complete - "
                    f"Used {len(tool_use_log)} tool calls, {len(all_chunks)} total chunks"
                )

                return final_answer, all_chunks, tool_use_log

            except Exception as e:
                logger.error(f"[{request_id}] Error in agentic iteration {iteration + 1}: {str(e)}")
                raise

        # Should not reach here, but fallback
        logger.warning(f"[{request_id}] Max iterations reached without final answer")
        return (
            "I apologize, but I couldn't gather sufficient information to answer your question comprehensively.",
            all_chunks,
            tool_use_log
        )

    def _create_agentic_rag_prompt(
        self, query: str, context: str, conversation_history: List[Dict[str, str]] = None
    ) -> str:
        """Create RAG prompt for agentic retrieval with tool use"""

        # Build conversation history section if provided
        history_section = ""
        if conversation_history:
            history_section = "\nConversation History:\n"
            for msg in conversation_history[-10:]:
                role = "User" if msg["role"] == "user" else "Assistant"
                history_section += f"{role}: {msg['content']}\n"
            history_section += "\n"

        return f"""You are a helpful AI assistant that answers questions based on provided context.

Initial Context from the document:
{context}
{history_section}
Current User Question: {query}

Instructions:
- Answer the question based on the information provided in the context above
- If the context contains sufficient information, provide a comprehensive answer
- If the context is INCOMPLETE or INSUFFICIENT to fully answer the question, use the 'search_documents' tool to search for specific additional information you need
- Be strategic: if you need information about specific topics, search for them specifically
- After gathering sufficient context, provide a clear and complete answer
- If you're unsure even after searching, express that uncertainty
- Do not fabricate information beyond what's in the context

Answer:"""

    def _format_tool_result(self, unique_chunks: List[Dict[str, Any]], duplicates: List[Dict[str, Any]]) -> str:
        """Format tool search results for LLM"""
        if not unique_chunks:
            return "No new unique information found. The search returned chunks you already have."

        result = f"Found {len(unique_chunks)} new chunks"
        if duplicates:
            result += f" ({len(duplicates)} duplicates excluded)"
        result += ":\n\n"

        for i, chunk in enumerate(unique_chunks, 1):
            result += f"[New Context {i}]:\n{chunk['content']}\n\n"

        return result

    def _detect_chunk_duplicates(
        self, existing_chunks: List[Dict[str, Any]], new_chunks: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Detect duplicate chunks between existing and new chunks"""
        duplicates = []

        # Create set of existing chunk identifiers
        existing_ids = set()
        for chunk in existing_chunks:
            chunk_id = (
                chunk.get("metadata", {}).get("document_id", "unknown"),
                chunk.get("metadata", {}).get("chunk_index", -1)
            )
            existing_ids.add(chunk_id)

        # Find duplicates in new chunks
        for chunk in new_chunks:
            chunk_id = (
                chunk.get("metadata", {}).get("document_id", "unknown"),
                chunk.get("metadata", {}).get("chunk_index", -1)
            )
            if chunk_id in existing_ids:
                duplicates.append(chunk)

        return duplicates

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
