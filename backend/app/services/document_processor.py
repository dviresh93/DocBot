import os
import uuid
from pathlib import Path
from typing import List, Dict, Any
import PyPDF2
import docx
from app.config import logger, CHUNK_SIZE, CHUNK_OVERLAP

class DocumentProcessor:
    """Handles document loading and semantic chunking"""

    def __init__(self):
        self.supported_formats = ['.pdf', '.txt', '.docx', '.md']
        logger.info("DocumentProcessor initialized")

    def extract_text(self, file_path: str) -> str:
        """Extract text from various document formats"""
        file_ext = Path(file_path).suffix.lower()
        logger.info(f"Extracting text from {file_path} (format: {file_ext})")

        try:
            if file_ext == '.pdf':
                return self._extract_from_pdf(file_path)
            elif file_ext == '.txt' or file_ext == '.md':
                return self._extract_from_txt(file_path)
            elif file_ext == '.docx':
                return self._extract_from_docx(file_path)
            else:
                raise ValueError(f"Unsupported file format: {file_ext}")
        except Exception as e:
            logger.error(f"Error extracting text from {file_path}: {str(e)}")
            raise

    def _extract_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF"""
        text = ""
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page_num, page in enumerate(pdf_reader.pages):
                text += page.extract_text()
                logger.debug(f"Extracted text from page {page_num + 1}")
        return text

    def _extract_from_txt(self, file_path: str) -> str:
        """Extract text from TXT/MD files"""
        with open(file_path, 'r', encoding='utf-8') as file:
            return file.read()

    def _extract_from_docx(self, file_path: str) -> str:
        """Extract text from DOCX"""
        doc = docx.Document(file_path)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        return text

    def semantic_chunk(self, text: str, document_id: str) -> List[Dict[str, Any]]:
        """
        Perform semantic chunking on text
        Creates chunks with overlap and preserves context
        """
        logger.info(f"Starting semantic chunking for document {document_id}")

        # Split by sentences first to preserve semantic boundaries
        sentences = self._split_into_sentences(text)
        chunks = []
        current_chunk = []
        current_length = 0

        for sentence in sentences:
            sentence_length = len(sentence.split())

            # If adding this sentence exceeds chunk size, save current chunk
            if current_length + sentence_length > CHUNK_SIZE and current_chunk:
                chunk_text = " ".join(current_chunk)
                chunks.append({
                    "chunk_id": str(uuid.uuid4()),
                    "document_id": document_id,
                    "content": chunk_text,
                    "chunk_index": len(chunks),
                    "word_count": current_length
                })

                # Create overlap by keeping last few sentences
                overlap_sentences = current_chunk[-3:] if len(current_chunk) > 3 else current_chunk
                current_chunk = overlap_sentences
                current_length = sum(len(s.split()) for s in current_chunk)

            current_chunk.append(sentence)
            current_length += sentence_length

        # Add the last chunk
        if current_chunk:
            chunk_text = " ".join(current_chunk)
            chunks.append({
                "chunk_id": str(uuid.uuid4()),
                "document_id": document_id,
                "content": chunk_text,
                "chunk_index": len(chunks),
                "word_count": current_length
            })

        logger.info(f"Created {len(chunks)} chunks for document {document_id}")
        return chunks

    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences for semantic chunking"""
        # Simple sentence splitter (can be enhanced with nltk or spacy)
        import re
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]

    def process_document(self, file_path: str) -> tuple[str, List[Dict[str, Any]]]:
        """
        Process a document: extract text and create semantic chunks
        Returns: (document_id, chunks)
        """
        document_id = str(uuid.uuid4())
        logger.info(f"Processing document {file_path} with ID {document_id}")

        # Extract text
        text = self.extract_text(file_path)
        logger.info(f"Extracted {len(text)} characters from document")

        # Create semantic chunks
        chunks = self.semantic_chunk(text, document_id)

        logger.info(f"Document processing complete: {len(chunks)} chunks created")
        return document_id, chunks
