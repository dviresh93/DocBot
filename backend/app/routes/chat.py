from fastapi import APIRouter, HTTPException
import uuid
import asyncio
from anthropic._exceptions import OverloadedError
from app.config import logger, MAX_RETRIES, RETRY_DELAY
from app.models import ChatRequest, ChatResponse, RetrievedChunk
from app.services.vector_store import VectorStore
from app.services.llm_service import LLMService
from app.services.evaluator import LLMEvaluator

router = APIRouter(prefix="/chat", tags=["chat"])

# Initialize services
vector_store = VectorStore()
llm_service = LLMService()
evaluator = LLMEvaluator()

@router.post("/query", response_model=ChatResponse)
async def query_document(request: ChatRequest):
    """
    Process user query using RAG with iterative refinement and evaluate the response
    """
    # Generate request ID for tracking
    request_id = str(uuid.uuid4())
    logger.info(f"[{request_id}] Received query: '{request.query}'")

    try:
        # Step 1: Retrieve relevant chunks from vector store
        logger.info(f"[{request_id}] Step 1: Retrieving relevant chunks from vector database")
        retrieved_chunks = vector_store.query(request.query)

        if not retrieved_chunks:
            logger.warning(f"[{request_id}] No relevant chunks found in vector store")
            raise HTTPException(
                status_code=404,
                detail="No relevant information found. Please upload a document first."
            )

        logger.info(f"[{request_id}] Retrieved {len(retrieved_chunks)} relevant chunks")
        for i, chunk in enumerate(retrieved_chunks):
            logger.debug(
                f"[{request_id}] Chunk {i+1}: relevance_score={chunk['relevance_score']:.3f}, "
                f"preview={chunk['content'][:100]}..."
            )

        # Initialize tracking variables
        best_answer = None
        best_evaluation = None
        best_score = 0.0
        attempts = 0
        improved = False

        # Prepare conversation history
        conversation_history = None
        if request.conversation_history:
            conversation_history = [
                {"role": msg.role, "content": msg.content}
                for msg in request.conversation_history
            ]
            logger.info(f"[{request_id}] Using {len(conversation_history)} messages from conversation history")

        # Step 2: Iterative answer generation with refinement
        for attempt in range(1, MAX_RETRIES + 1):
            attempts = attempt
            logger.info(f"[{request_id}] Step 2.{attempt}: Generating answer (attempt {attempt}/{MAX_RETRIES})")

            # Generate or regenerate answer
            if attempt == 1:
                answer = llm_service.generate_answer(
                    request.query, retrieved_chunks, conversation_history
                )
                logger.info(f"[{request_id}] Initial answer generated: {len(answer)} characters")
            else:
                # Add delay before retry to avoid API rate limits
                logger.info(f"[{request_id}] Waiting {RETRY_DELAY}s before retry attempt {attempt}...")
                await asyncio.sleep(RETRY_DELAY)

                # Use evaluation feedback to improve
                feedback = f"Score: {best_evaluation.score:.2f}\nReasoning: {best_evaluation.reasoning}\nSuggestions: {', '.join(best_evaluation.suggestions or [])}"
                logger.info(f"[{request_id}] Regenerating based on feedback from attempt {attempt-1}")

                try:
                    answer = llm_service.regenerate_answer(
                        query=request.query,
                        previous_answer=best_answer,
                        retrieved_chunks=retrieved_chunks,
                        evaluation_feedback=feedback
                    )
                    logger.info(f"[{request_id}] Regenerated answer: {len(answer)} characters")
                except OverloadedError as e:
                    logger.warning(
                        f"[{request_id}] API overloaded on attempt {attempt}, "
                        f"using best answer from previous attempts. Error: {str(e)}"
                    )
                    # Stop retrying and use best answer so far
                    break

            # Step 3: Evaluate the answer
            logger.info(f"[{request_id}] Step 3.{attempt}: Evaluating answer quality")
            try:
                evaluation = evaluator.evaluate_answer(
                    query=request.query,
                    answer=answer,
                    retrieved_chunks=retrieved_chunks
                )
                logger.info(
                    f"[{request_id}] Attempt {attempt} - Score: {evaluation.score:.2f}, "
                    f"Passed: {evaluation.passed}, Reasoning: {evaluation.reasoning[:100]}..."
                )
            except OverloadedError as e:
                logger.warning(
                    f"[{request_id}] API overloaded during evaluation on attempt {attempt}, "
                    f"assuming answer passes. Error: {str(e)}"
                )
                # Create a default passing evaluation to use the answer we have
                from app.models import EvaluationResult
                evaluation = EvaluationResult(
                    score=0.7,
                    reasoning="Evaluation skipped due to API overload, using generated answer",
                    passed=True,
                    suggestions=[]
                )

            # Track best answer
            if evaluation.score > best_score or best_answer is None:
                if best_answer is not None:
                    logger.info(f"[{request_id}] Improvement detected: {best_score:.2f} -> {evaluation.score:.2f}")
                    improved = True
                best_answer = answer
                best_evaluation = evaluation
                best_score = evaluation.score

            # If passed, we can stop early
            if evaluation.passed:
                logger.info(f"[{request_id}] Answer passed evaluation on attempt {attempt}, stopping refinement")
                break

            # If this is the last attempt or no improvement can be expected, stop
            if attempt >= MAX_RETRIES:
                logger.info(f"[{request_id}] Reached max retries ({MAX_RETRIES}), using best answer")
                break

        # Create conversation ID if not provided
        conversation_id = request.conversation_id or str(uuid.uuid4())

        # Format retrieved chunks for response
        formatted_chunks = [
            RetrievedChunk(
                content=chunk["content"],
                metadata=chunk["metadata"],
                relevance_score=chunk["relevance_score"]
            )
            for chunk in retrieved_chunks
        ]

        # Build response with retry metadata
        response = ChatResponse(
            answer=best_answer,
            retrieved_chunks=formatted_chunks,
            evaluation=best_evaluation,
            conversation_id=conversation_id,
            request_id=request_id,
            attempts=attempts,
            improved=improved
        )

        logger.info(
            f"[{request_id}] Query processed successfully - "
            f"Attempts: {attempts}, Final Score: {best_score:.2f}, Improved: {improved}"
        )
        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[{request_id}] Error processing query: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error processing query: {str(e)}"
        )
