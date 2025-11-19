from fastapi import APIRouter, UploadFile, File, HTTPException
from pathlib import Path
import shutil
from app.config import logger, UPLOAD_DIR
from app.models import DocumentUploadResponse
from app.services.document_processor import DocumentProcessor
from app.services.vector_store import VectorStore

router = APIRouter(prefix="/documents", tags=["documents"])

# Initialize services
doc_processor = DocumentProcessor()
vector_store = VectorStore()

@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(file: UploadFile = File(...)):
    """
    Upload a document, process it, and store in vector database
    """
    logger.info(f"Received document upload request: {file.filename}")

    # Validate file type
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in doc_processor.supported_formats:
        logger.error(f"Unsupported file format: {file_ext}")
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format. Supported: {doc_processor.supported_formats}"
        )

    try:
        # Save uploaded file
        file_path = UPLOAD_DIR / file.filename
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        logger.info(f"File saved to {file_path}")

        # Process document
        document_id, chunks = doc_processor.process_document(str(file_path))

        # Add to vector store
        chunks_added = vector_store.add_chunks(chunks)

        logger.info(f"Document {document_id} processed successfully: {chunks_added} chunks")

        return DocumentUploadResponse(
            success=True,
            message="Document uploaded and processed successfully",
            document_id=document_id,
            chunks_created=chunks_added
        )

    except Exception as e:
        logger.error(f"Error processing document: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing document: {str(e)}")

@router.get("/stats")
async def get_stats():
    """Get vector store statistics"""
    logger.info("Fetching vector store statistics")
    try:
        stats = vector_store.get_collection_stats()
        return stats
    except Exception as e:
        logger.error(f"Error fetching stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{document_id}")
async def delete_document(document_id: str):
    """Delete a document from vector store"""
    logger.info(f"Request to delete document: {document_id}")
    try:
        success = vector_store.delete_document(document_id)
        if success:
            return {"success": True, "message": f"Document {document_id} deleted"}
        else:
            raise HTTPException(status_code=404, detail="Document not found")
    except Exception as e:
        logger.error(f"Error deleting document: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
