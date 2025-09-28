#!/usr/bin/env python3
"""
Test script to ingest sample documents and test hybrid search
"""
import asyncio
from rag.retriever import HybridRetriever

async def test_hybrid_search_with_sample_data():
    """Test hybrid search with sample documents"""
    
    # Sample geotechnical documents
    sample_docs = [
        {
            "text": "Bearing capacity is the capacity of soil to support the loads applied to the ground. The bearing capacity of soil is the maximum average contact pressure between the foundation and the soil which should not produce shear failure in the soil.",
            "metadata": {"source": "bearing_capacity_theory.pdf", "type": "theory"}
        },
        {
            "text": "Settlement analysis involves calculating the amount of deformation that occurs in soil when subjected to loading. Total settlement consists of immediate settlement and consolidation settlement.",
            "metadata": {"source": "settlement_analysis.pdf", "type": "calculation"}
        },
        {
            "text": "Terzaghi's bearing capacity equation is given by: q_ult = c*N_c + γ*D_f*N_q + 0.5*γ*B*N_γ. Where N_c, N_q, and N_γ are bearing capacity factors.",
            "metadata": {"source": "terzaghi_equations.pdf", "type": "formula"}
        },
        {
            "text": "Soil shear strength parameters include cohesion (c) and angle of internal friction (φ). These parameters are essential for slope stability analysis and foundation design.",
            "metadata": {"source": "soil_mechanics.pdf", "type": "parameters"}
        },
        {
            "text": "Consolidation is the process by which soils decrease in volume due to the application of load. Primary consolidation occurs due to pore water pressure dissipation.",
            "metadata": {"source": "consolidation_theory.pdf", "type": "process"}
        }
    ]
    
    # Initialize retriever
    retriever = HybridRetriever()
    
    print("🔄 Adding sample documents to test hybrid search...")
    
    # Add documents (this would normally be done through the ingestion process)
    from llama_index.core import Document
    from llama_index.core.node_parser import SimpleNodeParser
    
    # Convert to LlamaIndex documents
    documents = []
    for doc in sample_docs:
        document = Document(
            text=doc["text"],
            metadata=doc["metadata"]
        )
        documents.append(document)
    
    # Parse into nodes
    parser = SimpleNodeParser.from_defaults(chunk_size=500, chunk_overlap=50)
    nodes = parser.get_nodes_from_documents(documents)
    
    # Insert nodes into the index
    retriever.index.insert_nodes(nodes)
    
    print(f"✅ Added {len(nodes)} nodes to the index")
    
    # Test different types of queries
    test_queries = [
        "bearing capacity formula",  # Should match formula content via BM25
        "settlement deformation",    # Should match settlement content
        "Terzaghi equation",        # Specific term matching
        "soil shear strength",      # General topic matching
        "consolidation process"     # Process description
    ]
    
    print("\n🔍 Testing hybrid search with different queries...")
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n--- Test {i}: '{query}' ---")
        
        results = await retriever.search_documents(query, top_k=3)
        
        if results:
            for j, result in enumerate(results, 1):
                print(f"  {j}. Score: {result.score:.4f}")
                print(f"     Source: {result.source}")
                print(f"     Text: {result.text[:100]}...")
        else:
            print("  No results found")
    
    # Test the hybrid search functionality endpoint
    print("\n🧪 Testing hybrid search functionality...")
    test_results = await retriever.test_hybrid_search_functionality()
    
    print(f"✅ Hybrid Search Status:")
    print(f"   - Enabled: {test_results['hybrid_enabled']}")
    print(f"   - Alpha (balance): {test_results['alpha']}")
    print(f"   - Fusion method: {test_results['fusion_method']}")
    print(f"   - Collection vectors: {test_results['collection_info']['vectors_count']}")
    print(f"   - Has sparse vectors: {test_results['collection_info']['has_sparse_vectors']}")
    
    if test_results.get('test_query_results'):
        qr = test_results['test_query_results']
        print(f"   - Test query: '{qr['query']}'")
        print(f"   - Results found: {qr['results_count']}")
        print(f"   - Top scores: {qr['top_scores']}")

if __name__ == "__main__":
    asyncio.run(test_hybrid_search_with_sample_data())