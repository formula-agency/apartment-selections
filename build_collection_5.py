"""Build the separate collection requested on December 9, 2026."""
import concurrent.futures
import hashlib
import json
import re
from pathlib import Path

import build_saved_collections as importer

PROJECT = Path(__file__).resolve().parent
CACHE = PROJECT.parent / 'research' / 'collection-5'
DEST = PROJECT / 'dist' / 'podborka-5'
IDS = ['14434620', '14948574', '12614788', '12825194', '3459795',
       '1368678', '1512731', '13359833', '13476674', '13825730']


def build():
    DEST.mkdir(exist_ok=True)
    (DEST / 'photos').mkdir(exist_ok=True)
    importer.JOBS.clear()
    importer.REFRESH.clear()
    items = []
    for listing_id in IDS:
        page = CACHE / f'{listing_id}.html'
        item = importer.parse_etagi(page, page.read_text(encoding='utf-8'), DEST)
        assert item['id'] == listing_id
        item['address'] = item['address'].replace('Ю -Р Г Эрвье', 'Ю.-Р. Г. Эрвье')
        items.append(item)
    page = next((PROJECT.parent / 'pages_examples').glob('*8059176830*.html'))
    items.append(importer.parse_avito(page, page.read_text(encoding='utf-8'), DEST))
    assert len(items) == len({item['id'] for item in items}) == 11
    importer.REFRESH.clear()

    def prepare_photo(job):
        result = importer.prepare_photo(job)
        destination, source = job
        if result and isinstance(source, str) and 'cdn.esoft.digital/content/' in source:
            rendered = source.replace('/content/', '/1280960/').replace('.jpeg', '.webp')
            return importer.prepare_photo((destination, rendered))
        if result and isinstance(source, str) and '.img.avito.st/' in source:
            alternate = re.sub(r'https://c\d+\.img\.avito\.st/', 'https://c10.img.avito.st/', source)
            return importer.prepare_photo((destination, alternate))
        return result

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        failures = [result for result in pool.map(prepare_photo, importer.JOBS) if result]
    if failures:
        raise RuntimeError(f'Could not import photos: {failures}')
    # Keep one copy if an upstream gallery repeats the same image.
    for item in items:
        seen, photos = set(), []
        for photo in item['photos']:
            digest = hashlib.sha256((DEST / photo).read_bytes()).digest()
            if digest not in seen:
                seen.add(digest)
                photos.append(photo)
            else:
                (DEST / photo).unlink()
        item['photos'] = photos
    importer.write_page(DEST, items)
    assert all((DEST / photo).is_file() for item in items for photo in item['photos'])
    print(json.dumps({'listings': len(items), 'photos': sum(len(item['photos']) for item in items)}, ensure_ascii=False))


if __name__ == '__main__':
    build()
