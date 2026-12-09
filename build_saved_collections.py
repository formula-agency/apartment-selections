"""Import the two client-provided saved listing folders without publishing sources."""
import concurrent.futures
import html
import io
import json
import pathlib
import re
import urllib.parse
import urllib.request
from PIL import Image

PROJECT = pathlib.Path(__file__).resolve().parent
SOURCES = PROJECT.parent / 'pages_examples'
CONFIG = [
    ('подборка 1', 'podborka-3', ['336278426','337019444','329531979','336948103','336166997','336173652','336646120','337454547','337312918','337009826','332329210','336883363','335055031','337403288','336412038','337088057']),
    ('подборка 2', 'podborka-4', ['334881275','334604814','337513784','336671859','336675211','335383280','337020459','331033667','337299891','337477897','336937799','8281008936','13464772','13850630','12269828'])
]
JOBS = []
REFRESH = set()

def clean_description(text):
    text = html.unescape(text or '')
    text = re.sub(r'<br\s*/?>', '\n', text, flags=re.I)
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'https?://\S+|\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b', '', text, flags=re.I)
    text = re.sub(r'(?im)^.*(?:МЫ ГАРАНТИРУЕМ ФИНАНСОВУЮ БЕЗОПАСНОСТЬ|Код пользователя:|Номер в базе:|Номер объекта:|Код объекта:).*(?:\n|$)', '', text)
    text = re.sub(r'(?<!\d)(?:\+7|8)[\s(.-]*\d{3}[\s).-]*\d{3}[\s.-]*\d{2}[\s.-]*\d{2}(?!\d)', '', text)
    text = re.sub(r'\n[ \t]+', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def register_images(page, dest, kind, listing_id, urls):
    folder = page.with_name(page.stem + '_files')
    local = {p.name: p for p in folder.iterdir() if p.is_file()} if folder.exists() else {}
    photos = []
    for index, url in enumerate(dict.fromkeys(urls)):
        assert url.startswith('https://'), 'Expected an HTTPS image source'
        name = f'photos/{kind}-{listing_id}-{index}.webp'
        basename = urllib.parse.unquote(urllib.parse.urlsplit(url).path.rsplit('/',1)[-1])
        source = local.get(basename, url)
        if kind == 'etagi':
            source = url
            REFRESH.add(dest / name)
        JOBS.append((dest / name, source))
        photos.append(name)
    assert photos, f'No photos for {listing_id}'
    return photos

def parse_cian(page, text, dest):
    marker = re.search(r'"offerData"\s*:\s*', text)
    offer_data, _ = json.JSONDecoder().raw_decode(text[marker.end():])
    offer = offer_data['offer']
    listing_id = str(offer['cianId'])
    address_parts = offer['geo']['address']
    street = next((p.get('shortName') or p.get('fullName') for p in address_parts if p.get('type') == 'street'), '')
    house = next((p.get('shortName') or p.get('fullName') for p in address_parts if p.get('type') == 'house'), '')
    address = ', '.join(p for p in [street,house] if p)
    district = next((p.get('shortName') or p.get('fullName') for p in address_parts if p.get('type') == 'mikroraion'), '')
    if not district:
        district = next((p.get('fullName') for p in address_parts if p.get('type') == 'okrug'), '')
    source_photos = offer['photos']
    primary = next((p for p in source_photos if p.get('isDefault') and not p.get('isLayout')), None)
    if primary:
        source_photos = [primary] + [p for p in source_photos if p is not primary]
    item = dict(id=listing_id, rooms=offer['roomsCount'], area=float(offer['totalArea']), floor=offer['floorNumber'],
                floors=offer['building']['floorsCount'], price=int(offer.get('priceTotalRur') or offer['bargainTerms']['price']),
                address=address, district=district, description=clean_description(offer['description']),
                photos=register_images(page,dest,'cian',listing_id,[p['fullUrl'] for p in source_photos]))
    if offer['building'].get('buildYear'):
        item['year'] = offer['building']['buildYear']
    if offer.get('kitchenArea'):
        item['kitchenArea'] = float(offer['kitchenArea'])
    return item

def parse_etagi(page, text, dest):
    marker = text.index('{"_object_id"')
    offer, _ = json.JSONDecoder().raw_decode(text[marker:])
    listing_id = str(offer['object_id'])
    decoded = text.replace('\\u002F','/')
    urls = list(dict.fromkeys(html.unescape(url).split('?')[0] for url in re.findall(r'https://cdn\.esoft\.digital/[^\s"<>\\]+',decoded)
                            if re.search(r'/(?:ecoobjects\d*|photos\d*|model\d*)/',url)))
    if offer['main_photo'] in urls:
        urls.remove(offer['main_photo'])
    urls.insert(0,offer['main_photo'])
    item = dict(id=listing_id, rooms=offer['rooms'], area=float(offer['square']), floor=offer['floor'], floors=offer['floors'],
                price=int(offer['price']), address=f"ул. {offer['meta']['street']}, {offer['house_num']}",
                district=offer['meta']['district'], description=clean_description(offer['notes']),
                photos=register_images(page,dest,'etagi',listing_id,urls))
    if offer.get('building_year'):
        item['year'] = offer['building_year']
    return item

def parse_avito(page, text, dest):
    script = next(m[1] for m in re.finditer(r'<script[^>]*>(.*?)</script>',text,re.S)
                  if 'window.__staticRouterHydrationData = JSON.parse' in m[1])
    encoded, _ = json.JSONDecoder().raw_decode(script[script.index('JSON.parse(')+11:])
    offer = json.loads(encoded)['loaderData']['catalog-or-main-or-item']['buyerItem']['item']
    listing_id = str(offer['id'])
    title_match = re.search(r'(\d+)-к\. квартира, ([\d,.]+).*?(\d+)/(\d+)',html.unescape(offer['title']))
    assert title_match, 'Cannot parse apartment parameters from saved Avito title'
    urls = [p.get('1280x960') or p.get('640x480') for p in offer['imageUrls']+offer.get('realtyLayoutUrls',[])]
    item = dict(id=listing_id, rooms=int(title_match[1]), area=float(title_match[2].replace(',','.')),
                floor=int(title_match[3]), floors=int(title_match[4]), price=int(offer['price']),
                address=offer['address'].split('Тюмень, ')[-1], district=offer['geo']['references'][0]['content'],
                description=clean_description(offer['description']), photos=register_images(page,dest,'avito',listing_id,urls))
    params = offer.get('houseParams',{}).get('data',{}).get('items',[])
    year = next((p['description'] for p in params if p['title']=='Год постройки'),None)
    if year and str(year).isdigit():
        item['year'] = int(year)
    return item

def prepare_photo(job):
    destination, source = job
    if destination.exists() and destination not in REFRESH:
        return None
    try:
        if isinstance(source,pathlib.Path):
            raw = source.read_bytes()
        else:
            raw = urllib.request.urlopen(source,timeout=40).read()
        with Image.open(io.BytesIO(raw)) as image:
            image.thumbnail((1800,1800))
            image.convert('RGB').save(destination,'WEBP',quality=84)
        return None
    except Exception as error:
        return destination.name,str(error)

def write_page(dest, items):
    index = (PROJECT/'dist/podborka-2/index.html').read_text(encoding='utf-8')
    index = re.sub(r'<title>.*?</title>','<title>Подборка квартир — Формула</title>',index)
    index = index.replace('Ваша подборка</span>','Подборка квартир</span>')
    (dest/'index.html').write_text(index,encoding='utf-8')
    app = (PROJECT/'dist/podborka-2/app.js').read_text(encoding='utf-8')
    app = app.replace('<h1>Ваша квартира<br>где-то здесь.</h1>','<h1>Подборка квартир</h1>')
    app = app.replace('Десять вариантов, чтобы найти свой.','Варианты, чтобы найти свой дом.')
    app = app.replace('8 декабря 2026 года','9 декабря 2026 года')
    app = app.replace('Ваша подборка</a>','Подборка квартир</a>')
    rooms = sorted(set(a['rooms'] for a in items))
    if len(rooms)>1:
        buttons = '<button class="filter" data-filter="all" aria-pressed="true">Все варианты</button>'
        buttons += ''.join(f'<button class="filter" data-filter="{room}" aria-pressed="false">{room}-комнатные</button>' for room in rooms)
        filters = '<div class="filters" aria-label="Количество комнат">'+buttons+'</div>'
        app = app.replace('<div class="list" id="list">',filters+'<div class="list" id="list">')
    (dest/'app.js').write_text(app,encoding='utf-8')
    (dest/'apartments.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf-8')

if __name__ == "__main__":
    collections = []
    for folder_name, slug, order in CONFIG:
        dest = PROJECT/'dist'/slug
        dest.mkdir(exist_ok=True)
        (dest/'photos').mkdir(exist_ok=True)
        found = {}
        for page in (SOURCES/folder_name).glob('*.html'):
            text = page.read_text(encoding='utf-8')
            if re.search(r'"offerData"\s*:',text):
                item = parse_cian(page,text,dest)
            elif '{"_object_id"' in text:
                item = parse_etagi(page,text,dest)
            elif 'window.__staticRouterHydrationData = JSON.parse' in text:
                item = parse_avito(page,text,dest)
            else:
                raise ValueError(f'Unsupported saved page: {page.name}')
            assert item['id'] not in found, 'Repeated source ID in saved folder'
            found[item['id']] = item
        assert set(order)==set(found), f'Source IDs do not match request: {set(order)^set(found)}'
        items = [found[listing_id] for listing_id in order]
        collections.append((dest,items))
        print(slug,len(items),'cards',sum(len(a['photos']) for a in items),'images',flush=True)

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        failures = [r for r in pool.map(prepare_photo,JOBS) if r]
    if failures:
        print(json.dumps(failures,ensure_ascii=False))
        raise SystemExit('Some listing photos could not be imported')
    for dest,items in collections:
        write_page(dest,items)
    print('Built both independent collections. Existing collections were not edited.')
