# Fetches the CC0 textures and lighting (polyhaven.com) that the studio uses. Not committed: about 240 MB.
#   python3 workbench/tools/studio/fetch_assets.py
import hashlib, json, os, subprocess
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.abspath(os.path.dirname(__file__) + '/../../../assets/polyhaven')
TEXTURES = ['rusty_metal_02', 'metal_plate', 'green_metal_rust', 'blue_metal_plate', 'rough_block_wall', 'box_profile_metal_sheet',
            'concrete_floor_painted', 'metal_grate_rusty', 'rust_coarse_01', 'brushed_concrete_2',
            'gravelly_sand', 'sandy_gravel_02', 'brown_mud_02', 'brown_mud_dry']
HDRIS = ['machine_shop_02', 'autoshop_01', 'artist_workshop', 'goegap', 'meadow_2']
UA = 'asset-fetcher/1.0'

def curl(*a):
    return subprocess.run(['curl', '-sSfL', '-m', '120', '-A', UA, *a], capture_output=True, check=True).stdout

def fetch(asset):
    files = json.loads(curl('https://api.polyhaven.com/files/' + asset))
    want = {'env.hdr': files['hdri']['4k']['hdr']} if asset in HDRIS else {
        name: files[key]['2k']['jpg'] for name, key in (('color.jpg', 'Diffuse'), ('rough.jpg', 'Rough'), ('normal.jpg', 'nor_gl')) if key in files}
    os.makedirs(f'{ROOT}/{asset}', exist_ok=True)
    got = []
    for name, f in want.items():
        path = f'{ROOT}/{asset}/{name}'
        if not os.path.exists(path):
            curl('-o', path, f['url'])
        if hashlib.md5(open(path, 'rb').read()).hexdigest() != f['md5']:
            raise SystemExit('checksum mismatch ' + path)
        got.append(name)
    if asset not in HDRIS and 'rough.jpg' not in got and 'arm' in files:   # some assets only ship the packed map
        curl('-o', f'{ROOT}/{asset}/arm.jpg', files['arm']['2k']['jpg']['url'])
        got.append('arm.jpg')
    return asset, got

if __name__ == '__main__':
    with ThreadPoolExecutor(6) as pool:
        for asset, got in pool.map(fetch, TEXTURES + HDRIS):
            print(asset, got)
