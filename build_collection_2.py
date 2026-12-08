"""Build the second, independent apartment collection from supplied saved pages."""
import concurrent.futures
import html
import io
import json
import pathlib
import re
import urllib.request
from html.parser import HTMLParser
from PIL import Image

PROJECT = pathlib.Path(__file__).resolve().parent
WORKSPACE = PROJECT.parent
CACHE = WORKSPACE / 'research' / 'new-collection'
DEST = PROJECT / 'dist' / 'podborka-2'
DEST.mkdir(exist_ok=True)
(DEST / 'photos').mkdir(exist_ok=True)
ETAGI_IDS = ['13629740', '14527453', '14090327', '9631050', '13120369', '13748433']
items, jobs = [], []

def clean_description(text):
    text = re.sub(r'https?://\S+', '', text)
    text = text.replace('Гарантия безопасной сделки.', '').replace('Звоните! Равнодушными не останетесь.', '')
    return text.strip()

for listing_id in ETAGI_IDS:
    cache_file = CACHE / (listing_id + '.json')
    data = json.loads(cache_file.read_text(encoding='utf-8'))
    document = cache_file.with_suffix('.html').read_text(encoding='utf-8').replace('\\u002F', '/')
    urls = list(dict.fromkeys(html.unescape(url) for url in re.findall(r'https://cdn\.esoft\.digital/[^\s"<>\\]+', document)
                            if re.search(r'/(?:ecoobjects\d*|photos\d*|model\d*)/', url)))
    if data['main_photo'] in urls:
        urls.remove(data['main_photo'])
    urls.insert(0, data['main_photo'])
    photos = []
    for index, url in enumerate(urls):
        name = f'photos/etagi-{listing_id}-{index}.webp'
        photos.append(name)
        jobs.append((name, url))
    street = data['meta']['street']
    address = f"{street}, {data['house_num']}" if 'проезд' in street else f"ул. {street}, {data['house_num']}"
    item = dict(id=listing_id, rooms=data['rooms'], area=data['square'], floor=data['floor'], floors=data['floors'],
                price=int(data['price']), address=address, district=data['meta']['district'],
                description=clean_description(data.get('notes', '')), photos=photos)
    if data.get('building_year'):
        item['year'] = data['building_year']
    items.append(item)

class SavedPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images, self.text = [], []
        self.canonical = None
        self.skip = 0
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ['script', 'style']:
            self.skip += 1
        if tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonical = attrs.get('href')
        if tag == 'img' and 'glr-alt-pictureInner' in attrs.get('class', '') and attrs.get('src'):
            self.images.append(attrs['src'])
    def handle_endtag(self, tag):
        if tag in ['script', 'style']:
            self.skip = max(0, self.skip - 1)
    def handle_data(self, value):
        if not self.skip and value.strip():
            self.text.append(value.strip())

SAVED_LISTINGS = {
    '2082495822': dict(area=34, floor=9, floors=10, price=4800000, year=2007, address='ул. Малиновского, 6', district='Мыс',
        description='Светлая однокомнатная квартира с большой застеклённой лоджией рядом с ТРЦ «Сити Молл». Отдельная кухня 10 м², жилая комната 17 м², вместительная прихожая. Окна выходят во двор, на солнечную сторону.\n\nКирпичный дом 2007 года постройки, один лифт. По описанию продавца, собственная котельная обеспечивает горячую воду круглый год. В квартире выполнен евроремонт.\n\nРядом детские сады, школа, магазины, аптеки, торговый центр и остановки общественного транспорта.\n\nПо данным продавца, один взрослый собственник и нет обременений. Условия продажи уточняйте у вашего агента.'),
    '2082243544': dict(area=34.8, floor=2, floors=10, price=5000000, year=2008, address='ул. Малиновского, 8', district='Мыс',
        description='Однокомнатная квартира в кирпичном доме. Общая площадь по карточке — 34,8 м², жилая — 17 м², кухня — 10 м². Второй этаж десятиэтажного дома 2008 года постройки.\n\nКосметический ремонт в нейтральных тонах. Совмещённый санузел отделан плиткой, установлен кондиционер. По описанию продавца, частично остаются мебель и бытовая техника.\n\nРядом ТРЦ «Сити Молл», школы, детские сады, супермаркеты и остановки. Гагаринский парк в пешей доступности. Удобный выезд в разные части города.'),
    '2082090853': dict(area=36, floor=14, floors=16, price=4590000, address='ул. Беляева, 33к2', district='Звёздный городок',
        description='Однокомнатная квартира в ЖК «Звёздный» на четырнадцатом этаже. По описанию продавца, квартира готова к проживанию; остаются кухонный гарнитур, два шкафа-купе и кондиционер.\n\nБлагоустроенная территория с видеонаблюдением, детскими и спортивными площадками. В пешей доступности ТРЦ «Тюмень Сити Молл», гипермаркет «Ашан», школа, детские сады, магазины, парк Гагарина и остановки.\n\nПо данным продавца, один взрослый собственник, обременений нет.\n\nПлощадь требует уточнения: в заголовке карточки указано 36 м², а в описании продавца — 28,2 м². Перед просмотром уточните параметры у вашего агента.'),
    '2082515575': dict(area=36, floor=2, floors=7, price=4600000, year=2013, address='Пражская ул., 51к1', district='Мыс',
        description='Светлая однокомнатная квартира с ремонтом в кирпичном доме 2013 года постройки. Второй этаж семиэтажного дома, кухня по карточке — 12,7 м².\n\nПо описанию продавца, квартира освобождена и готова к заселению, при продаже остаётся всё, что представлено на фотографиях. Во дворе детская площадка и парковочные места.\n\nРядом сетевые магазины, аптеки, школы, детские сады, остановки, парк Гагарина и ТРЦ «Сити Молл».\n\nПродавец указывает владение более пяти лет и отсутствие обременений. Площадь требует уточнения: в заголовке карточки указано 36 м², в описании — 35,5 м². Точные параметры уточните у вашего агента.')
}

