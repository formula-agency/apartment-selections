"""Build the independent eight-property selection requested on December 16."""
import concurrent.futures
import hashlib
import json
import shutil
from pathlib import Path

import build_saved_collections as importer

PROJECT = Path(__file__).resolve().parent
CACHE = PROJECT.parent / 'research' / 'collection-7'
DEST = PROJECT / 'dist' / 'podborka-7'
IDS = ['4350030', '9668774', '9772078', '14551722', '14959635', '14132056', '12405922', '12772884']
DESCRIPTIONS = {
    '4350030': 'Однокомнатная квартира площадью 25,5 м² на первом этаже кирпичного дома в районе Дома печати. Выполнен современный ремонт, санузел совмещённый. По описанию продавца, мебель и бытовая техника остаются.\n\nДом расположен во дворе, рядом есть детская площадка. В доме проведён капитальный ремонт. Поблизости находятся детские сады, школы №15 и №40, магазины и остановки. На момент публикации объявления в квартире проживали арендаторы.',
    '9668774': 'Студия площадью 20,7 м² на четвёртом этаже кирпичного дома. В объявлении указан статус апартаментов. Выполнен ремонт в стиле лофт; по сведениям продавца, изготовленная на заказ мебель остаётся.\n\nДвор закрытый, предусмотрены детская и спортивная площадки, зоны отдыха. В доме заявлены коворкинг, прачечная и тренажёрный зал. Рядом находятся нефтегазовый и медицинский университеты, медицинский колледж.',
    '9772078': 'Пансионат площадью 18 м² на втором этаже пятиэтажного кирпичного дома на улице Энергетиков. По описанию продавца, при продаже остаются мебель и техника.\n\nРядом расположены скверы, магазины, торговые центры, гимназия №16, школа №7, детские сады №87 и №90, поликлиника №6. Остановка общественного транспорта находится поблизости.',
    '14551722': 'Студия формата пансионата площадью 23,8 м² на первом этаже кирпичного дома. Выполнен современный ремонт: ламинат, натяжные потолки с точечным освещением, санузел в плитке. Установлены новые двери.\n\nПо описанию продавца, остаются кухонный гарнитур, варочная поверхность, холодильник, стиральная машина, микроволновая печь, чайник и мебель. Помещение свободно от проживания, подъезд чистый.',
    '14959635': 'Гостинка со студийной планировкой площадью 23,5 м² на четвёртом этаже кирпичного дома 2010 года постройки. Дом находится на Одесской улице, рядом с Харьковской. Выполнен современный ремонт; по описанию продавца, есть мебель и техника.\n\nПарковка оборудована шлагбаумом. В пешей доступности расположены нефтегазовый и медицинский университеты, корпуса детского сада №100, областная больница, магазины и остановки.',
    '14132056': 'Студия формата пансионата площадью 17,1 м² на третьем этаже восьмиэтажного дома на улице Мельникайте. По сведениям продавца, выполнен современный ремонт.\n\nРядом находятся школы, детские сады, поликлиники, торговые центры, магазины и остановки общественного транспорта. Компактная планировка подходит для проживания одного человека.',
    '12405922': 'Студия формата пансионата площадью 20 м² на шестом этаже восьмиэтажного дома. Выполнен современный ремонт. Дом расположен на улице Мельникайте, в районе КПД.\n\nПоблизости находятся учебные заведения, кардиологический центр, магазины, пекарни, аптеки и пункты выдачи заказов. В пешей доступности есть остановки с несколькими автобусными маршрутами.',
    '12772884': 'Студия площадью 14,5 м² на третьем этаже восьмиэтажного дома в Студгородке. По описанию продавца, заменены электрика и разводка воды, установлен тёплый пол. Утеплённый балкон объединён с помещением; продавец указывает наличие заключения архитектора.\n\nВ стоимость заявлены мебель, холодильник, плита с духовкой, стиральная машина, телевизор и кондиционер. Окна обращены к зелёной зоне и улице Мельникайте. Рядом находятся учебные заведения, медицинские учреждения, магазины и остановки. По сведениям продавца, собственник один, долгов и обременений нет.',
}
TYPES = {'apart': 'Апартаменты', 'pansion': 'Пансионат', 'gost': 'Гостинка', 'flat': 'Студия'}


def build():
    (DEST / 'photos').mkdir(parents=True, exist_ok=True)
    originals = CACHE / 'original-photos'
    originals.mkdir(exist_ok=True)
    importer.JOBS.clear()
    importer.REFRESH.clear()
    items = []
    for listing_id in IDS:
        page = CACHE / f'{listing_id}.html'
        source = json.loads((CACHE / f'{listing_id}.json').read_text(encoding='utf-8'))
        item = importer.parse_etagi(page, page.read_text(encoding='utf-8'), DEST)
        assert item['id'] == listing_id
        item['description'] = DESCRIPTIONS[listing_id]
        if not item['rooms']:
            item['propertyType'] = TYPES[source['type']]
        items.append(item)
    importer.REFRESH.clear()

    def prepare_photo(job):
        backup = originals / job[0].name
        if not job[0].exists() and backup.exists():
            shutil.copy2(backup, job[0])
        for _ in range(3):
            result = importer.prepare_photo(job)
            if not result:
                backup = originals / job[0].name
                if not backup.exists():
                    shutil.copy2(job[0], backup)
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
        item['photos'] = photos
    referenced = {p for item in items for p in item['photos']}
    for photo in (DEST / 'photos').glob('*.webp'):
        if 'photos/' + photo.name not in referenced:
            photo.unlink()
    importer.write_page(DEST, items)
    app_path = DEST / 'app.js'
    app = app_path.read_text(encoding='utf-8').replace('9 декабря 2026 года', '16 декабря 2026 года')
    app = app.replace('20261209-retouch-2', '20261216-collection-7')
    app = app.replace("const title = a => a.rooms ? `${a.rooms}-комнатная · ${String(a.area).replace('.', ',')} м²` : 'Квартира в Тюмени';", "const title = a => `${a.rooms ? `${a.rooms}-комнатная` : (a.propertyType || 'Студия')} · ${String(a.area).replace('.', ',')} м²`;")
    app = app.replace('>0-комнатные</button>', '>Студии и другие варианты</button>')
    app = app.replace('<dd>${a.rooms}</dd>', "<dd>${a.rooms || escapeHTML(a.propertyType || 'Студия')}</dd>")
    app = app.replace('<dt>Комнаты</dt>', "<dt>${a.rooms ? 'Комнаты' : 'Тип объекта'}</dt>")
    app_path.write_text(app, encoding='utf-8')
    index_path = DEST / 'index.html'
    index_path.write_text(index_path.read_text(encoding='utf-8').replace('20261209-retouch-2', '20261216-collection-7'), encoding='utf-8')
    print(json.dumps({'listings': len(items), 'photos': sum(len(a['photos']) for a in items)}))


if __name__ == '__main__':
    build()
