import pytest
import hashlib
from track2 import stage_a_ast

def test_lineage_id_computation():
    body1 = """def hello():
    # This is a comment
    print('hello')
    """
    body2 = """def hello():
    print('hello')
    """
    
    id1 = stage_a_ast.compute_lineage_id(body1)
    id2 = stage_a_ast.compute_lineage_id(body2)
    
    assert id1 == id2
    assert len(id1) == 64 # SHA-256

def test_change_significance():
    import config
    
    # Mocking significance logic
    total = 10
    changed = 5
    threshold = config.CHANGE_SIGNIFICANCE_THRESHOLD
    
    assert (changed / total) > threshold
