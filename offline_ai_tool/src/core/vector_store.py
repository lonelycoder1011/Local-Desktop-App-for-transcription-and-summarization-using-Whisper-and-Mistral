"""Comprehensive vector store implementation using FAISS.

This module provides advanced vector storage and similarity search capabilities including:
- Document embedding storage and indexing using FAISS
- Efficient similarity search with multiple algorithms
- Index persistence and loading with metadata preservation
- Metadata association and multi-field search capabilities
- Index optimization for large document collections
- Incremental index updates and batch operations
- Search result ranking and filtering
- Memory usage optimization and performance monitoring
"""

import logging
import time
import pickle
import json
import threading
from typing import Optional, Dict, Any, List, Tuple, Union
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
import numpy as np
from collections import defaultdict

# Third-party imports with fallbacks
try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    logging.warning("FAISS not available. Vector store functionality will be limited.")

# Project imports
from src.models.embedding_handler import EmbeddingHandler, SimilarityMetric
from config.settings import Settings

logger = logging.getLogger(__name__)


class IndexType(Enum):
    """Supported FAISS index types."""
    FLAT = "Flat"  # Exact search, slower but accurate
    IVF_FLAT = "IVF_Flat"  # Inverted file with flat quantizer
    IVF_PQ = "IVF_PQ"  # Inverted file with product quantization
    HNSW = "HNSW"  # Hierarchical Navigable Small World graphs
    LSH = "LSH"  # Locality Sensitive Hashing


class SearchMode(Enum):
    """Search modes for different use cases."""
    EXACT = "exact"  # Exact similarity search
    APPROXIMATE = "approximate"  # Fast approximate search
    HYBRID = "hybrid"  # Combination of exact and approximate


@dataclass
class DocumentMetadata:
    """Container for document metadata."""
    doc_id: str
    title: str = ""
    content: str = ""
    source: str = ""
    timestamp: float = 0.0
    category: str = ""
    tags: List[str] = field(default_factory=list)
    custom_fields: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SearchResult:
    """Container for search results."""
    doc_id: str
    content: str
    similarity_score: float
    metadata: DocumentMetadata
    rank: int = 0


@dataclass
class IndexStats:
    """Container for index statistics."""
    total_documents: int = 0
    index_size_mb: float = 0.0
    embedding_dimension: int = 0
    index_type: str = ""
    last_updated: float = 0.0
    search_count: int = 0
    average_search_time: float = 0.0


class VectorStoreError(Exception):
    """Custom exception for vector store errors."""
    pass


