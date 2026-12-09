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
DESCRIPTIONS = {
    '14434620': 'Квартира площадью 83,5 м² в Европейском микрорайоне. Восьмой этаж одиннадцатиэтажного дома 2013 года постройки.\n\nПо данным продавца, остаются встроенная кухня с варочной панелью, духовкой и посудомоечной машиной, кондиционер, часть мебели в комнатах и прихожей. В гардеробной оборудовано хранение. Сантехника и мебель двух санузлов также входят в продажу.\n\nВ районе есть школы, детские сады, магазины и прогулочные пространства.',
    '14948574': 'Трёхкомнатная квартира на втором этаже в Европейском микрорайоне. Площадь — 78,9 м², дом 2015 года постройки. Отделка выполнена в нейтральной палитре.\n\nПродавец оставляет кухонный гарнитур, варочную панель, духовку, холодильник и микроволновую печь. Также указаны кондиционер, мебель для хранения в жилой комнате, зеркало и банкетка в прихожей. В ванной сохраняются сантехника и мебель.',
    '12614788': 'Квартира площадью 76,2 м² у площади Европы, на последнем этаже семнадцатиэтажного дома. Есть две лоджии с панорамным остеклением и виды в сторону городских достопримечательностей.\n\nПо описанию продавца, мебель и бытовая техника с фотографий остаются покупателю. Возможен обмен на однокомнатную квартиру с доплатой в Европейском или Третьем Заречном микрорайоне.',
    '12825194': 'Квартира с готовой отделкой в Европейском микрорайоне. Площадь — 74,6 м², двенадцатый этаж семнадцатиэтажного дома. Планировка включает кухню-гостиную и два балкона с панорамными окнами.\n\nВ продаже остаются кухонный гарнитур без бытовой техники, гардеробная и шкаф-купе в прихожей. В подъезде есть колясочная для жителей, во дворе — детская площадка.',
    '3459795': 'Квартира формата 3+ на четырнадцатом этаже. Общая площадь — 74,6 м². Предусмотрены отдельные спальни, кухня-гостиная и два санузла.\n\nВыполнен современный ремонт. Встроенная мебель, кондиционер и перечисленная продавцом техника остаются: холодильник, посудомоечная машина, духовка, микроволновая печь и варочная панель.\n\nЕвропейский микрорайон располагает прогулочными маршрутами, зелёными дворами и детскими площадками.',
    '1368678': 'Квартира площадью 76,3 м² на втором этаже дома в Европейском микрорайоне. В планировке — кухня-гостиная 27 м², спальня, детская около 17 м² и совмещённый санузел.\n\nВ прихожей есть гардеробная и встроенный шкаф. Из кухни-гостиной и спальни предусмотрены выходы на балконы. По описанию продавца, квартира в хорошем состоянии, ремонт выполнялся для собственного проживания. Из гостиной видны закаты.',
    '1512731': 'Квартира площадью 87,8 м² в кирпичном доме, на третьем этаже. В составе помещений — кухня, гостиная, спальня, детская, гардеробная, просторная прихожая и два санузла. Есть застеклённые лоджии и открытый балкон.\n\nВ продажу включены кухонный гарнитур с перечисленной техникой, обеденная группа, кровать, диван, шкаф-купе и другая указанная продавцом мебель. Комплектация детской обсуждается отдельно.',
    '13359833': 'Квартира формата 3+ площадью 76,7 м² на седьмом этаже. Планировка предусматривает три спальни, кухню-гостиную, гардеробную при входе, два санузла и две лоджии.\n\nОтделка современная. По данным продавца, мебель и техника, представленные на фотографиях, остаются. Окна ориентированы в сторону площади Европы. Поблизости расположена повседневная инфраструктура Европейского микрорайона.',
    '13476674': 'Квартира площадью 79 м² с окнами на две стороны. Девятый этаж десятиэтажного дома. Есть отдельные спальни, кухня, лоджия, раздельный санузел и гостевой туалет у входа. Установлен кондиционер.\n\nМебель и техника остаются частично. Продавец также рассматривает обмен на квартиру формата 1+ в Европейском микрорайоне или Евробереге с доплатой.',
    '13825730': 'Квартира площадью 74,9 м² на третьем этаже одноподъездного дома. Территория закрыта, предусмотрены камеры, детская площадка и парковка со шлагбаумом. Рядом находятся школа и детский сад.\n\nКомнаты изолированы, выполнен косметический ремонт. Есть гардеробная, гостевой санузел, раздельные ванная и туалет, балконы и застеклённая лоджия. Мебель в продажу не входит.'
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
        item['address'] = item['address'].replace('Ю -Р Г Эрвье', 'Ю.-Р. Г. Эрвье')
        if listing_id == '14948574':
            item['address'] = 'Тихий проезд, 2'
        item['description'] = DESCRIPTIONS[listing_id]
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
            result = importer.prepare_photo((destination, rendered))
            if not result and destination.name == 'etagi-3459795-22.webp':
                with importer.Image.open(destination) as image:
                    if image.width > 550:
                        image.crop((0, 0, 550, image.height)).save(destination, 'WEBP', quality=94)
            return result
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
