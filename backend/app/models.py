from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class DocumentUploadResponse(BaseModel):
    success: bool
    message: str
    document_id: Optional[str] = None
    chunks_created: Optional[int] = None

class ConversationMessage(BaseModel):
    role: str = Field(..., description="'user' or 'assistant'")
    content: str

class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, description="User's question")
    conversation_id: Optional[str] = None
    conversation_history: Optional[List[ConversationMessage]] = Field(
        default=None,
        description="Previous messages in the conversation (last 5 exchanges)"
    )

class RetrievedChunk(BaseModel):
    content: str
    metadata: dict
    relevance_score: float

class EvaluationResult(BaseModel):
    score: float = Field(..., ge=0, le=1, description="Evaluation score between 0 and 1")
    reasoning: str
    passed: bool
    suggestions: Optional[List[str]] = None
    context_sufficient: bool = Field(
        default=True,
        description="Whether the retrieved context was sufficient to answer the question"
    )
    clarifying_questions: Optional[List[str]] = Field(
        default=None,
        description="Questions to ask the user if context was insufficient"
    )

class ChatResponse(BaseModel):
    answer: str
    retrieved_chunks: List[RetrievedChunk]
    evaluation: EvaluationResult
    conversation_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    attempts: int = Field(default=1, description="Number of generation attempts made")
    improved: bool = Field(default=False, description="Whether answer was improved through retry")
    request_id: Optional[str] = None
    clarifying_questions: Optional[List[str]] = Field(
        default=None,
        description="Questions to help user provide more context if needed"
    )

class HealthResponse(BaseModel):
    status: str
    timestamp: datetime = Field(default_factory=datetime.now)
    vector_db_status: str
    llm_status: str
