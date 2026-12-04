"""One-off importer: turns the Squarespace export (export.json + img/) into
clean JSON data files and web images for the Astro site.

Usage: python3 -I scripts/import_squarespace.py <export_dir> <site_dir>
"""
import hashlib, html, json, re, shutil, sys
from datetime import datetime, timezone
from pathlib import Path
from bs4 import BeautifulSoup, NavigableString, Tag

EXP = Path(sys.argv[1]); SITE = Path(sys.argv[2])
d = json.load(open(EXP / 'export.json'))
manifest = d['imageManifest']
MEDIA = SITE / 'public' / 'media'; MEDIA.mkdir(parents=True, exist_ok=True)
missing = set()

def norm(u):
    if not u: return None
    u = html.unescape(u).split('?')[0]
    if u.startswith('//'): u = 'https:' + u
    return u

def local(u):
    """Copy an image to public/media and return its web path."""
    u = norm(u)
    if not u: return None
    m = manifest.get(u)
    if not m:
        missing.add(u); return None
    src = EXP / m['file']
    if not src.exists():
        missing.add(u); return None
    stem = re.sub(r'[^a-z0-9]+', '-', Path(u).stem.lower()).strip('-')[:40] or 'img'
    h = hashlib.sha1(u.encode()).hexdigest()[:6]
    name = f'{stem}-{h}{src.suffix}'
    dst = MEDIA / name
    if not dst.exists(): shutil.copy(src, dst)
    return f'/media/{name}'

def dims(u):
    m = manifest.get(norm(u) or '')
    if not m or not m.get('w'): return None, None
    s = min(1, 1400 / max(m['w'], m['h']))
    return round(m['w'] * s), round(m['h'] * s)

INTERNAL = {
    '/people': '/people/', '/research': '/research/', '/publications': '/publications/',
    '/resources': '/resources/', '/news': '/news/', '/contact': '/contact/',
    '/nmdar-symp': '/events/nmdar-symposium-2025/', '/': '/',
}

def fix_href(h):
    if not h: return None
    h = html.unescape(h).strip()
    h = re.sub(r'^https?://(www\.)?braincircuitsbehavior\.(org|squarespace\.com)', '', h) or '/'
    if h.startswith('/news-posts/'): return '/news/' + h.split('/')[2].split('?')[0] + '/'
    if h.startswith('/people-posts/'): return '/people/' + slug_for_people.get(h.split('/')[2], h.split('/')[2]) + '/'
    if h.startswith('/organizers/'): return '/events/nmdar-symposium-2025/#' + h.split('/')[2]
    if h in INTERNAL: return INTERNAL[h]
    if h.startswith('/s/'): return 'https://braincircuitsbehavior.org' + h
    if ' ' in h: return None
    if re.match(r'^https?://', h) or h.startswith('mailto:') or h.startswith('#') or h.startswith('/'): return h
    if re.match(r'^[\w.-]+\.(org|com|net|es|cat|io)\b', h): return 'https://' + h
    return None  # junk such as "https://Aquí puedes ..."

ALLOWED = {'p', 'a', 'strong', 'b', 'em', 'i', 'ul', 'ol', 'li', 'br', 'h2', 'h3', 'h4', 'blockquote', 'img', 'iframe', 'figure', 'figcaption', 'sup', 'sub', 'code', 'pre', 'hr'}

