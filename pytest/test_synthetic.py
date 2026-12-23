import os
import pathlib
import pytest
MODE=os.environ['TEN_MODE']
def record(name,event):
    with pathlib.Path(os.environ['TEN_LEDGER']).open('a',encoding='utf-8') as f:
        f.write(f'{name}:{event}\n')
def test_a():
    record('test_a','start')
    assert 2+2==4
    record('test_a','pass')
@pytest.mark.skipif(MODE=='skip',reason='synthetic')
@pytest.mark.xfail(MODE=='xfail',reason='synthetic',strict=True)
def test_b():
    record('test_b','start')
    assert MODE not in ('xfail','fail')
    record('test_b','pass')
def test_c():
    record('test_c','start')
    assert 3+3==6
    record('test_c','pass')
