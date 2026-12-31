#!/usr/bin/env python3
"""Static content smoke checks; deliberately dependency-free."""
import sys,json,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
folder=Path(sys.argv[1]) if len(sys.argv)>1 else root
html=(folder/'index.html').read_text(encoding='utf-8')
assert '<title>Kinetic Robotics Studio</title>' in html
assert '<main ' in html
assert 'window.KINETIC_CONTENT=' in html
assert 'window.KINETIC_VIDEOS=' in html
assert 'window.KINETIC_CONTENT=__CONTENT__' not in html
assert len(html)>500_000
assert 'window.KineticAtlas' in html and 'window.kineticWorkcell' in html
assert 'window.KineticHandoff' in html and 'ka-img-hero' in html
guide = json.JSONDecoder().raw_decode(html.split('window.KINETIC_CONTENT=',1)[1])[0]['fieldGuide']
groups = guide['groups']
assert len(groups)==150 and len(set(g['sector'] for g in groups))==30
assert all(len(g['tasks'])==10 and all(g[key].strip() for key in
           ['sector','group','robot','sensor','workflow','stop','metric']) for g in groups)
assert len({t.casefold().strip() for g in groups for t in g['tasks']})==1500
assert len(guide['lessons'])==20 and len(guide['profiles'])==27
assert all(p['url'].startswith('https://') for p in guide['profiles']+guide['lessons'])
print('Atlas: 1,500 tasks, 30 sectors, 20 lessons, 27 profiles')
if (root/'src/content.json').exists():
 data=json.loads((root/'src/content.json').read_text())
 assert len(data['lessons'])>=50
 print('Lessons:',len(data['lessons']))
print('Site OK:',folder/'index.html', 'bytes:',len(html.encode()))
