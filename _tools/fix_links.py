#!/usr/bin/env python3
"""Fix links in old posts that point at bittercoder.com, which is no longer ours.

Run from the repository root. Safe to run more than once. Addresses that appear as text, such as
sample email addresses in code listings, are left alone: only links and images are changed.
"""
import collections, glob, html, os, re, subprocess
from urllib.parse import parse_qs, unquote, urlsplit

OURS = re.compile(r'^https?://((blog|wiki|www)\.)?bittercoder\.com(?=[/?#]|$)', re.I)
files = subprocess.check_output(['git', '-c', 'core.quotepath=off', 'ls-files'], text=True).split('\n')
files = {f for f in files if f and not f.startswith(('_', '.'))}
by_name = collections.defaultdict(list)
for f in files:
    by_name[os.path.basename(f).lower()].append(f)

slugs, wp = {}, {}
for post in glob.glob('_posts/*'):
    slug = re.sub(r'^\d+-\d+-\d+-', '', os.path.basename(post)).rsplit('.', 1)[0]
    slugs[slug.lower()] = slug
    front = open(post, encoding='utf-8').read().split('---', 2)[1]
    for m in re.finditer(r'^(?:wordpress_url|url):.*?\?p=(\d+)', front, re.M):
        wp[m.group(1)] = slug

counts, lost = collections.Counter(), []

def unwrap(url):
    """Follow the old ct.ashx click-tracker to the address it was wrapping."""
    while OURS.match(url) and urlsplit(url).path.lower() == '/ct.ashx':
        inner = parse_qs(urlsplit(url).query).get('url')
        if not inner:
            break
        url = inner[0]
        counts['click-tracker unwrapped'] += 1
    return url

def resolve(url):
    """A replacement address for one of our old links, or None if there is nowhere to point."""
    parts = urlsplit(url)
    path = unquote(parts.path).strip('/')
    tail = f'#{parts.fragment}' if parts.fragment else ''
    host = parts.netloc.lower()
    if host.startswith('wiki.'):
        return None
    if path in files:
        counts['file in repo'] += 1
        return parts.path + tail
    same = by_name.get(os.path.basename(path).lower(), [])
    if path and len(same) == 1 and re.search(r'\.(png|jpe?g|gif|zip|pdf)$', path, re.I):
        counts['file found under another path'] += 1
        return '/' + same[0]
    query = parse_qs(parts.query)
    if not path and query.get('p', [''])[0] in wp:
        counts['link to a post'] += 1
        return f'/{wp[query["p"][0]]}/' + tail
    if path.lower() in slugs:
        counts['link to a post'] += 1
        return f'/{slugs[path.lower()]}/' + tail
    if not path and not parts.query:
        counts['link to the blog home'] += 1
        return '/' + tail
    return None

def attr(tag, name):
    m = re.search(rf'\b{name}\s*=\s*("([^"]*)"|\'([^\']*)\')', tag, re.I)
    return (m, html.unescape(m.group(2) if m.group(2) is not None else m.group(3))) if m else (None, None)

def set_attr(tag, match, name, value):
    return tag[:match.start()] + f'{name}="{html.escape(value)}"' + tag[match.end():]

def fix_img(m):
    tag = m.group(0)
    at, src = attr(tag, 'src')
    if not src or not OURS.match(src):
        return tag
    new = resolve(src)
    if new:
        return set_attr(tag, at, 'src', new)
    counts['image lost'] += 1
    lost.append((post, src))
    _, alt = attr(tag, 'alt')
    return f'<em>[image lost{": " + html.escape(alt) if alt else ""}]</em>'

def fix_anchor(m):
    opening, text, closing = m.group(1), m.group(2), m.group(3)
    at, href = attr(opening, 'href')
    if not href or not OURS.match(href):
        return m.group(0)
    target = unwrap(href)
    new = resolve(target) if OURS.match(target) else target
    if new is None:
        counts['dead link removed, text kept'] += 1
        return text
    return set_attr(opening, at, 'href', new) + text + closing

def fix_markdown(m):
    text, target = m.group(1), unwrap(m.group(2))
    new = resolve(target) if OURS.match(target) else target
    if new is None:
        counts['dead link removed, text kept'] += 1
        return text
    return f'[{text}]({new})'

for post in sorted(glob.glob('_posts/*')):
    source = open(post, encoding='utf-8', newline='').read()
    _, front, body = source.split('---', 2)
    new = re.sub(r'<img\b[^>]*>', fix_img, body, flags=re.I)
    new = re.sub(r'(<a\b[^>]*>)(.*?)(</a\s*>)', fix_anchor, new, flags=re.I | re.S)
    new = re.sub(r'\[([^\]\n]*)\]\((https?://[^)\s]*bittercoder\.com[^)\s]*)\)', fix_markdown, new)
    if new != body:
        counts['posts changed'] += 1
        open(post, 'w', encoding='utf-8', newline='').write(f'---{front}---{new}')

for rule, n in sorted(counts.items()):
    print(f'{n:5}  {rule}')
if lost:
    with open('_tools/lost_images.txt', 'w') as out:
        out.writelines(f'{p}\t{u}\n' for p, u in sorted(lost))
left = [(p, m) for p in glob.glob('_posts/*')
        for m in re.findall(r'(?:src|href)\s*=\s*["\']https?://(?:[a-z]+\.)?bittercoder\.com[^"\']*|\]\(https?://(?:[a-z]+\.)?bittercoder\.com[^)]*',
                            open(p, encoding='utf-8').read().split('---', 2)[2], re.I)]
print(f'{len(left)} links or images still pointing at bittercoder.com')
for p, m in left[:10]:
    print('  ', p, m)
