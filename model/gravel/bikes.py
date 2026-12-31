"""The gravel bikes: maker-published numbers, looks and parts. One entry = one bike.
geo is in mm and degrees, copied from the maker's size table. Colours are read off the maker's own photo of that colour.
Everything here is checked against `source`; anything not on that page is left out or says so."""

BIKES = {
    'grizl': dict(
        brand='Canyon', name='Grizl 7', model='Canyon Grizl 7', years='2021 to 2025 frame', size='M',
        source='https://www.canyon.com/en-de/gravel-bikes/adventure/grizl/',
        geo=dict(stack=579, reach=402, ha=71.5, sa=73.5, ht=141, st=522, cs=435, wb=1045, bbdrop=75),
        tyre=45, stem=80, bar=420, crank=172.5, rings=(46, 30), cogs=(11, 13, 15, 17, 19, 21, 23, 25, 27, 30, 34), cage=92, cage_deg=4, maker='shimano',
        ss_drop=65, cs_drop=22, dt=1.0, decal='CANYON', decal_size=66,
        colour=dict(frame='#cfe6da', fork='#cfe6da', decal='#17181a', tyre_side='#8a5a36', tape='#1b1c1e', saddle='#1b1c1e')),
    'diverge': dict(
        brand='Specialized', name='Diverge 4', model='Specialized Diverge 4 Comp Alloy', years='2026', size='54',
        source='https://www.specialized.com/us/en/diverge-4-comp-alloy-sram-apex/p/4223512',
        geo=dict(stack=592, reach=387, ha=71, sa=74, ht=116, st=470, cs=430, wb=1041, bbdrop=85, fork=391, rake=55),
        tyre=45, stem=80, bar=420, crank=172.5, rings=(40,), cogs=(11, 13, 15, 17, 19, 22, 25, 28, 32, 36, 42, 50), cage=108, cage_deg=-20, maker='sram',
        ss_drop=88, cs_drop=14, dt=1.1, swat=True, decal='SPECIALIZED', decal_size=44,
        colour=dict(frame='#7f8b8c', fork='#7f8b8c', decal='#23352f', tyre_side='#1c1c1d', tape='#a9acad', saddle='#dcdcd8')),
    'checkpoint': dict(
        brand='Trek', name='Checkpoint', model='Trek Checkpoint ALR 5 Gen 3', years='2026', size='M',
        source='https://www.trekbikes.com/us/en_US/bikes/bikepacking-touring-bikes/checkpoint/checkpoint-alr/f/F224-2/',
        geo=dict(stack=589, reach=391, ha=71.8, sa=73.2, ht=140, st=505, cs=435, wb=1041, bbdrop=76),
        tyre=42, stem=80, bar=420, crank=170, rings=(40,), cogs=(11, 12, 13, 15, 17, 19, 21, 24, 28, 32, 38, 44), cage=112, cage_deg=-18, maker='sram',
        ss_drop=100, cs_drop=0, dt=1.06, decal='TREK', decal_size=74,
        colour=dict(frame='#8c7a71', fork='#8c7a71', decal='#c9b7a4', tyre_side='#b98d4c', tape='#26272a', saddle='#1b1c1e')),
    'revolt': dict(
        brand='Giant', name='Revolt 1', model='Giant Revolt 1', years='2026', size='M',
        source='https://www.giant-bicycles.com/de/revolt-1',
        geo=dict(stack=586, reach=387, ha=71.5, sa=73.5, ht=150, st=470, cs=430, wb=1030, bbdrop=80),
        tyre=38, stem=70, bar=440, crank=172.5, rings=(46, 32), cogs=(11, 13, 15, 17, 19, 21, 24, 28, 33, 39), cage=100, cage_deg=0, maker='shimano',
        ss_drop=95, cs_drop=0, dt=1.08, dpost=True, decal='Giant', decal_size=78,
        colour=dict(frame='#98483d', fork='#98483d', decal='#2a2a2a', tyre_side='#1c1c1d', tape='#26272a', saddle='#1b1c1e')),
    'nuroad': dict(
        brand='Cube', name='Nuroad Race', model='Cube Nuroad Race', years='2026', size='M',
        source='https://www.cube.eu/de-de/cube-nuroad-race-inkgrey-n-grey/1135500',
        geo=dict(stack=589, reach=390, ha=71.5, sa=73.9, ht=165, st=490, cs=440, wb=1046, bbdrop=70),
        tyre=45, stem=90, bar=420, crank=170, rings=(48, 31), cogs=(11, 12, 13, 14, 15, 17, 19, 21, 24, 28, 32, 36), cage=98, cage_deg=4, maker='shimano',
        ss_drop=90, cs_drop=0, dt=1.08, clean=True, decal='CUBE', decal_size=60,
        colour=dict(frame='#566778', fork='#566778', decal='#a3adb7', tyre_side='#1c1c1d', tape='#26272a', saddle='#1b1c1e')),
}