saved_items = {}
for page in (WORKSPACE / 'pages_examples').glob('*.html'):
    if 'Домклик' not in page.name:
        continue
    parser = SavedPage()
    parser.feed(page.read_text(encoding='utf-8'))
    match = re.search(r'sale__flat__(\d+)', parser.canonical or '')
    if not match or match[1] not in SAVED_LISTINGS:
        continue
    listing_id = match[1]
    photos = []
    for index, src in enumerate(dict.fromkeys(parser.images)):
        name = f'photos/domclick-{listing_id}-{index}.webp'
        photos.append(name)
        jobs.append((name, page.parent / src))
    assert photos, f'No saved photos for {listing_id}'
    saved_items[listing_id] = dict(id=listing_id, rooms=1, **SAVED_LISTINGS[listing_id], photos=photos)
assert len(saved_items) == 4, 'Expected exactly four new saved listings'
items.extend(saved_items[listing_id] for listing_id in SAVED_LISTINGS)

def prepare_photo(job):
    name, source = job
    destination = DEST / name
    if destination.exists():
        return name, True
    try:
        raw = source.read_bytes() if isinstance(source, pathlib.Path) else urllib.request.urlopen(source, timeout=40).read()
        with Image.open(io.BytesIO(raw)) as image:
            image.thumbnail((1800, 1800))
            image.convert('RGB').save(destination, 'WEBP', quality=84)
        return name, True
    except Exception as error:
        return name, str(error)

with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    results = list(pool.map(prepare_photo, jobs))
failed = [(name, status) for name, status in results if status is not True]
if failed:
    print(json.dumps(failed))
    raise SystemExit('Some gallery images were not imported')

assert len(items) == 10 and len({item['id'] for item in items}) == 10
(DEST / 'apartments.json').write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding='utf-8')
index = (PROJECT / 'dist' / 'index.html').read_text(encoding='utf-8')
index = index.replace('href="assets/', 'href="../assets/').replace('src="assets/', 'src="../assets/')
index = index.replace('href="styles.css?v=2"', 'href="../styles.css?v=2"').replace('src="app.js?v=2"', 'src="app.js?v=1"')
index = index.replace('<title>Ваша подборка квартир — Формула</title>', '<title>Новая подборка квартир — Формула</title>')
(DEST / 'index.html').write_text(index, encoding='utf-8')
app = (PROJECT / 'dist' / 'app.js').read_text(encoding='utf-8')
app = app.replace('src="assets/agent.jpg"', 'src="../assets/agent.jpg"')
app = app.replace('Шесть вариантов, чтобы найти свой.', 'Десять вариантов, чтобы найти свой.')
filters = '<div class="filters" aria-label="Количество комнат">'
start = app.index(filters)
end = app.index('</div>', start) + len('</div>')
app = app[:start] + app[end:]
app = app.replace("fetch('apartments.json?v=2')", "fetch('apartments.json?v=1')")
(DEST / 'app.js').write_text(app, encoding='utf-8')
print(f'Built independent collection: {len(items)} listings, {len(jobs)} gallery images')