class VectorStore:
    """Comprehensive vector store using FAISS for efficient similarity search.
    
    This class provides advanced document storage and retrieval capabilities with
    support for large-scale collections, multiple index types, and rich metadata.
    """
    
    def __init__(self, embedding_handler: Optional[EmbeddingHandler] = None,
                 index_type: IndexType = IndexType.FLAT,
                 settings: Optional[Settings] = None):
        """Initialize the vector store.
        
        Args:
            embedding_handler: Handler for generating embeddings
            index_type: Type of FAISS index to use
            settings: Settings instance for configuration
        """
        if not FAISS_AVAILABLE:
            raise VectorStoreError("FAISS is not available. Please install faiss-cpu or faiss-gpu.")
        
        self.settings = settings or Settings()
        self.embedding_handler = embedding_handler or EmbeddingHandler()
        self.index_type = index_type
        
        # FAISS index and related structures
        self.index: Optional[faiss.Index] = None
        self.dimension: int = 0
        
        # Document storage
        self.documents: Dict[str, str] = {}  # doc_id -> content
        self.metadata: Dict[str, DocumentMetadata] = {}  # doc_id -> metadata
        self.id_to_index: Dict[str, int] = {}  # doc_id -> faiss index position
        self.index_to_id: Dict[int, str] = {}  # faiss index position -> doc_id
        
        # Performance tracking
        self.stats = IndexStats()
        self.search_times: List[float] = []
        
        # Thread safety
        self.lock = threading.RLock()
        
        # Index parameters
        self.index_params = {
            IndexType.FLAT: {},
            IndexType.IVF_FLAT: {"nlist": 100},
            IndexType.IVF_PQ: {"nlist": 100, "m": 8, "nbits": 8},
            IndexType.HNSW: {"M": 16, "efConstruction": 200, "efSearch": 50},
            IndexType.LSH: {"nbits": 64}
        }
        
        logger.info(f"VectorStore initialized with {index_type.value} index")
    
    def _ensure_embedding_handler_loaded(self):
        """Ensure embedding handler has a loaded model."""
        if not self.embedding_handler.model:
            success = self.embedding_handler.load_model()
            if not success:
                raise VectorStoreError("Failed to load embedding model")
    
    def _create_index(self, dimension: int) -> faiss.Index:
        """Create a FAISS index based on the specified type.
        
        Args:
            dimension: Embedding dimension
            
        Returns:
            Configured FAISS index
        """
        try:
            if self.index_type == IndexType.FLAT:
                index = faiss.IndexFlatIP(dimension)  # Inner product for cosine similarity
                
            elif self.index_type == IndexType.IVF_FLAT:
                nlist = self.index_params[IndexType.IVF_FLAT]["nlist"]
                quantizer = faiss.IndexFlatIP(dimension)
                index = faiss.IndexIVFFlat(quantizer, dimension, nlist)
                
            elif self.index_type == IndexType.IVF_PQ:
                params = self.index_params[IndexType.IVF_PQ]
                nlist = params["nlist"]
                m = params["m"]
                nbits = params["nbits"]
                quantizer = faiss.IndexFlatIP(dimension)
                index = faiss.IndexIVFPQ(quantizer, dimension, nlist, m, nbits)
                
            elif self.index_type == IndexType.HNSW:
                params = self.index_params[IndexType.HNSW]
                M = params["M"]
                index = faiss.IndexHNSWFlat(dimension, M)
                index.hnsw.efConstruction = params["efConstruction"]
                index.hnsw.efSearch = params["efSearch"]
                
            elif self.index_type == IndexType.LSH:
                nbits = self.index_params[IndexType.LSH]["nbits"]
                index = faiss.IndexLSH(dimension, nbits)
                
            else:
                raise VectorStoreError(f"Unsupported index type: {self.index_type}")
            
            logger.info(f"Created {self.index_type.value} index with dimension {dimension}")
            return index
            
        except Exception as e:
            raise VectorStoreError(f"Failed to create index: {e}")
    
    def add_documents(self, texts: List[str], 
                     metadatas: Optional[List[Dict[str, Any]]] = None,
                     doc_ids: Optional[List[str]] = None) -> List[str]:
        """Add documents to the vector store.
        
        Args:
            texts: List of text documents
            metadatas: Optional list of metadata dictionaries
            doc_ids: Optional list of document IDs
            
        Returns:
            List of assigned document IDs
        """
        if not texts:
            return []
        
        try:
            with self.lock:
                self._ensure_embedding_handler_loaded()
                
                # Generate embeddings
                embedding_result = self.embedding_handler.encode_texts(texts)
                embeddings = embedding_result.embeddings
                
                if embeddings.size == 0:
                    raise VectorStoreError("Failed to generate embeddings")
                
                # Initialize index if needed
                if self.index is None:
                    self.dimension = embeddings.shape[1]
                    self.index = self._create_index(self.dimension)
                    self.stats.embedding_dimension = self.dimension
                    self.stats.index_type = self.index_type.value
                
                # Normalize embeddings for cosine similarity
                faiss.normalize_L2(embeddings)
                
                # Generate document IDs if not provided
                if doc_ids is None:
                    doc_ids = [f"doc_{len(self.documents) + i}" for i in range(len(texts))]
                
                # Prepare metadata
                if metadatas is None:
                    metadatas = [{}] * len(texts)
                
                # Store documents and metadata
                assigned_ids = []
                start_index = self.index.ntotal
                
                for i, (text, metadata_dict, doc_id) in enumerate(zip(texts, metadatas, doc_ids)):
                    # Create metadata object
                    metadata = DocumentMetadata(
                        doc_id=doc_id,
                        content=text,
                        timestamp=time.time(),
                        **metadata_dict
                    )
                    
                    # Store in internal structures
                    self.documents[doc_id] = text
                    self.metadata[doc_id] = metadata
                    
                    index_pos = start_index + i
                    self.id_to_index[doc_id] = index_pos
                    self.index_to_id[index_pos] = doc_id
                    
                    assigned_ids.append(doc_id)
                
                # Add to FAISS index
                if hasattr(self.index, 'train') and not self.index.is_trained:
                    self.index.train(embeddings)
                
                self.index.add(embeddings)
                
                # Update statistics
                self.stats.total_documents = len(self.documents)
                self.stats.last_updated = time.time()
                
                logger.info(f"Added {len(texts)} documents to vector store")
                return assigned_ids
                
        except Exception as e:
            logger.error(f"Error adding documents: {e}")
            raise VectorStoreError(f"Failed to add documents: {e}")
    
    def search_similar(self, query: str, k: int = 5, 
                      search_mode: SearchMode = SearchMode.EXACT,
                      filter_metadata: Optional[Dict[str, Any]] = None) -> List[SearchResult]:
        """Search for similar documents.
        
        Args:
            query: Search query text
            k: Number of similar documents to return
            search_mode: Search mode (exact, approximate, hybrid)
            filter_metadata: Optional metadata filters
            
        Returns:
            List of SearchResult objects
        """
        if not query or self.index is None or self.index.ntotal == 0:
            return []
        
        try:
            with self.lock:
                start_time = time.time()
                
                self._ensure_embedding_handler_loaded()
                
                # Generate query embedding
                embedding_result = self.embedding_handler.encode_single_text(query)
                query_embedding = embedding_result.embeddings
                
                if query_embedding.size == 0:
                    return []
                
                # Normalize query embedding
                faiss.normalize_L2(query_embedding)
                
                # Perform search
                scores, indices = self.index.search(query_embedding, k)
                
                # Process results
                results = []
                for i, (score, idx) in enumerate(zip(scores[0], indices[0])):
                    if idx == -1:  # Invalid index
                        continue
                    
                    doc_id = self.index_to_id.get(idx)
                    if not doc_id:
                        continue
                    
                    content = self.documents.get(doc_id, "")
                    metadata = self.metadata.get(doc_id)
                    
                    if not metadata:
                        continue
                    
                    # Apply metadata filters
                    if filter_metadata and not self._matches_filter(metadata, filter_metadata):
                        continue
                    
                    result = SearchResult(
                        doc_id=doc_id,
                        content=content,
                        similarity_score=float(score),
                        metadata=metadata,
                        rank=i + 1
                    )
                    results.append(result)
                
                # Update statistics
                search_time = time.time() - start_time
                self.search_times.append(search_time)
                self.stats.search_count += 1
                
                # Keep only last 100 search times for average calculation
                if len(self.search_times) > 100:
                    self.search_times = self.search_times[-100:]
                
                self.stats.average_search_time = sum(self.search_times) / len(self.search_times)
                
                logger.debug(f"Search completed in {search_time:.3f}s, found {len(results)} results")
                return results
                
        except Exception as e:
            logger.error(f"Error searching documents: {e}")
            raise VectorStoreError(f"Failed to search documents: {e}")
    
    def search_by_embedding(self, query_embedding: np.ndarray, k: int = 5,
                           filter_metadata: Optional[Dict[str, Any]] = None) -> List[SearchResult]:
        """Search using a pre-computed embedding.
        
        Args:
            query_embedding: Pre-computed query embedding
            k: Number of similar documents to return
            filter_metadata: Optional metadata filters
            
        Returns:
            List of SearchResult objects
        """
        if query_embedding.size == 0 or self.index is None or self.index.ntotal == 0:
            return []
        
        try:
            with self.lock:
                start_time = time.time()
                
                # Ensure embedding is 2D and normalized
                if query_embedding.ndim == 1:
                    query_embedding = query_embedding.reshape(1, -1)
                
                faiss.normalize_L2(query_embedding)
                
                # Perform search
                scores, indices = self.index.search(query_embedding, k)
                
                # Process results (similar to search_similar)
                results = []
                for i, (score, idx) in enumerate(zip(scores[0], indices[0])):
                    if idx == -1:
                        continue
                    
                    doc_id = self.index_to_id.get(idx)
                    if not doc_id:
                        continue
                    
                    content = self.documents.get(doc_id, "")
                    metadata = self.metadata.get(doc_id)
                    
                    if not metadata:
                        continue
                    
                    if filter_metadata and not self._matches_filter(metadata, filter_metadata):
                        continue
                    
                    result = SearchResult(
                        doc_id=doc_id,
                        content=content,
                        similarity_score=float(score),
                        metadata=metadata,
                        rank=i + 1
                    )
                    results.append(result)
                
                # Update statistics
                search_time = time.time() - start_time
                self.search_times.append(search_time)
                self.stats.search_count += 1
                self.stats.average_search_time = sum(self.search_times) / len(self.search_times)
                
                return results
                
        except Exception as e:
            logger.error(f"Error searching by embedding: {e}")
            raise VectorStoreError(f"Failed to search by embedding: {e}")
    
    def _matches_filter(self, metadata: DocumentMetadata, filters: Dict[str, Any]) -> bool:
        """Check if metadata matches the given filters.
        
        Args:
            metadata: Document metadata to check
            filters: Filter criteria
            
        Returns:
            True if metadata matches all filters
        """
        for key, value in filters.items():
            if hasattr(metadata, key):
                attr_value = getattr(metadata, key)
                
                if isinstance(value, list):
                    # Check if any of the filter values match
                    if attr_value not in value:
                        return False
                elif isinstance(value, str) and isinstance(attr_value, str):
                    # Case-insensitive string matching
                    if value.lower() not in attr_value.lower():
                        return False
                elif attr_value != value:
                    return False
            elif key in metadata.custom_fields:
                if metadata.custom_fields[key] != value:
                    return False
            else:
                return False
        
        return True
    
    def update_document(self, doc_id: str, text: Optional[str] = None,
                       metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Update an existing document.
        
        Args:
            doc_id: Document ID to update
            text: New text content (optional)
            metadata: New metadata (optional)
            
        Returns:
            True if document was updated successfully
        """
        if doc_id not in self.documents:
            return False
        
        try:
            with self.lock:
                updated = False
                
                # Update text content
                if text is not None:
                    self.documents[doc_id] = text
                    
                    # Re-generate embedding and update index
                    self._ensure_embedding_handler_loaded()
                    embedding_result = self.embedding_handler.encode_single_text(text)
                    new_embedding = embedding_result.embeddings
                    
                    if new_embedding.size > 0:
                        faiss.normalize_L2(new_embedding)
                        
                        # Get index position and update
                        index_pos = self.id_to_index[doc_id]
                        
                        # Note: FAISS doesn't support direct update, so we need to rebuild
                        # For now, we'll mark this as needing a rebuild
                        logger.warning(f"Document {doc_id} text updated, index rebuild recommended")
                    
                    updated = True
                
                # Update metadata
                if metadata is not None and doc_id in self.metadata:
                    current_metadata = self.metadata[doc_id]
                    
                    # Update fields
                    for key, value in metadata.items():
                        if hasattr(current_metadata, key):
                            setattr(current_metadata, key, value)
                        else:
                            current_metadata.custom_fields[key] = value
                    
                    current_metadata.timestamp = time.time()
                    updated = True
                
                if updated:
                    self.stats.last_updated = time.time()
                    logger.info(f"Updated document {doc_id}")
                
                return updated
                
        except Exception as e:
            logger.error(f"Error updating document {doc_id}: {e}")
            return False
    
    def remove_document(self, doc_id: str) -> bool:
        """Remove a document from the vector store.
        
        Args:
            doc_id: Document ID to remove
            
        Returns:
            True if document was removed successfully
        """
        if doc_id not in self.documents:
            return False
        
        try:
            with self.lock:
                # Remove from internal structures
                del self.documents[doc_id]
                del self.metadata[doc_id]
                
                # Note: FAISS doesn't support efficient removal
                # We mark this as needing a rebuild
                if doc_id in self.id_to_index:
                    index_pos = self.id_to_index[doc_id]
                    del self.id_to_index[doc_id]
                    del self.index_to_id[index_pos]
                
                self.stats.total_documents = len(self.documents)
                self.stats.last_updated = time.time()
                
                logger.info(f"Removed document {doc_id}, index rebuild recommended")
                return True
                
        except Exception as e:
            logger.error(f"Error removing document {doc_id}: {e}")
            return False
    
    def save_index(self, file_path: Path) -> bool:
        """Save the vector index and metadata to disk.
        
        Args:
            file_path: Path to save the index (without extension)
            
        Returns:
            True if index was saved successfully
        """
        if self.index is None:
            logger.warning("No index to save")
            return False
        
        try:
            with self.lock:
                file_path = Path(file_path)
                file_path.parent.mkdir(parents=True, exist_ok=True)
                
                # Save FAISS index
                index_file = file_path.with_suffix('.faiss')
                faiss.write_index(self.index, str(index_file))
                
                # Save metadata and mappings
                metadata_file = file_path.with_suffix('.metadata')
                metadata_dict = {
                    'documents': self.documents,
                    'metadata': {doc_id: {
                        'doc_id': meta.doc_id,
                        'title': meta.title,
                        'content': meta.content,
                        'source': meta.source,
                        'timestamp': meta.timestamp,
                        'category': meta.category,
                        'tags': meta.tags,
                        'custom_fields': meta.custom_fields
                    } for doc_id, meta in self.metadata.items()},
                    'id_to_index': self.id_to_index,
                    'index_to_id': self.index_to_id,
                    'dimension': self.dimension,
                    'index_type': self.index_type.value,
                    'stats': {
                        'total_documents': self.stats.total_documents,
                        'embedding_dimension': self.stats.embedding_dimension,
                        'index_type': self.stats.index_type,
                        'last_updated': self.stats.last_updated,
                        'search_count': self.stats.search_count,
                        'average_search_time': self.stats.average_search_time
                    }
                }
                
                with open(metadata_file, 'wb') as f:
                    pickle.dump(metadata_dict, f)
                
                # Calculate and update index size
                index_size_mb = index_file.stat().st_size / (1024 * 1024)
                metadata_size_mb = metadata_file.stat().st_size / (1024 * 1024)
                self.stats.index_size_mb = index_size_mb + metadata_size_mb
                
                logger.info(f"Saved index to {file_path} ({self.stats.index_size_mb:.2f} MB)")
                return True
                
        except Exception as e:
            logger.error(f"Error saving index: {e}")
            return False
    
    def load_index(self, file_path: Path) -> bool:
        """Load the vector index and metadata from disk.
        
        Args:
            file_path: Path to load the index from (without extension)
            
        Returns:
            True if index was loaded successfully
        """
        try:
            with self.lock:
                file_path = Path(file_path)
                index_file = file_path.with_suffix('.faiss')
                metadata_file = file_path.with_suffix('.metadata')
                
                if not index_file.exists() or not metadata_file.exists():
                    logger.error(f"Index files not found: {file_path}")
                    return False
                
                # Load FAISS index
                self.index = faiss.read_index(str(index_file))
                
                # Load metadata and mappings
                with open(metadata_file, 'rb') as f:
                    metadata_dict = pickle.load(f)
                
                self.documents = metadata_dict['documents']
                self.id_to_index = metadata_dict['id_to_index']
                self.index_to_id = metadata_dict['index_to_id']
                self.dimension = metadata_dict['dimension']
                
                # Reconstruct metadata objects
                self.metadata = {}
                for doc_id, meta_dict in metadata_dict['metadata'].items():
                    self.metadata[doc_id] = DocumentMetadata(**meta_dict)
                
                # Load statistics
                stats_dict = metadata_dict.get('stats', {})
                self.stats.total_documents = stats_dict.get('total_documents', len(self.documents))
                self.stats.embedding_dimension = stats_dict.get('embedding_dimension', self.dimension)
                self.stats.index_type = stats_dict.get('index_type', self.index_type.value)
                self.stats.last_updated = stats_dict.get('last_updated', 0.0)
                self.stats.search_count = stats_dict.get('search_count', 0)
                self.stats.average_search_time = stats_dict.get('average_search_time', 0.0)
                
                # Calculate index size
                index_size_mb = index_file.stat().st_size / (1024 * 1024)
                metadata_size_mb = metadata_file.stat().st_size / (1024 * 1024)
                self.stats.index_size_mb = index_size_mb + metadata_size_mb
                
                logger.info(f"Loaded index from {file_path} with {self.stats.total_documents} documents")
                return True
                
        except Exception as e:
            logger.error(f"Error loading index: {e}")
            return False
    
    def optimize_index(self) -> bool:
        """Optimize the index for better search performance.
        
        Returns:
            True if optimization was successful
        """
        if self.index is None or self.index.ntotal == 0:
            return False
        
        try:
            with self.lock:
                # For IVF indices, we can train with current data
                if hasattr(self.index, 'train') and not self.index.is_trained:
                    # Get all embeddings
                    all_embeddings = []
                    for doc_id in self.documents.keys():
                        embedding_result = self.embedding_handler.encode_single_text(self.documents[doc_id])
                        if embedding_result.embeddings.size > 0:
                            all_embeddings.append(embedding_result.embeddings.flatten())
                    
                    if all_embeddings:
                        embeddings_array = np.vstack(all_embeddings)
                        faiss.normalize_L2(embeddings_array)
                        self.index.train(embeddings_array)
                        logger.info("Index training completed")
                
                # For HNSW, we can adjust search parameters
                if self.index_type == IndexType.HNSW and hasattr(self.index, 'hnsw'):
                    # Optimize search parameters based on index size
                    if self.index.ntotal > 10000:
                        self.index.hnsw.efSearch = 100
                    elif self.index.ntotal > 1000:
                        self.index.hnsw.efSearch = 50
                    else:
                        self.index.hnsw.efSearch = 32
                
                logger.info("Index optimization completed")
                return True
                
        except Exception as e:
            logger.error(f"Error optimizing index: {e}")
            return False
    
    def get_document(self, doc_id: str) -> Optional[Tuple[str, DocumentMetadata]]:
        """Get a document by ID.
        
        Args:
            doc_id: Document ID
            
        Returns:
            Tuple of (content, metadata) or None if not found
        """
        with self.lock:
            if doc_id in self.documents and doc_id in self.metadata:
                return self.documents[doc_id], self.metadata[doc_id]
            return None
    
    def list_documents(self, limit: Optional[int] = None, 
                      offset: int = 0) -> List[Tuple[str, DocumentMetadata]]:
        """List documents in the store.
        
        Args:
            limit: Maximum number of documents to return
            offset: Number of documents to skip
            
        Returns:
            List of (doc_id, metadata) tuples
        """
        with self.lock:
            doc_ids = list(self.documents.keys())[offset:]
            if limit:
                doc_ids = doc_ids[:limit]
            
            return [(doc_id, self.metadata[doc_id]) for doc_id in doc_ids if doc_id in self.metadata]
    
    def get_stats(self) -> IndexStats:
        """Get index statistics.
        
        Returns:
            IndexStats object with current statistics
        """
        with self.lock:
            return IndexStats(
                total_documents=self.stats.total_documents,
                index_size_mb=self.stats.index_size_mb,
                embedding_dimension=self.stats.embedding_dimension,
                index_type=self.stats.index_type,
                last_updated=self.stats.last_updated,
                search_count=self.stats.search_count,
                average_search_time=self.stats.average_search_time
            )
    
    def clear(self) -> bool:
        """Clear all documents and reset the index.
        
        Returns:
            True if cleared successfully
        """
        try:
            with self.lock:
                self.index = None
                self.dimension = 0
                self.documents.clear()
                self.metadata.clear()
                self.id_to_index.clear()
                self.index_to_id.clear()
                self.search_times.clear()
                
                self.stats = IndexStats()
                
                logger.info("Vector store cleared")
                return True
                
        except Exception as e:
            logger.error(f"Error clearing vector store: {e}")
            return False
    
    def rebuild_index(self) -> bool:
        """Rebuild the entire index from stored documents.
        
        Returns:
            True if rebuild was successful
        """
        if not self.documents:
            return False
        
        try:
            with self.lock:
                logger.info("Rebuilding index...")
                
                # Store current documents and metadata
                docs = list(self.documents.items())
                metas = {doc_id: meta for doc_id, meta in self.metadata.items()}
                
                # Clear current index
                self.index = None
                self.id_to_index.clear()
                self.index_to_id.clear()
                
                # Re-add all documents
                texts = [content for _, content in docs]
                doc_ids = [doc_id for doc_id, _ in docs]
                metadatas = [metas[doc_id].__dict__ for doc_id in doc_ids]
                
                # Remove doc_id from metadata to avoid duplication
                for meta in metadatas:
                    meta.pop('doc_id', None)
                
                self.add_documents(texts, metadatas, doc_ids)
                
                logger.info(f"Index rebuilt with {len(docs)} documents")
                return True
                
        except Exception as e:
            logger.error(f"Error rebuilding index: {e}")
            return False
    
    def store_document(self, text: str, metadata: Optional[Dict[str, Any]] = None, doc_id: Optional[str] = None) -> str:
        """Store a single document (wrapper for add_documents)."""
        doc_ids = self.add_documents([text], [metadata] if metadata else None, [doc_id] if doc_id else None)
        return doc_ids[0] if doc_ids else ""
    
    def similarity_search(self, query: str, k: int = 5) -> List[SearchResult]:
        """Similarity search wrapper for search_similar."""
        return self.search_similar(query, k)

    def get_capabilities(self) -> Dict[str, bool]:
        """Get current vector store capabilities.
        
        Returns:
            Dictionary of capability flags
        """
        return {
            'faiss_available': FAISS_AVAILABLE,
            'index_loaded': self.index is not None,
            'has_documents': len(self.documents) > 0,
            'can_search': self.index is not None and self.index.ntotal > 0,
            'can_add_documents': True,
            'can_update_documents': True,
            'can_remove_documents': True,
            'can_save_load': True,
            'can_optimize': True
        }
    
    def __len__(self) -> int:
        """Get the number of documents in the store."""
        return len(self.documents)
    
    def __contains__(self, doc_id: str) -> bool:
        """Check if a document ID exists in the store."""
        return doc_id in self.documents
    
    def __del__(self):
        """Destructor."""
        try:
            # Clean up resources
            self.index = None
        except Exception:
            pass
