import json
from pathlib import Path
from queue import Queue
from threading import Thread
from datetime import datetime
from typing import Dict, Any, Optional, List
from app.config import LOGS_DIR, logger

class ConversationLogger:
    """
    Structured logger for LLM conversations using JSONL format.
    Uses async queue-based writing to prevent blocking the main request flow.
    """

    def __init__(self):
        self.log_file = LOGS_DIR / "conversations.jsonl"
        self.queue = Queue()
        self.worker = Thread(target=self._process_queue, daemon=True)
        self.worker.start()
        logger.info(f"ConversationLogger initialized - logging to {self.log_file}")

    def log_event(
        self,
        request_id: str,
        event_type: str,
        data: Dict[str, Any]
    ) -> None:
        """
        Non-blocking log write - adds event to queue for background processing

        Args:
            request_id: Unique identifier for the request
            event_type: Type of event (e.g., 'retrieval', 'generation', 'evaluation')
            data: Event-specific data to log
        """
        entry = {
            "request_id": request_id,
            "timestamp": datetime.now().isoformat(),
            "type": event_type,
            **data
        }
        self.queue.put(entry)

    def log_retrieval(
        self,
        request_id: str,
        query: str,
        chunks: List[Dict[str, Any]],
        retrieval_type: str = "initial"
    ) -> None:
        """Log a vector database retrieval event"""
        self.log_event(request_id, f"retrieval_{retrieval_type}", {
            "query": query,
            "chunks_count": len(chunks),
            "chunks": [
                {
                    "content_preview": chunk["content"][:200],
                    "relevance_score": chunk["relevance_score"],
                    "metadata": chunk.get("metadata", {})
                }
                for chunk in chunks
            ],
            "avg_score": sum(c["relevance_score"] for c in chunks) / len(chunks) if chunks else 0,
            "duplicate_chunks": self._detect_duplicates(chunks)
        })

    def log_generation(
        self,
        request_id: str,
        query: str,
        prompt: str,
        response: str,
        tokens: Dict[str, int],
        duration_ms: float,
        generation_type: str = "initial"
    ) -> None:
        """Log an LLM generation event with full prompt and response"""
        self.log_event(request_id, f"generation_{generation_type}", {
            "query": query,
            "full_prompt": prompt,
            "response": response,
            "tokens": tokens,
            "duration_ms": duration_ms,
            "response_length": len(response)
        })

    def log_evaluation(
        self,
        request_id: str,
        query: str,
        answer: str,
        score: float,
        reasoning: str,
        passed: bool,
        suggestions: Optional[List[str]],
        context_sufficient: bool,
        clarifying_questions: Optional[List[str]],
        tokens: Dict[str, int],
        duration_ms: float
    ) -> None:
        """Log an evaluation event with full details"""
        self.log_event(request_id, "evaluation", {
            "query": query,
            "answer_preview": answer[:200],
            "score": score,
            "reasoning": reasoning,
            "passed": passed,
            "suggestions": suggestions,
            "context_sufficient": context_sufficient,
            "clarifying_questions": clarifying_questions,
            "tokens": tokens,
            "duration_ms": duration_ms
        })

    def log_regeneration(
        self,
        request_id: str,
        query: str,
        previous_answer: str,
        feedback: str,
        new_answer: str,
        tokens: Dict[str, int],
        duration_ms: float
    ) -> None:
        """Log an answer regeneration event"""
        self.log_event(request_id, "regeneration", {
            "query": query,
            "previous_answer_preview": previous_answer[:200],
            "feedback": feedback,
            "new_answer_preview": new_answer[:200],
            "tokens": tokens,
            "duration_ms": duration_ms
        })

    def log_tool_use(
        self,
        request_id: str,
        tool_use_log: List[Dict[str, Any]]
    ) -> None:
        """Log agentic tool use (search iterations)"""
        self.log_event(request_id, "agentic_tool_use", {
            "total_tool_calls": len(tool_use_log),
            "tool_calls": tool_use_log
        })

    def log_final_response(
        self,
        request_id: str,
        attempts: int,
        improved: bool,
        final_score: float,
        context_sufficient: bool,
        total_chunks_used: int = None,
        tool_calls_made: int = 0
    ) -> None:
        """Log the final response summary"""
        self.log_event(request_id, "final_response", {
            "attempts": attempts,
            "improved": improved,
            "final_score": final_score,
            "context_sufficient": context_sufficient,
            "total_chunks_used": total_chunks_used,
            "agentic_tool_calls": tool_calls_made
        })

    def _detect_duplicates(self, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Detect duplicate chunks for debugging
        Returns counts and indices of duplicates
        """
        seen = {}
        duplicates = []

        for i, chunk in enumerate(chunks):
            # Create a key from metadata to identify duplicates
            chunk_key = (
                chunk.get("metadata", {}).get("document_id", "unknown"),
                chunk.get("metadata", {}).get("chunk_index", i)
            )

            if chunk_key in seen:
                duplicates.append({
                    "chunk_index": i,
                    "duplicate_of_index": seen[chunk_key],
                    "document_id": chunk_key[0]
                })
            else:
                seen[chunk_key] = i

        return {
            "total_chunks": len(chunks),
            "unique_chunks": len(seen),
            "duplicate_count": len(duplicates),
            "duplicates": duplicates
        }

    def _process_queue(self) -> None:
        """Background thread that writes log entries to file"""
        while True:
            try:
                entry = self.queue.get()
                # Open file for each write to ensure proper flushing and newline handling
                with open(self.log_file, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(entry, ensure_ascii=False) + '\n')
            except Exception as e:
                # Log to main logger if conversation logging fails
                logger.error(f"Error writing to conversation log: {str(e)}")

# Global instance
conversation_logger = ConversationLogger()
