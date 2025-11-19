import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any
from app.config import logger, CHROMA_DIR, TOP_K_RESULTS

class VectorStore:
    """Manages vector database operations using ChromaDB"""

    def __init__(self):
        logger.info(f"Initializing ChromaDB at {CHROMA_DIR}")

        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=str(CHROMA_DIR),
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )

        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name="documents",
            metadata={"hnsw:space": "cosine"}
        )

        logger.info("VectorStore initialized successfully")

    def add_chunks(self, chunks: List[Dict[str, Any]]) -> int:
        """Add document chunks to vector store"""
        logger.info(f"Adding {len(chunks)} chunks to vector store")

        try:
            # Prepare data for ChromaDB
            ids = [chunk["chunk_id"] for chunk in chunks]
            documents = [chunk["content"] for chunk in chunks]
            metadatas = [
                {
                    "document_id": chunk["document_id"],
                    "chunk_index": chunk["chunk_index"],
                    "word_count": chunk["word_count"]
                }
                for chunk in chunks
            ]

            # Add to collection
            self.collection.add(
                ids=ids,
                documents=documents,
                metadatas=metadatas
            )

            logger.info(f"Successfully added {len(chunks)} chunks to vector store")
            return len(chunks)

        except Exception as e:
            logger.error(f"Error adding chunks to vector store: {str(e)}")
            raise

    def query(self, query_text: str, n_results: int = TOP_K_RESULTS) -> List[Dict[str, Any]]:
        """Query vector store for relevant chunks"""
        logger.info(f"Querying vector store: '{query_text[:100]}...' (top {n_results} results)")

        try:
            import time
            start_time = time.time()

            results = self.collection.query(
                query_texts=[query_text],
                n_results=n_results,
                include=["documents", "metadatas", "distances"]
            )

            query_time = time.time() - start_time

            # Format results
            retrieved_chunks = []
            if results["documents"] and results["documents"][0]:
                for i, doc in enumerate(results["documents"][0]):
                    chunk = {
                        "content": doc,
                        "metadata": results["metadatas"][0][i],
                        "relevance_score": 1 - results["distances"][0][i]  # Convert distance to similarity
                    }
                    retrieved_chunks.append(chunk)
                    logger.debug(
                        f"Chunk {i+1}: score={chunk['relevance_score']:.3f}, "
                        f"doc_id={chunk['metadata'].get('document_id')}, "
                        f"words={chunk['metadata'].get('word_count')}"
                    )

            logger.info(
                f"Retrieved {len(retrieved_chunks)} chunks from vector store in {query_time:.3f}s"
            )
            if retrieved_chunks:
                avg_score = sum(c["relevance_score"] for c in retrieved_chunks) / len(retrieved_chunks)
                logger.info(f"Average relevance score: {avg_score:.3f}")

            return retrieved_chunks

        except Exception as e:
            logger.error(f"Error querying vector store: {str(e)}")
            raise

    def delete_document(self, document_id: str) -> bool:
        """Delete all chunks for a specific document"""
        logger.info(f"Deleting document {document_id} from vector store")

        try:
            # Query all chunks for this document
            results = self.collection.get(
                where={"document_id": document_id}
            )

            if results["ids"]:
                self.collection.delete(ids=results["ids"])
                logger.info(f"Deleted {len(results['ids'])} chunks for document {document_id}")
                return True
            else:
                logger.warning(f"No chunks found for document {document_id}")
                return False

        except Exception as e:
            logger.error(f"Error deleting document: {str(e)}")
            raise

    def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the vector store"""
        try:
            count = self.collection.count()
            return {
                "total_chunks": count,
                "collection_name": self.collection.name
            }
        except Exception as e:
            logger.error(f"Error getting collection stats: {str(e)}")
            return {"error": str(e)}

    def health_check(self) -> bool:
        """Check if vector store is operational"""
        try:
            self.collection.count()
            return True
        except Exception as e:
            logger.error(f"VectorStore health check failed: {str(e)}")
            return False
