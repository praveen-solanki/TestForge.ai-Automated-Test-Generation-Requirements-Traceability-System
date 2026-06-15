import pytest
from bridge import stage_bridge

def test_similarity_threshold():
    import config
    
    sim = 0.5
    threshold = config.SIMILARITY_GROUNDING_THRESHOLD
    
    assert sim < threshold
