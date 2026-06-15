import pytest
import config

def test_confidence_decay():
    base = config.HOP_DECAY_BASE
    hops = 2
    decayed = base ** hops
    
    assert decayed == pytest.approx(0.81)
