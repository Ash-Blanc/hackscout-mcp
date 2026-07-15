from app.services.embeddings import cosine_similarity, embed_text, jaccard_overlap


def test_similar_texts_have_higher_similarity():
    a = embed_text("MCP agent hackathon fit scoring competitor gallery")
    b = embed_text("hackathon intelligence MCP agents and public galleries")
    c = embed_text("solidity defi yield farming protocol")
    assert cosine_similarity(a, b) > cosine_similarity(a, c)


def test_jaccard():
    assert jaccard_overlap(["ai", "mcp"], ["mcp", "tools"]) == 1 / 3
