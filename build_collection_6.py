"""Build the independent six-apartment selection requested on December 11."""
import concurrent.futures
import hashlib
import json
import re
import shutil
from pathlib import Path

import build_saved_collections as importer

PROJECT = Path(__file__).resolve().parent
CACHE = PROJECT.parent / 'research' / 'collection-6'
DEST = PROJECT / 'dist' / 'podborka-6'
IDS = ['14389375', '10783320', '14787551', '14076690', '6814758']
DESCRIPTIONS = {
    '14389375': 'Однокомнатная квартира площадью 32,2 м² на первом этаже кирпичного дома. Дом находится на Мельзаводской улице в районе Дома Обороны.\n\nВыполнен косметический ремонт: светлая отделка стен, линолеум, пластиковые панели в ванной. По описанию продавца, квартира тёплая, подъезд сухой. Остановка общественного транспорта расположена поблизости. Продавец рассматривает обмен.',
    '10783320': 'Квартира площадью 28,5 м² на втором этаже девятиэтажного кирпичного дома. Окна ориентированы на восток. Выполнен косметический ремонт, в доме установлен новый лифт.\n\nПоблизости находятся детские сады, школа №22, спортивная школа и магазины. Есть транспортное сообщение с центром города. По сведениям продавца, собственник совершеннолетний, обременений и долгов нет.',
    '14787551': 'Однокомнатная квартира площадью 31,7 м² на Ямской улице в районе Дома Обороны. Жильё предлагается под ремонт — отделку и обустройство можно спланировать самостоятельно. Дом панельный, 1967 года постройки.\n\nВ объявлении расходятся сведения об этаже: в характеристиках указан третий, а в описании — второй. Этаж уточните у вашего агента.',
    '14076690': 'Квартира площадью 21,9 м² на последнем этаже четырёхэтажного кирпичного дома. Есть кухня около 5 м², балкон и место для хранения. В квартире выполнен косметический ремонт.\n\nПо описанию продавца, мебель и техника с фотографий остаются, также имеется кладовая на этаже. Окна обращены на улицу. Рядом расположены детский сад №110, школа №73 «Лира», магазины и остановки.',
    '6814758': 'Однокомнатная квартира площадью 28,7 м² на третьем этаже кирпичного дома. Есть балкон; продавец указывает, что мебель остаётся покупателю.\n\nПодъезд отремонтирован. Во дворе предусмотрены парковочные места и детская площадка. В районе доступны сетевые магазины, бытовые услуги и общественный транспорт.',
    '302001820': 'Квартира площадью 31,2 м² на пятом этаже пятиэтажного кирпичного дома. По описанию продавца, выполнен косметический ремонт, обновлена отделка ванной, установлены пластиковые окна. На полу линолеум, стены оклеены обоями.\n\nПоблизости находятся школы, детские сады, магазины и медицинские учреждения. Есть транспортное сообщение с центром. Экопарк «Затюменский» расположен в пешей доступности.'
}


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
        item['description'] = DESCRIPTIONS[listing_id]
        items.append(item)
    page = next((PROJECT.parent / 'pages_examples').glob('*302001820*.html'))
    text = page.read_text(encoding='utf-8')
    item = importer.parse_cian(page, text, DEST)
    assert item['id'] == '302001820'
    item['description'] = DESCRIPTIONS[item['id']]
    items.append(item)
    importer.REFRESH.clear()
    marker = re.search(r'"offerData"\s*:\s*', text)
    offer_data, _ = json.JSONDecoder().raw_decode(text[marker.end():])
    source_photos = offer_data['offer']['photos']
    primary = next((p for p in source_photos if p.get('isDefault') and not p.get('isLayout')), None)
    if primary:
        source_photos = [primary] + [p for p in source_photos if p is not primary]
    layout_names = {f'cian-302001820-{i}.webp' for i, p in enumerate(source_photos) if p.get('isLayout')}
    originals = CACHE / 'original-photos'
    originals.mkdir(exist_ok=True)

    def prepare_photo(job):
        destination, _ = job
        existed = destination.exists()
        for _ in range(3):
            result = importer.prepare_photo(job)
            if not result:
                if not existed:
                    backup = originals / destination.name
                    if not backup.exists():
                        shutil.copy2(destination, backup)
                    if destination.name.startswith('cian-') and destination.name not in layout_names:
                        with importer.Image.open(destination) as image:
                            image.crop((0, 0, image.width, int(image.height * .795))).save(destination, 'WEBP', quality=94)
                return None
        return result

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        failures = [r for r in pool.map(prepare_photo, importer.JOBS) if r]
    if failures:
        raise RuntimeError(f'Could not import photos: {failures}')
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
    assert len(items) == len({a['id'] for a in items}) == 6
    importer.write_page(DEST, items)
    app_path = DEST / 'app.js'
    app = app_path.read_text(encoding='utf-8').replace('9 декабря 2026 года', '11 декабря 2026 года')
    app = app.replace('20261209-retouch-2', '20261211-collection-6')
    app_path.write_text(app, encoding='utf-8')
    index_path = DEST / 'index.html'
    index_path.write_text(index_path.read_text(encoding='utf-8').replace('20261209-retouch-2', '20261211-collection-6'), encoding='utf-8')
    print(json.dumps({'listings': len(items), 'photos': sum(len(a['photos']) for a in items)}))


if __name__ == '__main__':
    build()
