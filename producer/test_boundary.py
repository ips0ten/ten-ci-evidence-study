import os
from pathlib import Path
import pytest
def record(n,s):
    with Path(os.environ['TEN_LEDGER']).open('a', encoding='utf-8') as f:
        f.write(f'{n}:{s}\n')
def test_a():
    record('test_a','start')
    assert 3*3==9
    record('test_a','pass')
@pytest.mark.skipif(os.environ['TEN_MODE']=='skip',reason='controlled fixture')
def test_b():
    record('test_b','start')
    assert len('ten')==3
    record('test_b','pass')
def test_c():
    record('test_c','start')
    assert 2**3==8
    record('test_c','pass')