def clean_html(raw, drop_first_img=None):
    if not raw: return '', []
    soup = BeautifulSoup(raw, 'html.parser')
    for t in soup(['script', 'style', 'noscript', 'button', 'svg', 'form', 'input']): t.decompose()
    images = []
    # Video blocks keep their embed in data-html
    for v in soup.select('[data-html]'):
        emb = BeautifulSoup(html.unescape(v['data-html']), 'html.parser').find('iframe')
        if emb:
            new = soup.new_tag('iframe', src=emb.get('src', ''), allowfullscreen='', loading='lazy', title='Video')
            v.replace_with(new)
    # Gallery blocks -> marker element we can render as a grid
    for g in soup.select('.sqs-gallery, .gallery-grid, .gallery-masonry, .gallery-slideshow, .sqs-gallery-container, .gallery-reel'):
        imgs = []
        for im in g.find_all('img'):
            src = local(im.get('data-src') or im.get('src') or im.get('data-image'))
            if src and src not in imgs: imgs.append(src)
        div = soup.new_tag('div', **{'class': 'gallery'})
        for s in imgs:
            div.append(soup.new_tag('img', src=s, alt='', loading='lazy'))
        g.replace_with(div)
    # Image blocks -> figure + caption
    for blk in soup.select('.image-block, .sqs-block-image'):
        im = blk.find('img')
        if not im: blk.decompose(); continue
        src = local(im.get('data-src') or im.get('src') or im.get('data-image'))
        cap = blk.select_one('.image-caption, figcaption')
        alt = im.get('alt', '')
        link = blk.find('a', href=True)
        fig = soup.new_tag('figure')
        if src:
            w, h = dims(im.get('data-src') or im.get('src'))
            attrs = {'src': src, 'alt': '' if re.search(r'\.(png|jpe?g|webp)$', alt, re.I) else alt, 'loading': 'lazy'}
            if w: attrs.update(width=str(w), height=str(h))
            img = soup.new_tag('img', **attrs)
            href = fix_href(link['href']) if link else None
            if href and href != 'null':
                a = soup.new_tag('a', href=href); a.append(img); fig.append(a)
            else:
                fig.append(img)
            images.append(src)
        if cap and cap.get_text(strip=True):
            fc = soup.new_tag('figcaption'); fc.string = cap.get_text(' ', strip=True); fig.append(fc)
        blk.replace_with(fig)
    for im in soup.find_all('img'):
        if im.get('src', '').startswith('/media/'): continue
        src = local(im.get('data-src') or im.get('src') or im.get('data-image'))
        if src: im.attrs = {'src': src, 'alt': im.get('alt', ''), 'loading': 'lazy'}; images.append(src)
        else: im.decompose()
    for h in soup.find_all('h1'): h.name = 'h2'
    # unwrap everything not allowed
    for t in list(soup.find_all(True)):
        if t.name not in ALLOWED and not (t.name == 'div' and 'gallery' in (t.get('class') or [])):
            t.unwrap()
    for t in soup.find_all(True):
        if t.name == 'a':
            href = fix_href(t.get('href'))
            if not href or href == 'null': t.unwrap(); continue
            t.attrs = {'href': href}
        elif t.name == 'b': t.name = 'strong'
        elif t.name == 'i': t.name = 'em'
        elif t.name in ('img', 'iframe', 'div'):
            pass
        else:
            t.attrs = {}
    out = str(soup)
    out = out.replace('\xa0', ' ')
    out = re.sub(r'<p>\s*(<br/?>\s*)*</p>', '', out)
    out = re.sub(r'<(h[234])>\s*</\1>', '', out)
    out = re.sub(r'<a href="[^"]*">\s*</a>', '', out)
    out = re.sub(r'\n{2,}', '\n', out).strip()
    if drop_first_img:
        pass
    return out, images

def text_of(raw):
    return BeautifulSoup(raw or '', 'html.parser').get_text(' ', strip=True).replace('\xa0', ' ')

