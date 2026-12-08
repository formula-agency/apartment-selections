const content = document.querySelector('#content');
const gallery = document.querySelector('#gallery');
const format = new Intl.NumberFormat('ru-RU');
let apartments = [], activePhotos = [], activeIndex = 0;
const escapeHTML = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const house = `<svg viewBox="0 0 90 90" fill="none" aria-hidden="true"><path d="M13 38 45 14l32 24M22 33v43h46V33M37 76V54h16v22M32 37h7v8h-7zm19 0h7v8h-7z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const camera = `<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><rect x="3" y="6" width="18" height="15" rx="3" stroke="currentColor" stroke-width="1.7"/><path d="m8 6 1-3h6l1 3" stroke="currentColor" stroke-width="1.7"/><circle cx="12" cy="13" r="4" stroke="currentColor" stroke-width="1.7"/></svg>`;
const title = a => a.rooms ? `${a.rooms}-комнатная · ${String(a.area).replace('.', ',')} м²` : 'Квартира в Тюмени';
const price = a => a.price ? `${format.format(a.price)} ₽` : 'Цена в объявлении';
const pathFor = a => `?apartment=${encodeURIComponent(a.id)}`;
const placeholder = () => `<div class="placeholder">${house}<span>Фотографии в объявлении</span></div>`;
function agent() {
  return `<aside class="sidebar"><section class="agent" aria-label="Ваш специалист"><div class="agent-label">С вами на каждом шаге</div><div class="agent-avatar" aria-hidden="true">ГБ</div><h2>Галина</h2><div class="agent-name">Борисова Галина Николаевна</div><p>Расскажу о квартирах, отвечу на вопросы и договорюсь о просмотре в удобное для вас время.</p><a class="agent-phone" href="tel:+79324075805">+7 (932) 407-58-05</a><a class="btn" href="tel:+79324075805">Позвонить Галине</a><div class="agent-footnote">Обсудим вашу будущую квартиру</div></section><div class="help-note"><strong>Покупка с заботой о вас</strong>От первого просмотра до ключей от вашей квартиры.</div></aside>`;
}
function card(a) {
  const image = a.photos?.length ? `<button class="photo-button" data-gallery="${a.id}" aria-label="Смотреть фотографии: ${escapeHTML(title(a))}"><img src="${a.photos[0]}" alt="${escapeHTML(title(a))}, ${escapeHTML(a.address)}" loading="lazy"><span class="photo-count">${camera} ${a.photos.length} фото</span></button>` : `<a href="${pathFor(a)}" target="_blank" rel="noopener" aria-label="Открыть карточку: ${escapeHTML(title(a))}">${placeholder()}</a>`;
  return `<article class="card">${image}<div class="card-body"><div class="card-meta"><span>Тюмень</span><span class="source">${escapeHTML(a.source)}</span></div><a class="card-link" href="${pathFor(a)}" target="_blank" rel="noopener"><h3>${escapeHTML(title(a))}</h3><div class="address">${escapeHTML(a.address || 'Адрес в объявлении')}</div>${a.district ? `<div class="district">${escapeHTML(a.district)}</div>` : ''}</a>${a.floor ? `<div class="facts">${a.floor} из ${a.floors} этажей${a.year ? ` · Дом ${a.year} года` : ''}</div>` : ''}${!a.photos?.length ? '<p class="missing-note">Подробности и фотографии доступны в исходном объявлении.</p>' : ''}<div class="card-bottom"><div><div class="price ${a.price ? '' : 'unknown'}">${price(a)}</div>${a.price ? `<div class="per-meter">${format.format(Math.round(a.price / a.area))} ₽/м²</div>` : ''}</div><a class="open-card" href="${pathFor(a)}" target="_blank" rel="noopener">Открыть карточку</a></div></div></article>`;
}
function renderList() {
  content.innerHTML = `<section class="hero"><div class="hero-text"><div class="eyebrow">ПЕРСОНАЛЬНАЯ ПОДБОРКА · ТЮМЕНЬ</div><h1>Ваша квартира<br>где-то здесь.</h1><p>Шесть вариантов, чтобы найти свой.<br>Посмотрите квартиры — остальное обсудим вместе.</p></div><div class="hero-art" aria-hidden="true"><svg viewBox="0 0 260 240" fill="none"><rect x="25" y="22" width="153" height="192" rx="22" transform="rotate(-10 25 22)" fill="#fff" fill-opacity=".12"/><rect x="65" y="26" width="158" height="194" rx="22" transform="rotate(7 65 26)" fill="#eeedff"/><path d="m98 118 48-40 48 40M110 109v65h70v-65M134 174v-36h22v36" stroke="#403fb8" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/><circle cx="214" cy="47" r="25" fill="#ff7b3a"/><path d="m203 47 7 7 14-16" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg></div></section><div class="content-layout"><section aria-label="Квартиры в подборке"><div class="section-top"><h2>Подобрано для вас<span class="count">${apartments.length} квартир</span></h2></div><div class="filters" aria-label="Количество комнат"><button class="filter" data-filter="all" aria-pressed="true">Все варианты</button><button class="filter" data-filter="1" aria-pressed="false">1-комнатные</button><button class="filter" data-filter="2" aria-pressed="false">2-комнатные</button></div><div class="list" id="list">${apartments.map(card).join('')}</div><p class="data-note">Данные с «Этажей» проверены 8 декабря 2026 года. Для объявлений Авито и Домклик цена, адрес и фотографии доступны по ссылке на источник. Актуальность предложений уточняйте у Галины.</p></section>${agent()}</div>`;
  content.querySelectorAll('[data-filter]').forEach(button => button.addEventListener('click', () => {
    content.querySelectorAll('[data-filter]').forEach(b => b.setAttribute('aria-pressed', String(b === button)));
    const filtered = apartments.filter(a => button.dataset.filter === 'all' || a.rooms === Number(button.dataset.filter));
    document.querySelector('#list').innerHTML = filtered.map(card).join('') || '<p class="empty">В этой категории пока нет квартир.</p>';
  }));
}
function renderDetail(a) {
  document.title = `${title(a)} — Формула`;
  document.querySelector('#crumb').innerHTML = '<a href="./">Ваша подборка</a>';
  const images = a.photos || [];
  content.innerHTML = `<a href="./" class="back">Вернуться к подборке</a><section class="detail-heading"><div><h1>${escapeHTML(title(a))}</h1><div class="address">${escapeHTML(a.address ? `Тюмень, ${a.address}` : 'Тюмень · Адрес в исходном объявлении')}</div>${a.district ? `<div class="district">${escapeHTML(a.district)}</div>` : ''}</div><div><div class="price ${a.price ? '' : 'unknown'}">${price(a)}</div>${a.price ? `<div class="per-meter">${format.format(Math.round(a.price / a.area))} ₽/м²</div>` : ''}</div></section><div class="detail-layout"><section>${images.length ? `<button class="photo-button detail-cover" data-gallery="${a.id}" aria-label="Открыть галерею фотографий"><img src="${images[0]}" alt="${escapeHTML(title(a))}"><span class="photo-count">${camera} ${images.length} фото</span></button><div class="detail-thumbs">${images.map((src,i) => `<button data-gallery="${a.id}" data-photo="${i}" aria-label="Открыть фото ${i+1}"><img src="${src}" alt="Фото ${i+1}" loading="lazy"></button>`).join('')}</div>` : `<div class="detail-missing"><h2>Познакомьтесь с квартирой</h2><p>Фотографии, цена и полное описание — в исходном объявлении на ${escapeHTML(a.source)}. Галина поможет уточнить детали и организовать просмотр.</p><a class="btn" style="margin-top:22px" href="${escapeHTML(a.url)}" target="_blank" rel="noopener noreferrer">Смотреть на ${escapeHTML(a.source)}</a></div>`}${a.area ? `<dl class="detail-facts"><div><dt>Общая площадь</dt><dd>${String(a.area).replace('.', ',')} м²</dd></div><div><dt>Комнаты</dt><dd>${a.rooms}</dd></div><div><dt>Этаж</dt><dd>${a.floor} из ${a.floors}</dd></div>${a.year ? `<div><dt>Год постройки</dt><dd>${a.year}</dd></div>` : ''}</dl>` : ''}${a.description ? `<div class="detail-description"><h2>О квартире</h2><p>${escapeHTML(a.description)}</p></div>` : ''}<a class="original-link" href="${escapeHTML(a.url)}" target="_blank" rel="noopener noreferrer">Исходное объявление на ${escapeHTML(a.source)}</a><p class="detail-source">Объект № ${escapeHTML(a.id)}${a.price ? ' · Данные на 8 декабря 2026 года' : ''}. Стоимость и наличие уточняйте у Галины.</p></section>${agent()}</div>`;
}
function showPhoto(index) {
  activeIndex = (index + activePhotos.length) % activePhotos.length;
  const image = document.querySelector('#gallery-photo');
  image.src = activePhotos[activeIndex]; image.alt = `Фотография квартиры ${activeIndex+1} из ${activePhotos.length}`;
  document.querySelector('#photo-counter').textContent = `${activeIndex+1} / ${activePhotos.length}`;
  document.querySelectorAll('#thumbnails button').forEach((b,i) => b.setAttribute('aria-current', String(i === activeIndex)));
  document.querySelector(`#thumbnails button[data-index="${activeIndex}"]`)?.scrollIntoView({block:'nearest',inline:'nearest'});
}
content.addEventListener('click', e => {
  const trigger = e.target.closest('[data-gallery]');
  if (!trigger) return;
  const a = apartments.find(a => a.id === trigger.dataset.gallery);
  if (!a?.photos?.length) return;
  activePhotos = a.photos;
  document.querySelector('#gallery-title').textContent = title(a);
  document.querySelector('#thumbnails').innerHTML = activePhotos.map((src,i) => `<button data-index="${i}" aria-label="Фото ${i+1}"><img src="${src}" alt="" loading="lazy"></button>`).join('');
  gallery.showModal(); showPhoto(Number(trigger.dataset.photo || 0));
});
document.querySelector('#thumbnails').addEventListener('click', e => {const button=e.target.closest('[data-index]');if(button)showPhoto(Number(button.dataset.index));});
document.querySelector('#close-gallery').addEventListener('click',()=>gallery.close());
document.querySelector('#prev-photo').addEventListener('click',()=>showPhoto(activeIndex-1));
document.querySelector('#next-photo').addEventListener('click',()=>showPhoto(activeIndex+1));
document.addEventListener('keydown',e=>{if(gallery.open){if(e.key==='ArrowLeft')showPhoto(activeIndex-1);if(e.key==='ArrowRight')showPhoto(activeIndex+1);}});
let touchStart = null;
document.querySelector('#gallery-photo').addEventListener('touchstart',e=>{touchStart=e.changedTouches[0].clientX;},{passive:true});
document.querySelector('#gallery-photo').addEventListener('touchend',e=>{if(touchStart!==null){const delta=e.changedTouches[0].clientX-touchStart;if(Math.abs(delta)>50)showPhoto(activeIndex+(delta<0?1:-1));touchStart=null;}},{passive:true});
fetch('apartments.json').then(r=>{if(!r.ok)throw Error('load');return r.json();}).then(data=>{
  apartments=data;
  const id=new URLSearchParams(location.search).get('apartment');
  const selected=apartments.find(a=>a.id===id);
  if(id && !selected){content.innerHTML='<section class="empty"><h1>Квартира не найдена</h1><a class="original-link" href="./">Вернуться к подборке</a></section>';return;}
  selected ? renderDetail(selected) : renderList();
}).catch(()=>{content.innerHTML='<section class="empty"><h2>Не удалось загрузить подборку</h2><p>Обновите страницу или позвоните Галине: <a href="tel:+79324075805">+7 (932) 407-58-05</a>.</p></section>';});
