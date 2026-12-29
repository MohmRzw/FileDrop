import os,tempfile
from pathlib import Path
from unittest.mock import patch
import update_host as u
rows=[dict(tag_name='v'+v,published_at='2026-12-29') for v in ['1.1.2','1.1.1','1.1.0','1.0.15']]
with tempfile.TemporaryDirectory() as tmp,patch.object(u,'catalog',return_value=rows):
    u.ROOT=Path(tmp)
    assert not u.choose('v1.1.0','0')
    assert not u.choose('v1.1.0','v1.1.0')
    assert u.choose('v1.1.0','2')=='v1.1.1'
    for bad in ('v1.0.15','999','v1.1.9','v1.1.1-beta'):
        try:u.choose('v1.1.0',bad)
        except ValueError:pass
        else:raise AssertionError(bad)
print('PASS version selection')
