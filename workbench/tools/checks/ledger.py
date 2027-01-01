# Checks the reference ledgers: valid lines, required fields, duplicate URLs, and a random sample of live links.
#   python3 workbench/tools/checks/ledger.py [sample size per topic]
import collections, concurrent.futures, glob, json, os, random, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__)) + '/../../../research_notes/ledger'
need = ('id', 'url', 'kind', 'opened', 'title', 'observed', 'dims', 'conclusion', 'confidence')
size, seen, total = int(sys.argv[1]) if len(sys.argv) > 1 else 10, collections.Counter(), 0
random.seed(1)
def live(url):
    r = subprocess.run(['curl', '-sIL', '-m', '15', '-A', 'Mozilla/5.0', '-o', '/dev/null', '-w', '%{http_code}', url], capture_output=True, text=True)
    return url, r.stdout
for f in sorted(glob.glob(here + '/*.jsonl')):
    rows, bad = [], []
    for n, line in enumerate(open(f), 1):
        if line.strip():
            try:
                row = json.loads(line); rows.append(row)
                if any(k not in row for k in need) or not row['observed']: bad.append(n)
            except ValueError: bad.append(n)
    seen.update(r['url'] for r in rows); total += len(rows)
    with concurrent.futures.ThreadPoolExecutor(10) as pool:
        checks = list(pool.map(live, [r['url'] for r in random.sample(rows, min(size, len(rows)))]))
    print(os.path.basename(f), len(rows), 'rows', dict(collections.Counter(r.get('opened') for r in rows)), dict(collections.Counter(r.get('confidence') for r in rows)),
          'bad lines', bad, 'links', dict(collections.Counter(c for _, c in checks)), [u for u, c in checks if c[:1] not in '23'])
print('total', total, 'unique', len(seen), 'repeated', [u for u, c in seen.items() if c > 1][:5])
