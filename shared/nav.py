#!/usr/bin/env python3
"""One place for the RC100 navigation. Edit MAIN or BEHIND, then run this: it rewrites the nav in every page.
   usage: python3 shared/nav.py   (finds pages next to it, and ../tryon/index.html in the build copy)"""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MAIN = [('/rc100/tryon/', '3D bike'), ('/rc100/parts/', 'Parts'), ('/rc100/care/', 'Care')]
BEHIND = [('/rc100/model/', 'How it’s built'), ('/rc100/model/refs.html', 'Reference pictures')]
PAGES = {'index.html': '/rc100/', 'parts/index.html': '/rc100/parts/', 'care/index.html': '/rc100/care/', 'photos/index.html': '/rc100/shoot/',
         'model/index.html': '/rc100/model/', 'model/refs.html': '/rc100/model/refs.html', 'plan/index.html': '/rc100/plan/', 'tryon/index.html': '/rc100/tryon/',
         'model/tryon/index.html': '/rc100/tryon/', '../tryon/index.html': '/rc100/tryon/'}

def nav(url):
    a = lambda u, t, c='': f'<a {c}href="{u}"' + (' aria-current="page"' if u == url else '') + f'>{t}</a>'
    card = ' card' if 'tryon' in url else ''
    out = f'<nav class="sitenav{card}" aria-label="RC100"><div class="in">' + a('/rc100/', 'RC100', 'class="brand" ') + ''.join(a(*m) for m in MAIN) + '</div></nav>'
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
