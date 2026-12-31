"""Pack the field guide and local assets into the portable studio."""
import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'src'
DATA = ROOT / 'research_notes'


def atlas_data():
    read = lambda name: json.loads((DATA / (name + '.json')).read_text())
    groups = sum((read(name) for name in ('industrial', 'field', 'service')), [])
    tasks = [task.strip().casefold() for group in groups for task in group['tasks']]
    if len(set(tasks)) != len(tasks) or len(tasks) < 1500:
        raise ValueError("The library needs at least 1,500 unique task titles")
    return dict(groups=groups, lessons=read('lessons'), report=report_html(), bundle=lab_bundle(),
                profiles=[p for p in read('china') if p['region'] == 'China'] + read('world'),
                icons=json.loads((SRC / 'vendor/icons.json').read_text()))


def atlas_css():
    assets = ROOT / 'assets/atlas'
    encode = lambda path: base64.b64encode(path.read_bytes()).decode()
    css = (SRC / 'atlas.css').read_text()
    css += '\n@font-face{font-family:InterK;font-weight:100 900;font-display:swap;src:url(data:font/woff2;base64,' + encode(assets / 'inter.woff2') + ') format("woff2")}'
    for path in sorted(assets.glob('*.webp')):
        css += '\n.ka-img-' + path.stem + '{background-image:url(data:image/webp;base64,' + encode(path) + ')}'
    return css


def lab_bundle():
    """Repository-relative paths match the exercises in the report."""
    from io import BytesIO
    from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
    buffer = BytesIO()
    with ZipFile(buffer, 'w') as archive:
        for folder in ['native-labs', 'reports']:
            for path in sorted((ROOT / folder).glob('*')):
                if path.is_file() and not path.name.startswith('.'):
                    archive.writestr(ZipInfo(path.relative_to(ROOT).as_posix()),
                                     path.read_bytes(), compress_type=ZIP_DEFLATED)
    return base64.b64encode(buffer.getvalue()).decode()


def report_html():
    """Render the report's limited Markdown subset. No raw HTML or arbitrary URLs."""
    import re
    from html import escape

    def inline(text):
        text = escape(text)
        text = re.sub(r'\[([^\]]+)\]\((https://[^)]+)\)',
                      r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>', text)
        text = re.sub(r'\[([^\]]+)\]\(\.\./native-labs/([\w.]+)\)',
                      r'<button class="ka-source" data-ka="pack">\1 ↓</button>', text)
        text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
        return re.sub(r'`([^`]+)`', r'<code>\1</code>', text)

    result = []
    md = (ROOT / 'reports/Robotics beyond 2032.md').read_text()
    for chunk in md.strip().split('\n\n'):
        if chunk.startswith('|'):
            result.append('<div class="ka-scroll"><table>')
            for i, row in enumerate(chunk.splitlines()):
                if i == 1:
                    continue
                t = 'th' if not i else 'td'
                result.append('<tr>' + ''.join(f'<{t}>{inline(cell.strip())}</{t}>'
                              for cell in row.strip('|').split('|')) + '</tr>')
            result.append('</table></div>')
        else:
            tag = 'h2' if chunk.startswith('## ') else 'h1' if chunk.startswith('# ') else 'p'
            result.append(f'<{tag}>{inline(chunk.lstrip("# "))}</{tag}>')
    return ''.join(result)
