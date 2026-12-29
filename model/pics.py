#!/usr/bin/env python3
"""Pictures for the web pages, from the PNG renders: model/pics/*.webp (quality 96, looks the same at a tenth of the size) and small ones for lists.
   usage: python3 pics.py <site root>"""
import os, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = sys.argv[1]; OUT = os.path.join(ROOT, 'model', 'pics'); os.makedirs(OUT, exist_ok=True)
CROPS = ['01-cockpit', '02-crankset', '03-rear-derailleur', '04-front-brake', '05-rear-brake', '06-rear-hub', '07-saddle-post', '08-headtube']
for f in ['rc100_hero', 'rc100_side'] + ['crops/' + c for c in CROPS]:
    a = Image.open(os.path.join(HERE, f + '.png')).convert('RGB'); n = os.path.basename(f)
    a.save(os.path.join(OUT, n + '.webp'), quality=96, method=6)
    if f.startswith('crops/'): a.resize((192, 144), Image.LANCZOS).save(os.path.join(OUT, n + '-s.webp'), quality=92, method=6)
    if n == 'rc100_side': a.save(os.path.join(ROOT, 'shared', 'bike.webp'), quality=82, method=6)
