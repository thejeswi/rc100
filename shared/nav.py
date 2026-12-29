#!/usr/bin/env python3
"""One place for the RC100 navigation. Edit MAIN or BEHIND, then run this: it rewrites the nav in every page.
   usage: python3 shared/nav.py   (finds pages next to it, and ../tryon/index.html in the build copy)"""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
# the two views of the same bike: address, name, icon (Swiss Post Design System, Apache 2.0, see tryon/ICONS-LICENSE.txt)
MAIN = [('/rc100/app/', '3D', '<path d="M19.01 11.76c-.27 0-.53.04-.79.08l-.89-2.5c.31.15.66.24 1.04.24 1.26 0 1.26-4.17 0-4.17-.68 0-1.29.28-1.7.71V3.18c-.01-.86-.72-1.56-1.58-1.56h-1.81c-.48 0-.87.39-.87.88s.39.88.87.88h1.62l.02 3.9H7.55l-.6-2.41h.8c.48 0 .87-.39.87-.88s-.39-.88-.87-.88H3.67c-.48 0-.87.39-.87.88s.39.88.87.88h1.47l.82 3.28-.9 3.66c-.1 0-.19-.03-.3-.03-2.7-.02-4.88 2.17-4.88 4.86s2.18 4.88 4.87 4.88 4.87-2.18 4.87-4.88c0-.79-.21-1.53-.54-2.19l6.46-4.9 1.03 2.89c-1.45.84-2.44 2.4-2.44 4.2 0 2.69 2.18 4.88 4.87 4.88s4.87-2.18 4.87-4.88-2.18-4.88-4.87-4.88ZM6.32 13.95c.1.06.2.12.29.19l-.41.31zm1.56 2.69c0 1.72-1.4 3.12-3.12 3.12s-3.12-1.4-3.12-3.12 1.33-3.04 2.99-3.11l-.72 2.9c-.09.36.06.74.37.94.31.21.72.19 1.01-.03l2.38-1.81c.13.35.21.72.21 1.11m.15-3.59a4.8 4.8 0 0 0-1.28-.85l.79-3.19h5.82zm10.98 6.71c-1.72 0-3.12-1.4-3.12-3.12 0-1.04.51-1.95 1.29-2.52l1.01 2.81c.13.36.46.58.82.58.1 0 .2-.02.3-.05a.88.88 0 0 0 .53-1.12l-1.01-2.81c.06 0 .12-.02.18-.02 1.72 0 3.12 1.4 3.12 3.12s-1.4 3.12-3.12 3.12Z"/>'), ('/rc100/app/#go=upgrades', 'Table', '<path d="M6 11.13h12v1.75H6zm1.5 7.75h9v-1.75h-9zM3 5.13v1.75h18V5.13z"/>')]
BEHIND = [('/rc100/model/', 'How it’s built'), ('/rc100/model/refs.html', 'Reference pictures')]
PAGES = {'index.html': '/rc100/', 'parts/index.html': '/rc100/parts/', 'photos/index.html': '/rc100/shoot/',
         'model/index.html': '/rc100/model/', 'model/refs.html': '/rc100/model/refs.html', 'plan/index.html': '/rc100/plan/', 'tryon/index.html': '/rc100/tryon/',
         'model/tryon/index.html': '/rc100/tryon/', '../tryon/index.html': '/rc100/tryon/'}

def nav(url):
    a = lambda u, t, c='': f'<a {c}href="{u}"' + (' aria-current="page"' if u == url else '') + f'>{t}</a>'
    card = ' card' if 'tryon' in url else ''
    out = f'<nav class="sitenav{card}" aria-label="RC100"><div class="in">' + a('/rc100/', 'RC100', 'class="brand" ') + '<div class="switch">' + ''.join(a(u, f'<svg viewBox="0 0 24 24" aria-hidden="true">{i}</svg><span>{t}</span>') for u, t, i in MAIN) + '</div></div></nav>'
    if any(url == u for u, _ in BEHIND):
        out += '\n<nav class="subnav" aria-label="Behind the model"><div class="in">' + ''.join(a(*m) for m in BEHIND) + '</div></nav>'
    return '<!-- nav: made by shared/nav.py -->\n' + out + '\n<!-- /nav -->'

if __name__ == '__main__':
    for f, url in PAGES.items():
        p = os.path.join(ROOT, f)
        if not os.path.exists(p): continue
        s = open(p, encoding='utf-8').read()
        s = re.sub(r'[ \t]*<!-- nav:.*?<!-- /nav -->\n?', '', s, flags=re.S)
        s = re.sub(r'[ \t]*<nav class="sitenav.*?</nav>\n?', '', s, flags=re.S)
        s, n = re.subn(r'(<body[^>]*>)\n?', lambda m: m[1] + '\n' + nav(url) + '\n', s, count=1)
        assert n == 1, f
        open(p, 'w', encoding='utf-8').write(s); print('nav ->', f)
