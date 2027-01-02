"""The gravel bikes: maker-published numbers, looks and parts. One entry = one bike.
geo is in mm and degrees, copied from the maker's size table. Colours are read off the maker's own photo of that colour.
Everything here is checked against `source`; anything not on that page is left out or says so.

The shape of the tubes is read off the maker's side picture, laid over the model so that both axles meet. All in mm:
  tt, dt   top and down tube: part of its length, width, height, how far its middle lies above the straight line
  ss       seat stay, seen from the side: x from the crank, z above the ground, from the seat tube to the dropout; ss_h its height
  cs       chainstay: part of its length from the crank, how far it hangs below the straight line, height; cs_l the same hang on the left
  st       how thick the seat tube looks; fork how thick the fork looks, 1 = 47 mm at the top; fork_bolts on each leg
  side     where the coloured part of the sidewall starts and ends, degrees from the middle of the tread
  crank_deg, guard (on the chainstay), hose (where the brake hoses go in), mark (on the crank arm), rim_mark, tips (dark ends of the fork)
The letters are in logos.py."""

BIKES = {
    'grizl': dict(
        brand='Canyon', name='Grizl 7', model='Canyon Grizl 7', years='2021 to 2025 frame', size='M',
        source='https://www.canyon.com/en-de/gravel-bikes/adventure/grizl/',
        geo=dict(stack=579, reach=402, ha=71.5, sa=73.5, ht=141, st=522, cs=435, wb=1045, bbdrop=75),
        tyre=45, stem=80, bar=420, crank=172.5, rings=(46, 30), cogs=(11, 13, 15, 17, 19, 21, 23, 25, 27, 30, 34), cage=92, cage_deg=4, maker='shimano',
        tt=((0, 29, 58, -28), (.05, 30, 50, -25), (.10, 31, 37, -19), (.16, 32, 28, -14), (.30, 33, 28, -11), (.50, 34, 29, -9), (.70, 35, 29, -5), (.85, 36, 31, -4), (.93, 37, 38, -7), (1, 38, 58, -16)),
        dt=((0, 46, 50, 0), (.12, 50, 54, 0), (.20, 50, 56, 2), (.35, 50, 57, 9), (.50, 49, 57, 18), (.70, 48, 58, 28), (.82, 47, 61, 33), (.91, 45, 66, 34), (1, 43, 66, 30)),
        ss=((-118, 700), (-205, 610), (-310, 500), (-410, 397)), ss_h=17, cs=((0, 20, 42), (.18, 40, 46), (.25, 40, 46), (.35, 35, 44), (.48, 27, 39), (.70, 13, 31), (.82, 8, 23), (1, 0, 21)), cs_l=0,
        st=33, fork=1.0, fork_bolts=3, side=(73, 146), crank_deg=-10, guard='long', hose='side', mark='GRX', rim_mark='DT SWISS', tips=True,
        colour=dict(frame='#b2bcad', fork='#b2bcad', paint=(0, .5), decal='#25292d', tyre_side='#9c6544', tape='#3f4044', saddle='#1b1c1e', chain=('#b7b6b3', '#848381'), cogs=('#cfc9be', '#8d877d'))),
    'diverge': dict(
        brand='Specialized', name='Diverge 4', model='Specialized Diverge 4 Comp Alloy', years='2026', size='54',
        source='https://www.specialized.com/us/en/diverge-4-comp-alloy-sram-apex/p/4223512',
        geo=dict(stack=592, reach=387, ha=71, sa=74, ht=116, st=470, cs=430, wb=1041, bbdrop=85, fork=391, rake=55),
        tyre=45, stem=80, bar=420, crank=172.5, rings=(40,), cogs=(11, 13, 15, 17, 19, 22, 25, 28, 32, 36, 42, 50), cage=108, cage_deg=-20, maker='sram',
        tt=((0, 29, 32, 2), (.05, 30, 23, 7), (.10, 31, 21, 9), (.30, 33, 20, 12), (.50, 35, 23, 14), (.70, 37, 27, 14), (.80, 38, 30, 12), (.90, 39, 36, 8), (1, 40, 46, 3)),
        dt=((0, 50, 52, 0), (.12, 54, 57, 1), (.20, 55, 57, 1), (.32, 54, 54, -1), (.50, 52, 51, -2), (.70, 50, 45, -4), (.90, 47, 44, -6), (1, 44, 46, -4)),
        ss=((-103, 640), (-200, 560), (-302, 470), (-398, 383)), ss_h=19, cs=((0, 6, 34), (.18, 14, 32), (.24, 15, 32), (.36, 15, 33), (.47, 15, 31), (.70, 15, 26), (.83, 11, 25), (1, 0, 21)), cs_l=.5,
        st=31, fork=1.0, fork_bolts=3, side=(73, 146), crank_deg=-9, guard=None, hose='front', mark='APEX', swat=True,
        colour=dict(frame='#7f8989', fork='#7f8989', paint=(.55, .34), decal='#284843', tyre_side='#1c1c1d', tape='#3f4044', saddle='#878a90', chain=('#b7b6b3', '#848381'), cogs=('#36383c', '#17181a'))),
    'checkpoint': dict(
        brand='Trek', name='Checkpoint', model='Trek Checkpoint ALR 5 Gen 3', years='2026', size='M',
        source='https://www.trekbikes.com/us/en_US/bikes/bikepacking-touring-bikes/checkpoint/checkpoint-alr/f/F224-2/',
        geo=dict(stack=589, reach=391, ha=71.8, sa=73.2, ht=140, st=505, cs=435, wb=1041, bbdrop=76),
        tyre=42, stem=80, bar=420, crank=170, rings=(40,), cogs=(11, 12, 13, 15, 17, 19, 21, 24, 28, 32, 38, 44), cage=112, cage_deg=-18, maker='sram',
        tt=((0, 28, 32, 4), (.05, 29, 24, 10), (.15, 31, 24, 11), (.30, 33, 25, 13), (.50, 35, 28, 15), (.70, 37, 31, 16), (.85, 38, 34, 12), (.90, 38, 39, 10), (.95, 38, 48, 7), (1, 38, 60, 1)),
        dt=((0, 48, 48, -3), (.12, 52, 52, -3), (.30, 53, 50, 0), (.50, 53, 53, 3), (.70, 51, 54, 6), (.90, 48, 57, 9), (1, 45, 62, 7)),
        ss=((-136, 742), (-225, 628), (-320, 507), (-412, 391)), ss_h=19, cs=((0, 20, 34), (.12, 40, 25), (.18, 44, 25), (.24, 45, 26), (.35, 35, 28), (.47, 27, 25), (.70, 19, 22), (.82, 12, 22), (1, 0, 20)), cs_l=.5,
        st=33, fork=1.0, fork_bolts=3, side=(73, 126), crank_deg=-11, guard=None, hose='headset', mark='APEX',
        colour=dict(frame='#71615a', fork='#71615a', paint=(.35, .34), decal='#cfccc6', tyre_side='#795f4a', tape='#434448', saddle='#232427', chain=('#b7b6b3', '#848381'), cogs=('#cfd1d3', '#8f9295'))),
    'revolt': dict(
        brand='Giant', name='Revolt 1', model='Giant Revolt 1', years='2026', size='M',
        source='https://www.giant-bicycles.com/de/revolt-1',
        geo=dict(stack=586, reach=387, ha=71.5, sa=73.5, ht=150, st=470, cs=430, wb=1030, bbdrop=80),
        tyre=38, stem=70, bar=440, crank=172.5, rings=(46, 32), cogs=(11, 13, 15, 17, 19, 21, 24, 28, 33, 39), cage=100, cage_deg=0, maker='shimano',
        tt=((0, 30, 66, -18), (.05, 31, 50, -12), (.10, 32, 30, -2), (.15, 32, 24, 4), (.20, 33, 21, 6), (.35, 34, 21, 10), (.50, 36, 22, 11), (.65, 38, 25, 11), (.80, 39, 34, 9), (.90, 40, 39, 4), (1, 40, 54, -2)),
        dt=((0, 50, 46, -4), (.15, 54, 42, -1), (.30, 54, 41, 4), (.50, 53, 42, 10), (.70, 52, 42, 16), (.84, 50, 43, 18), (.92, 47, 52, 15), (1, 45, 66, 8)),
        ss=((-96, 598), (-195, 540), (-295, 480), (-413, 404)), ss_h=18, cs=((0, 8, 39), (.12, 14, 39), (.24, 14, 39), (.36, 14, 41), (.47, 14, 40), (.70, 9, 36), (.83, 6, 35), (.95, 2, 26), (1, 0, 22)), cs_l=1,
        st=37, fork=.91, fork_bolts=2, side=(73, 146), crank_deg=0, guard=None, hose='front', mark='CUES', dpost=True,
        colour=dict(frame='#854a44', fork='#854a44', paint=(.05, .44), decal='#3f2422', tyre_side='#1c1c1d', tape='#3f4044', saddle='#1f2023', chain=('#b7b6b3', '#848381'), cogs=('#36383c', '#17181a'))),
    'nuroad': dict(
        brand='Cube', name='Nuroad Race', model='Cube Nuroad Race', years='2026', size='M',
        source='https://www.cube.eu/de-de/cube-nuroad-race-inkgrey-n-grey/1135500',
        geo=dict(stack=589, reach=390, ha=71.5, sa=73.9, ht=165, st=490, cs=440, wb=1046, bbdrop=70),
        tyre=45, stem=90, bar=420, crank=170, rings=(48, 31), cogs=(11, 12, 13, 14, 15, 17, 19, 21, 24, 28, 32, 36), cage=98, cage_deg=4, maker='shimano',
        tt=((0, 30, 42, 15), (.05, 30, 30, 22), (.10, 31, 24, 25), (.20, 32, 25, 23), (.40, 33, 26, 18), (.60, 36, 27, 13), (.75, 38, 29, 10), (.85, 39, 34, 5), (.93, 39, 42, 1), (1, 39, 62, -8)),
        dt=((0, 50, 49, 0), (.15, 54, 49, 4), (.30, 54, 49, 10), (.50, 53, 50, 15), (.70, 52, 52, 20), (.88, 49, 56, 23), (1, 46, 66, 20)),
        ss=((-106, 668), (-200, 598), (-350, 476), (-424, 401)), ss_h=16, cs=((0, 2, 33), (.11, 4, 30), (.24, 6, 32), (.36, 9, 33), (.47, 12, 31), (.70, 13, 26), (.83, 11, 25), (1, 0, 21)), cs_l=1,
        st=35, fork=.91, fork_bolts=1, side=(73, 146), crank_deg=-2, guard='ends', hose='headset', mark='GRX', clean=True,
        colour=dict(frame='#2e3d51', fork='#2e3d51', paint=(.1, .22), decal='#66788f', tyre_side='#1c1c1d', tape='#3f4044', saddle='#232427', chain=('#b7b6b3', '#848381'), cogs=('#cfccc4', '#8f8b84'))),
}
