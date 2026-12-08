"""Import only listing information and gallery images from the user's saved pages."""
import concurrent.futures
import io
import json
import pathlib
import re
import urllib.request
from html.parser import HTMLParser
from PIL import Image

PROJECT = pathlib.Path(__file__).resolve().parent
SOURCES = PROJECT.parent / 'pages_examples'
DIST = PROJECT / 'dist'
items = json.loads((DIST / 'apartments.json').read_text(encoding='utf-8'))
jobs = []

class Images(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []
    def handle_starttag(self, tag, attrs):
        if tag == 'img':
            self.images.append(dict(attrs))

for page in SOURCES.glob('*Авито*.html'):
    text = page.read_text(encoding='utf-8')
    script = next(m[1] for m in re.finditer(r'<script[^>]*>(.*?)</script>', text, re.S)
                  if 'window.__staticRouterHydrationData = JSON.parse' in m[1])
    encoded, _ = json.JSONDecoder().raw_decode(script[script.index('JSON.parse(') + 11:])
    data = json.loads(encoded)['loaderData']['catalog-or-main-or-item']['buyerItem']['item']
    item = next(a for a in items if a['id'] == str(data['id']))
    item.update(price=data['price'], address=data['address'].split('Тюмень, ')[-1],
                district=data['geo']['references'][0]['content'])
    item['year'] = int(next(p['description'] for p in data['houseParams']['data']['items'] if p['title'] == 'Год постройки'))
    image_entries = data['imageUrls'] + data.get('realtyLayoutUrls', [])
    item['photos'] = []
    assets = page.with_name(page.stem + '_files')
    for i, image in enumerate(image_entries):
        url = image.get('1280x960') or image.get('640x480')
        name = f"assets/avito-{item['id']}-{i}.webp"
        item['photos'].append(name)
        saved = assets / url.split('/image/1/')[-1].split('?')[0]
        jobs.append((name, saved if saved.exists() else url))

page = next(p for p in SOURCES.glob('*.html') if 'Домклик' in p.name)
scan = Images()
scan.feed(page.read_text(encoding='utf-8'))
item = next(a for a in items if a['id'] == '2082415981')
item.update(rooms=1, area=48.7, floor=6, floors=16, year=2012, price=8000000,
            address='ул. Михаила Сперанского, 17', district='Тюменский 2-й микрорайон')
item['photos'] = []
for image in scan.images:
    if 'glr-alt-pictureInner' not in image.get('class', '') or not image.get('src'):
        continue
    name = f"assets/domclick-{len(item['photos'])}.webp"
    item['photos'].append(name)
    jobs.append((name, page.parent / image['src']))

descriptions = {
    '8206227743': 'Квартира формата 1+ в квартале «Республики 205» от Брусники. Кухня-гостиная и отдельная спальня, дизайнерский ремонт. По описанию продавца, в квартире никто не жил. Окна выходят на юго-восток, с видом на Аллею Славы.\n\nОбщая площадь — 40,7 м², кухня — 16,9 м². Застеклённая утеплённая лоджия 3,8 м² с радиатором отопления. На полу кварцвинил, натяжные потолки, высота потолков 2,7 м. Совмещённый санузел отделан керамогранитом, установлены ванна и унитаз с инсталляцией. В санузле тёплый пол.\n\nДом сдан в 2025 году. Сквозные подъезды, грузопассажирский лифт, зона ожидания. Есть наземная парковка и подземный паркинг с кладовыми. Рядом магазины, кафе, банки и аптеки.\n\nПо данным объявления, один взрослый собственник, никто не прописан. Параметры и условия продажи уточняйте у вашего агента.',
    '8485994131': 'Двухкомнатная квартира площадью 58,3 м² в ЖК «Горизонт». Изолированные комнаты, кухня 11 м², раздельный санузел. Пятый этаж 17-этажного дома.\n\nВыполнен евроремонт: на полу ламинат, на стенах обои, натяжные потолки. Санузел отделан керамической плиткой. По описанию продавца, остаются мебель, текстиль и техника.\n\nВ доме пассажирский и грузопассажирский лифты, предусмотрены пандус и видеонаблюдение. Рядом магазины, аптеки и пункты выдачи. Перед домом большая парковка. В пешей доступности лесопарк Гагарина и Ватутинская роща, поблизости озеро Алебашево и парк Русско-Корейской Дружбы.\n\nВ объявлении указан один собственник и полная стоимость в договоре. Просмотр по договорённости.',
    '8422022033': 'Квартира с мебелью, техникой и видом на закаты на 15-м этаже 16-этажного дома. Кухня-гостиная, отдельные спальня и детская, кладовая и большая лоджия. Окна комнат выходят во двор, лоджия — на улицу Дмитрия Менделеева.\n\nПо описанию продавца, остаются кухонный гарнитур, варочная панель, духовой шкаф, посудомоечная и стиральная машины, мебель и другая бытовая техника. Робот-пылесос продавец забирает.\n\nНа стенах, смежных с соседними квартирами, выполнена шумоизоляция. Установлены два кондиционера, водонагреватель на 80 литров, терморегуляторы на радиаторах. Есть вместительные шкафы и отдельная кладовая. На лоджии заменены стеклопакеты на тёплые; утепление требует завершения.\n\nДетский сад во дворе, школа через дорогу. Рядом ТРЦ «Кристалл», сквер Льва Ровнина и магазины. В подъезде и на парковке установлены камеры.\n\nВ сохранённом объявлении отмечено обременение — ипотека. Подробности и порядок сделки уточняйте у вашего агента.',
    '2082415981': 'Просторная квартира формата 1+ с большой кухней-гостиной на шестом этаже. По данным карточки Домклик, площадь квартиры — 48,7 м², кухня — 21,2 м². Монолитный дом 2012 года постройки, 16 этажей, два лифта, включая грузовой.\n\nПросторная прихожая, отдельная комната с выходом на лоджию, раздельный санузел. Окна выходят на ТЦ «Остров». В объявлении указаны евроремонт и один балкон.\n\nПо описанию продавца, остаются кухонный гарнитур, плита, вытяжка, посудомоечная машина, тумба под телевизор, стол, гардины, люстра, гардеробная при входе и встроенный шкаф с зеркалами.\n\nРядом ТЦ «Остров», фитнес, школы, детские сады, остановки и МФЦ. Удобная транспортная развязка.\n\nВ сохранённой карточке указаны ипотечное обременение и залогодержатель Сбер. В описании продавца площадь отличается от параметров карточки; точные данные и условия сделки уточняйте у вашего агента.'
}
for item in items:
    if item['id'] in descriptions:
        item['description'] = descriptions[item['id']]

def prepare(job):
    name, source = job
    destination = DIST / name
    if destination.exists():
        return name, True
    try:
        raw = source.read_bytes() if isinstance(source, pathlib.Path) else urllib.request.urlopen(source, timeout=30).read()
        with Image.open(io.BytesIO(raw)) as image:
            image.thumbnail((1800, 1800))
            image.convert('RGB').save(destination, 'WEBP', quality=84)
        return name, True
    except Exception as error:
        return name, str(error)

with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    results = list(pool.map(prepare, jobs))
failed = [(name, status) for name, status in results if status is not True]
if failed:
    print(json.dumps(failed))
    raise SystemExit('Some photos could not be imported. Data was not overwritten.')
for item in items:
    item.pop('url', None)
    item.pop('source', None)
(DIST / 'apartments.json').write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding='utf-8')
print('Imported', len(jobs), 'photos for four apartments.')