def date_of(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime('%Y-%m-%d')

def slugify(s):
    import unicodedata
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')

DATA = SITE / 'src' / 'data'; DATA.mkdir(parents=True, exist_ok=True)

# ---------- People ----------
pp = d['collections']['/people-posts']
slug_for_people = {i['urlId']: slugify(i['title']) for i in pp}
order = [m for m in re.findall(r'\]\(/people-posts/([^)]+)\)', d['pages']['/people']['text'])]
seen = []
for o in order:
    if o not in seen: seen.append(o)
people = []
byid = {i['urlId']: i for i in pp}
for uid in seen:
    i = byid[uid]
    lines = [l.strip() for l in BeautifulSoup(re.sub(r'<br\s*/?>|</p>', '\n', i['excerpt'] or ''), 'html.parser').get_text().split('\n') if l.strip()]
    role = lines[0] if lines else ''
    email = ''
    for l in lines[1:]:
        m = re.sub(r'\s*\[+\s*at\s*\]+\s*', '@', l).replace(' [dot] ', '.').replace(' ', '')
        if '@' in m: email = m.lower()
    bio, imgs = clean_html(i['body'])
    people.append({'slug': slugify(i['title']), 'name': i['title'].strip(), 'role': role, 'email': email,
                   'photo': local(i['assetUrl']), 'bio': bio, 'oldUrl': i['url']})
for x in people:
    if x['slug'] == 'carles-sindreu': x['role'] = 'Principal Investigator'  # Hernando, 2026-12-04
json.dump(people, open(DATA / 'people.json', 'w'), ensure_ascii=False, indent=1)
hidden = [i['title'] for i in pp if i['urlId'] not in seen]

# Alumni + collaborators from the people page HTML
soup = BeautifulSoup(d['pages']['/people']['mainContent'], 'html.parser')
txt_blocks = []
for blk in soup.select('.sqs-html-content'):
    txt_blocks.append(blk)
alumni, collabs = [], []
mode = None
for blk in txt_blocks:
    for el in blk.find_all(['h1', 'h2', 'h3', 'p']):
        t = re.sub(r'\s+([,.)])', r'\1', el.get_text(' ', strip=True).replace('\xa0', ' '))
        if el.name in ('h1', 'h2', 'h3'):
            if 'Alumni' in t: mode = 'a'
            elif 'Collaborator' in t: mode = 'c'
            else: mode = None
            continue
        if not t or mode is None: continue
        a = el.find('a', href=True)
        link = fix_href(a['href']) if a else None
        if link and 'squarespace.com/barccsyn' in (a['href'] if a else ''): link = 'https://barccsyn.org/groups/hyafil-lab'
        if mode == 'a':
            alumni.append({'text': t, 'link': link, 'name': a.get_text(' ', strip=True) if a else None})
        else:
            collabs.append({'text': t, 'link': link, 'name': a.get_text(' ', strip=True) if a else None})
def split_alum(a):
    t = a['text'].replace('Postoc', 'Postdoc')
    m = re.match(r'^(.*?)\s*\((former[^)]*)\)\s*$', t)
    main, was = (m.group(1), m.group(2)) if m else (t, '')
    name = a['name']
    if not name:
        mm = re.match(r"^(.*?)(?:,\s*|\s+(?=Postdoc|Department|Computational))(.*)$", main)
        name, now = (mm.group(1), mm.group(2)) if mm else (main, '')
    else:
        now = main.replace(name, '', 1).strip(' ,')
    return {'name': name.strip(), 'now': now.strip(), 'was': was[0].upper() + was[1:] if was else '', 'link': a['link']}
alumni = [split_alum(a) for a in alumni]
collabs = [{'name': c['name'] or c['text'], 'where': (c['text'].replace(c['name'], '', 1).strip() if c['name'] else ''), 'link': c['link']} for c in collabs]
json.dump({'alumni': alumni, 'collaborators': collabs}, open(DATA / 'people-extra.json', 'w'), ensure_ascii=False, indent=1)

# ---------- News ----------
news = []
for i in d['collections']['/news-posts']:
    body, imgs = clean_html(i['body'])
    cats = [c for c in (i['categories'] or []) + (i['tags'] or []) if not re.fullmatch(r'\d{4}', c)]
    news.append({'slug': i['urlId'], 'title': i['title'].strip(), 'date': date_of(i['publishOn']),
                 'summary': text_of(i['excerpt']), 'image': local(i['assetUrl']) or (imgs[0] if imgs else None),
                 'tags': sorted(set(c.lower() for c in cats)), 'body': body})
news.sort(key=lambda n: n['date'], reverse=True)
json.dump(news, open(DATA / 'news.json', 'w'), ensure_ascii=False, indent=1)

# ---------- Organizers / symposium ----------
orgs = []
for i in d['collections']['/organizers']:
    body, _ = clean_html(i['body'])
    bs = BeautifulSoup(body, 'html.parser')
    for fig in bs.find_all('figure'):
        cap = fig.find('figcaption')
        t = cap.get_text(' ', strip=True) if cap else ''
        t = re.sub(r'^' + re.escape(i['title'].strip()) + r'\.?\s*', '', t)
        t = re.sub(r'^Tíffany Oña Jodar\.\s*', '', t)
        if t:
            np = bs.new_tag('p'); np.string = t; fig.replace_with(np)
        else:
            fig.decompose()
    body = str(bs).strip()
    orgs.append({'slug': i['urlId'], 'name': i['title'].strip(), 'affiliation': text_of(i['excerpt']),
                 'photo': local(i['assetUrl']), 'bio': body})
json.dump(orgs, open(DATA / 'symposium-speakers.json', 'w'), ensure_ascii=False, indent=1)

# ---------- Pages as cleaned HTML ----------
pages = {}
for p, v in d['pages'].items():
    body, imgs = clean_html(v['mainContent'])
    pages[p] = {'title': v['title'], 'html': body, 'images': imgs}
# (cleaned page HTML is not saved; the pages are written by hand)

# home slideshow images (first gallery on home)
home = BeautifulSoup(d['pages']['/']['mainContent'], 'html.parser')
slides = []
g0 = home.select_one('.sqs-gallery, .gallery-slideshow, .sqs-gallery-container')
for im in (g0.find_all('img') if g0 else []):
    u = im.get('data-src') or im.get('src')
    src = local(u)
    if src and src not in [s['src'] for s in slides]:
        slides.append({'src': src, 'alt': im.get('alt', '')})
json.dump(slides, open(DATA / 'home-slides.json', 'w'), ensure_ascii=False, indent=1)

print('people', len(people), 'hidden', hidden)
print('alumni', len(alumni), 'collabs', len(collabs))
print('news', len(news), 'orgs', len(orgs), 'slides', len(slides))
print('missing images', len(missing))
for m in sorted(missing)[:30]: print('  ', m)

# ---------- Publications ----------
ps = BeautifulSoup(d['pages']['/publications']['mainContent'], 'html.parser')
pubs = []
def pub_groups():
    for p in ps.select('.sqs-html-content > p'):
        raw = re.sub(r'<br\s*/?>', '\n', str(p))
        all_lines = [re.sub(r'\s+', ' ', l).strip(' |') for l in BeautifulSoup(raw, 'html.parser').get_text().replace('\xa0', ' ').split('\n')]
        group = []
        for l in all_lines + ['']:
            if l: group.append(l)
            elif group:
                yield p, group; group = []
for p, lines in pub_groups():
    if not lines: continue
    full = ' '.join(lines)
    doi = re.search(r'(?:doi\.org/|doi:\s*)(10\.\d{4,}/[^\s,;)]+)', full, re.I)
    doi = doi.group(1).rstrip('.') if doi else None
    gtxt = re.sub(r'\s+', ' ', ' '.join(lines))
    links = [fix_href(a.get('href')) for a in p.find_all('a', href=True)
             if (t := re.sub(r'\s+', ' ', a.get_text(' ').replace('\xa0', ' ')).strip(' |')) and len(t) > 3 and t[:25] in gtxt]
    links = [l for l in links if l and l.startswith('http') and 'awstrack' not in l]
    url = links[0] if links else (f'https://doi.org/{doi}' if doi else None)
    years = re.findall(r'\b(19[89]\d|20[0-3]\d)\b', ' '.join(lines[2:]) or full)
    years = [int(y) for y in years if int(y) <= 2027]
    year = years[-1] if years else None
    if len(lines) == 1:
        title, authors, venue = lines[0], '', ''
    else:
        title, authors, venue = lines[0], lines[1], ' '.join(lines[2:])
    venue = re.sub(r'\s*(https?://\S+|doi:\s*\S+)', '', venue).strip(' .;,') if venue else ''
    venue = re.sub(r'\s+([,.:;])', r'\1', venue)
    authors = re.sub(r'\s+([,.])', r'\1', authors)
    pubs.append({'title': title.rstrip('.'), 'authors': authors, 'venue': venue, 'year': year, 'url': url, 'doi': doi,
                 'preprint': bool(re.search(r'biorxiv|psyarxiv|arxiv|preprint|osf\.io', full, re.I))})
# manual fixes for entries the old page ran together
fixed = []
for x in pubs:
    if x['title'].startswith('Country-level gender inequality'):
        fixed.append({**x, 'venue': 'Proc Natl Acad Sci U S A. 2023 May 16; 120(20): e2218782120', 'preprint': False})
        fixed.append({'title': 'Recurrent networks endowed with structural priors explain suboptimal animal behavior',
                      'authors': 'Manuel Molano-Mazón, Yuxiu Shao, Daniel Duque, Guangyu Robert Yang, Srdjan Ostojic and Jaime de la Rocha',
                      'venue': 'Current Biology 33(4), p622-638', 'year': 2023, 'url': 'https://doi.org/10.1016/j.cub.2022.12.044',
                      'doi': '10.1016/j.cub.2022.12.044', 'preprint': False})
        continue
    if x['title'].startswith('Pinging the brain') and not x['year']: x['year'] = 2021
    fixed.append(x)
pubs = fixed
json.dump(pubs, open(DATA / 'publications.json', 'w'), ensure_ascii=False, indent=1)
print('pubs', len(pubs), 'no year', [x['title'][:50] for x in pubs if not x['year']])

# Images referenced directly from hand-written pages
for u in manifest:
    if any(k in u for k in ['figure_website_project_priors', 'Figure_WM_headfixed', '4X4VHZIEDZQ5N7WENJ8I/fig1.png',
                            'raw+data5', 'up_down_states', 'raster_191', '55fc26ac']):
        local(u)
