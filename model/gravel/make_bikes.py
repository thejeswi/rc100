"""Writes data/bikes/<id>/bike.json (and the empty rig, sheet and fit files) for the gravel bikes in bikes.py.

    python3 make_bikes.py <folder with <id>/geo.json> <app/data/bikes>

Facts come from the maker's page named in bikes.py (`source`), or from `also`. A limit nobody publishes is written as something to
measure or read off the old part. Texts are kept short and plain: `must` up to 40 characters, the other advice up to 110.
"""
import json, os, sys
from bikes import BIKES

# The size table in the Frame part's facts: label -> key and unit in bikes.py `geo`. SPEC's `unconfirmed` names the ones no readable page confirmed.
GEO = {'Stack': ('stack', ' mm'), 'Reach': ('reach', ' mm'), 'Head angle': ('ha', '°'), 'Seat angle': ('sa', '°'), 'Chainstay': ('cs', ' mm'), 'Wheelbase': ('wb', ' mm')}

# id: bottom bracket, seatpost, tyre room, brakes, gears ... as the maker lists them
SPEC = {
    'grizl': dict(
        line='Aluminium · 2×11 · tyres up to 50 mm', also=[('Parts list of the 2022 bike (marktplatz.bike)', 'https://marktplatz.bike/Canyon-Grizl%207%20%7C%20Modelljahr%202022'), ('Tyre room: Cyclist review of the Grizl 7', 'https://www.cyclist.co.uk/reviews/canyon-grizl-al-review')],
        paint='Matcha', frame='Canyon Grizl AL', frame_spec='Aluminium, first frame shape (2021 to 2025)', fork='Canyon FK0087 CF Disc', fork_spec='Carbon, 12 × 100 mm axle', room=50, room_note='Up to 50 mm.',
        bb=('Token Ninja Lite BB4124', 'Press-fit PF86.5, for 24 mm axles', ['PF86.5 press-fit shell', '24 mm crank axle']), hanger='Canyon hanger, made for this frame',
        crank='Shimano GRX RX600', shift='Shimano GRX RX600 levers', rd='Shimano GRX RX810 GS', fd='Shimano GRX RX810', big=34, cass='Shimano HG700, 11-34', chain=('Shimano CN-HG601', 11, 'Shimano 11-speed'),
        brake='Shimano GRX hydraulic disc', rotor='Shimano RT70, 160 mm, Center Lock', wheels='DT Swiss Gravel LN', rim=24, tyre='Schwalbe G-One Bite 45-622',
        stem='Canyon V13', stem_must=['1 1/4 inch steerer', '31.8 mm handlebar clamp'], stem_check='Most stems are for 1 1/8 inch steerers. This one is thicker: measure it.', bar='Canyon Ergo AL', tape='Canyon Ergospeed Gel', saddle='Selle Italia Model X',
        post='Canyon SP0057 VCLS, carbon', post_must=['27.2 mm, but measure first'], post_check='Listed as 27 mm in one table and 27.2 mm in another. Read the number on the post.', post_spec='350 mm long, 20 mm setback',
        racks=('Rack, bag and mudguard mounts', 'Bolts on both fork legs, under the down tube and on the top tube', 'Bikepacking bags, fork cages, mudguards', 'Listed by Cyclist: mounts for every kind of bag or accessory.')),
    'diverge': dict(
        line='Aluminium · 1×12 · shock in the front · 10.6 kg', also=[], paint='Satin Shadow Silver', frame='Diverge E5 Premium Aluminium', frame_spec='Aluminium, storage door in the down tube', fork='Future Shock 3.1, carbon fork', fork_spec='A small spring under the stem. 12 × 100 mm axle', room=50, room_note='Up to 50 mm.',
        bb=('SRAM DUB BSA 68 Wide', 'Threaded BSA, 68 mm', ['Threaded BSA shell, 68 mm', 'SRAM DUB Wide crank axle']), hanger='UDH, the shared standard',
        crank='SRAM Apex DUB Wide', shift='SRAM Apex levers', rd='SRAM Apex Eagle', fd=None, big=50, cass='SRAM PG-1210 Eagle, 11-50', chain=('SRAM NX Eagle', 12, 'SRAM Eagle 12-speed'),
        brake='SRAM Apex hydraulic disc', rotor=None, hub='Center Lock', wheels='DT Swiss G540', rim=24, tyre='Specialized Tracer 700×45',
        stem='Future Stem Comp', stem_must=['A stem made for the Future Shock'], stem_check='The stem sits on the shock unit. Ask a Specialized dealer before you fit another one.', bar='Adventure Gear Hover, 12° flare', tape='Supacaz Suave', saddle='Body Geometry Power Sport',
        post='Alloy post', post_must=['27.2 mm round'], post_check='Mark your saddle height before you take the old one out.', post_spec='27.2 mm, 12 mm setback', racks=None),
    'checkpoint': dict(
        line='Aluminium · 1×12 · mounts everywhere · 9.9 kg', also=[], paint='Bronze Age', frame='Alpha Aluminium, 300 Series', frame_spec='Aluminium, takes a suspension fork and a dropper post', fork='Trek Checkpoint, carbon', fork_spec='Carbon, 12 × 100 mm axle', room=50, room_note='Up to 50 mm, or 42 mm with mudguards.',
        bb=('SRAM DUB Wide T47', 'Threaded T47, bearings inside the frame', ['T47 threaded, internal bearings', 'SRAM DUB Wide crank axle']), hanger='UDH, the shared standard',
        crank='SRAM Apex 1 DUB Wide', shift='SRAM Apex levers', rd='SRAM Apex XPLR', fd=None, big=44, cass='SRAM XPLR PG-1231, 11-44', chain=('SRAM Apex', 12, 'SRAM 12-speed'),
        brake='SRAM Apex D1 hydraulic disc', rotor='SRAM Paceline, 160 mm, Center Lock', wheels='Bontrager Paradigm 23', rim=23, tyre='Bontrager Girona Comp 700×42',
        stem='Bontrager Elite', stem_must=['31.8 mm handlebar clamp'], stem_check='Compare length and angle with the old one: 80 mm and 7 degrees.', bar='Bontrager Elite Gravel', tape='Bontrager Supertack Perf', saddle='Verse Short Comp',
        post='Bontrager alloy', post_must=['27.2 mm round'], post_check='Mark your saddle height before you take the old one out.', post_spec='27.2 mm, 12 mm setback, 330 mm long',
        racks=('Rack, mudguard and bag mounts', 'On frame and fork', 'Front and rear racks, mudguards, top tube, frame and triangle bags', 'Listed by Trek.'),
        unconfirmed=tuple(GEO)),   # 2027-01-01: Trek's page blocked the browser, no other page had the table
    'revolt': dict(
        line='Aluminium · 2×10 · tyres up to 53 mm · 10.4 kg', also=[('Giant: about the Revolt frame', 'https://www.giant-bicycles.com/global/showcase/revolt')], paint='Bali Bricks', frame='ALUXX aluminium', frame_spec='Aluminium, two axle positions (flip chip)', fork='Advanced-grade carbon', fork_spec='Carbon, 12 × 100 mm axle', room=45, room_note='Up to 45 mm with the axle in the short position, 53 mm in the long one.',
        bb=('Shimano BSA Hollowtech II', 'Threaded BSA, for 24 mm axles', ['Threaded BSA shell', '24 mm crank axle']), hanger='Giant hanger, made for this frame',
        crank='Shimano CUES U6030', shift='Shimano CUES ST-U6030 levers', rd='Shimano CUES RD-U6020', fd='Shimano CUES FD-U6030', big=39, cass='Shimano CS-LG300, 11-39', chain=('KMC X-11', 11, '11-speed'),
        brake='Shimano CUES BR-U6030 hydraulic disc', rotor='160 mm', wheels='Giant S-X2 Disc', rim=None, tyre='Giant CrossCut AT2 700×38',
        stem='Giant Contact', stem_must=['31.8 mm handlebar clamp'], stem_check='Compare length and angle with the old one: 70 mm.', bar='Giant Contact XR D-Fuse', tape='Giant Cork', saddle='Giant Approach',
        post='Giant Contact D-Fuse', post_must=['Giant D-Fuse shape, or 30.9 mm round'], post_check='D-Fuse posts are flat at the back. Giant says a 30.9 mm round or dropper post fits too.', post_spec='D-shaped, bends a little for comfort', racks=None),
    'nuroad': dict(
        line='Aluminium · 2×12 · hidden cables · 10.4 kg', also=[], paint='inkgrey´n´grey', frame='Aluminium Superlite 6061', frame_spec='Aluminium, cables run through the headset', fork='Cube C:62, carbon', fork_spec='Carbon, 12 × 100 mm axle', room=50, room_note='Up to 50 mm, or 45 mm with mudguards.',
        bb=('Shimano BB-RS500-PB', 'Press-fit, for 24 mm axles', ['Press-fit, as BB-RS500-PB', '24 mm crank axle']), hanger='UDH, the shared standard',
        crank='Shimano GRX RX820', shift='Shimano GRX RX610 levers', rd='Shimano GRX RX820', fd='Shimano GRX RX820', big=36, cass='Shimano 105 HG710, 11-36', chain=('Shimano CN-M6100', 12, 'Shimano 12-speed'),
        brake='Shimano GRX BR-RX410 hydraulic disc', rotor='160 mm, Center Lock', wheels='Newmen Performance X.R.25', rim=None, tyre='Schwalbe G-One R Performance 45-622',
        stem='Cube CIS', stem_must=['31.8 mm handlebar clamp', 'Made for cables through the headset'], stem_check='The cables run through stem and headset. Changing it means new cables or hoses.', bar='Cube Gravel Race Bar, 5° flare', tape='ACID Bartape CC 3.0', saddle='ACID Nuance Lite',
        post='Cube Performance Post', post_must=['27.2 mm round'], post_check='Mark your saddle height before you take the old one out.', post_spec='27.2 mm, 400 mm long',
        racks=('Rack, mudguard and light mounts', 'On frame and fork', 'Mudguards, kickstand, low-rider rack, Cube rear rack SIC 2.1', 'Listed by Cube.')),
}
NAMES = dict(frame='Frame', fork='Fork', headset='Headset', bb='Bottom bracket', wheel_f='Front wheel', wheel_r='Rear wheel', tyre_f='Front tyre', tyre_r='Rear tyre', rotor_f='Front brake disc', rotor_r='Rear brake disc',
             axle_f='Front thru axle', axle_r='Rear thru axle', cassette='Cassette', chain='Chain', crank='Crankset', rings='Chainrings', fd='Front derailleur', rd='Rear derailleur', brake_f='Front brake', brake_r='Rear brake',
             hoses='Hoses and cables', levers='Shift and brake levers', bar='Handlebar', tape='Bar tape', stem='Stem', post='Seatpost', collar='Seat clamp', saddle='Saddle')


def make(bid, geo):
    B, X = BIKES[bid], SPEC[bid]; short = B['name']; brand = B['brand']; n = len(B['cogs']); two = len(B['rings']) == 2; rings = '/'.join(map(str, B['rings'])); w = B['tyre']
    shimano = B['maker'] == 'shimano'; have = set(geo['pieces']); disc = '12 × 142 mm'
    opt = lambda name, q, why, check=None: dict(name=name, q=q, why=why, lvl='check' if check else 'ok', **({'check': check} if check else {}), src=None)
    same = lambda what, q, check=None: opt('Same again', q, f'A straight swap for a worn {what}.', check)
    slot = lambda id, name, match, must, options, avoid=None, now=None: dict(id=id, name=name, match=match, **({'now': now} if now else {}), must=must, options=options, **({'avoid': avoid} if avoid else {}))
    def part(id, sys_, slot_, name, spec, kv, pieces, ups=(), thumb=None, note=None):
        return dict(id=id, sys=sys_, slot=slot_, name=name, brand=name.split()[0], origin='—', price=None, weight=None, state='ok', **({'thumb': thumb} if thumb else {}), sure='listed', spec=spec, tags=[], kv=kv, **({'note': note} if note else {}), pieces=pieces, tries=[], upgrades=list(ups))
    chain_name, chain_n, chain_kind = X['chain']; lock = 'Center Lock' in (X['rotor'] or X.get('hub', ''))
    chain_avoid = None
    if chain_n != n: chain_avoid = f'Do not buy a {n}-speed chain. This {n}-speed group runs on an {chain_n}-speed one.'
    elif not shimano: chain_avoid = 'SRAM makes two 12-speed chains, Eagle and Flattop. Do not mix them: match the name on the old one.'
    size = {k: f'{B["geo"][g]}{unit}' for k, (g, unit) in GEO.items() if k not in X.get('unconfirmed', ())}
    size_note = f'For size {B["size"]}. Stack is the height and reach the length from the cranks to the top of the head tube.' if {'Stack', 'Reach'} <= set(size) else None
    parts = [
        part('frame', 'Frame', 'Frame', X['frame'], X['frame_spec'], {'Tyre room': X['room_note'], 'Rear axle': disc, 'Hanger': X['hanger'], **size}, ['frame', 'collar', 'axle_r'], [
            slot('bags', 'Bags, racks and mudguards', '^(frame|collar|fork|headset|axle_[fr])$', ['Bolts: M5', 'Clear of the tyre and your heels'], [
                opt('Frame bag', f'{brand} {short} frame bag gravel size {B["size"]}', 'Carries weight low, needs no bolts.', 'Measure the inside of the frame. It is smaller with two bottles.'),
                opt('Mudguards for gravel tyres', f'gravel bike mudguards 28 inch {w} mm tyre', 'Keeps you and the gears clean in winter.', 'Mudguards take tyre room: ' + X['room_note'][0].lower() + X['room_note'][1:] if X['racks'] else 'The maker’s page names no mudguard mounts. Look for threaded holes on frame and fork first.'),
                opt('Rear rack', 'rear rack gravel bike disc brake 28 inch', 'For panniers and daily use.', 'Look for two eyelets near the rear axle and two on the upper stays before you order.')])], note=size_note),
        part('fork', 'Frame', 'Fork', X['fork'], X['fork_spec'], {'Axle': '12 × 100 mm', 'Brake': 'Flat mount'}, ['fork', 'headset', 'axle_f']),
        part('tyres', 'Wheels', 'Tyres', X['tyre'], X['room_note'], {'Size': f'{w} mm wide, 28 inch (622)', 'Tubeless': 'Ready for it'}, ['tyre_f', 'tyre_r'], [
            slot('tyres', 'Tyres', '^tyre_[fr]$', ['28 inch (700c, 622 mm)', f'No wider than {X["room"]} mm'], [
                opt('Faster on roads', '700x40c semi slick gravel tyre tubeless', 'Rolls easier on tarmac and hard gravel.'),
                opt('More grip', f'700x{X["room"]}c gravel tyre tubeless', 'Softer and calmer on loose ground.', 'Tyres come out wider on wide rims. Leave a few millimetres on every side.'),
                opt('Tubeless kit', 'tubeless sealant valves gravel 28 inch', 'Small holes close by themselves, and you can ride softer.'),
                opt('Spare tube', f'inner tube 700c {w} mm light TPU', 'Packs very small. Good to have with tubeless too.', f'The size range on the box must include {w} mm.')],
                X['room_note'].replace('Up to 45 mm with', 'Wider than 45 mm needs').replace(' the axle in the short position, 53 mm in the long one.', ' the axle in the long position.') if bid == 'revolt' else None)]),
        part('wheels', 'Wheels', 'Wheels', X['wheels'], 'For disc brakes, tubeless ready', {'Front axle': '12 × 100 mm', 'Rear axle': disc, **({'Rim': f'{X["rim"]} mm wide inside'} if X['rim'] else {}), 'Gears': 'Shimano HG splines'}, ['wheel_f', 'wheel_r'], [
            slot('wheels', 'Wheels', '^wheel_[fr]$', ['28 inch, for disc brakes', '12 × 100 mm front axle', f'{disc} rear axle', 'Freehub for the fitted cassette'], [
                opt('Lighter wheels', f'gravel wheelset 700c 12x100 12x142 center lock Shimano HG freehub', 'You feel it on climbs and when you speed up.', 'Check the freehub: the fitted cassette slides on Shimano HG splines.')])]),
        part('brakes', 'Brakes', 'Brakes', X['brake'], 'Hydraulic, flat mount', {'Discs': X['rotor'] or 'Size not listed', 'Fluid': 'Mineral oil' if shimano else 'Read it on the lever'}, ['brake_f', 'brake_r', 'rotor_f', 'rotor_r'], [
            slot('brake-pads', 'Brake pads', '^brake_[fr]$', [f'Made for {X["brake"].replace(" hydraulic disc", "")}'], [
                opt('Resin pads', f'{X["brake"].replace(" hydraulic disc", "")} resin brake pads', 'Quiet and gentle on the discs.', 'Pads differ inside one brand. Read the code on the old pad.'),
                opt('Metal pads', f'{X["brake"].replace(" hydraulic disc", "")} metal sintered brake pads', 'Last longer in rain and mud.', 'Some discs say "resin pad only". Read yours first.')],
                'Keep oil and spray away from new pads and discs.'),
            slot('discs', 'Brake discs', '^rotor_[fr]$', [X['rotor'] or 'Same diameter as the old one', *([] if lock else ['Center Lock or six bolts: look at yours'])], [
                same('disc', f'{"Shimano" if shimano else "SRAM"} {"160 mm " if X["rotor"] else ""}{"center lock " if lock else ""}disc brake rotor', 'Read diameter and minimum thickness on the old disc.')])]),
        part('levers', 'Shifting', 'Shift and brake levers', X['shift'], f'{"2" if two else "1"}×{n}, hydraulic', {'Bar': '23.8 mm tube (drop bar)'}, ['levers'], [
            slot('levers', 'Shift and brake levers', '^levers$', [f'{"2" if two else "1"}×{n} speed', 'Hydraulic disc brakes', f'Same maker as the gears'], [same('or broken lever', X['shift'].replace(' levers', '') + f' {n} speed hydraulic lever', 'Left and right are sold apart. Brakes need bleeding after the swap.')])]),
        part('rd', 'Shifting', 'Rear derailleur', X['rd'], f'{n}-speed', {'Largest cog': f'{X["big"]} teeth fitted', 'Hanger': X['hanger']}, ['rd'], [
            slot('rd', 'Rear derailleur', '^rd$', [f'{n}-speed, same family as the levers', f'Works with a {X["big"]}-tooth cog'], [
                same('derailleur', X['rd'] + f' rear derailleur {n} speed'),
                opt('Spare hanger', ('SRAM UDH derailleur hanger' if 'UDH' in X['hanger'] else f'{brand} {short} derailleur hanger'), 'Bends first in a crash. Carry one on long trips.', None if 'UDH' in X['hanger'] else 'Hangers differ by frame and year. Compare the shape with yours.')])]),
        *([part('fd', 'Shifting', 'Front derailleur', X['fd'], f'2×{n}', {'Rings': rings}, ['fd'], [
            slot('fd', 'Front derailleur', '^fd$', [f'2×{n}, same family as the levers', f'For {rings} rings'], [same('derailleur', X['fd'] + ' front derailleur', 'Compare how it is held: clamp or bolt-on.')], 'Road versions sit closer to the frame than gravel ones. Do not mix them.' if 'GRX' in X['fd'] else None)])] if two else []),
        part('cassette', 'Shifting', 'Cassette', X['cass'], f'{n}-speed', {'Splines': 'Shimano HG'}, ['cassette'], [
            slot('cassette', 'Cassette', '^cassette$', [f'{n}-speed', 'Shimano HG splines', f'Largest cog {X["big"]} teeth, as fitted'], [same('cassette', X['cass'].replace(',', '') + f' cassette {n} speed', 'Change the chain with it, or the new cogs wear fast.')], f'A cog bigger than {X["big"]} teeth may be too much for the derailleur.')]),
        part('chain', 'Shifting', 'Chain', chain_name, f'{chain_n}-speed', {}, ['chain'], [
            slot('chain', 'Chain', '^chain$', [f'{chain_kind} chain', 'As many links as the old one'], [same('chain', f'{chain_name} chain {chain_n} speed'), opt('Chain checker', 'bicycle chain wear checker tool', 'Shows when it is time. A worn chain eats the cassette.')], chain_avoid)]),
        part('crank', 'Drivetrain', 'Crankset', X['crank'], f'{rings} teeth, {B["crank"]:g} mm arms', {'Rings': rings + ' teeth', 'Pedal thread': '9/16 inch'}, ['crank', 'rings'], [
            slot('pedals', 'Pedals', '^crank$', ['9/16 inch thread', 'One left and one right'], [
                opt('Flat pedals', 'flat pedals 9/16 gravel grip', 'Any shoes, easy to put a foot down.'), opt('Clip-in pedals', 'SPD pedals 9/16 gravel', 'Holds the foot in place on rough ground.', 'You need shoes with the matching cleats.')], now='Gravel bikes are mostly sold without pedals'),
            slot('rings', 'Chainrings', '^rings$', [f'{"2" if two else "1"}×{n}, made for {X["crank"].split(" DUB")[0]}'], [
                same('ring', f'{X["crank"]} chainring {rings}T'), opt('Easier climbing', f'{X["crank"]} chainring {B["rings"][0] - (0 if two else 2)}T', 'Two teeth fewer make every gear lighter.', 'The chain may need to be shorter.')][:1 if two else 2],
                'Trek allows up to 44 teeth on this frame.' if bid == 'checkpoint' else None)]),
        part('bb', 'Drivetrain', 'Bottom bracket', X['bb'][0], X['bb'][1], {}, ['bb'], [slot('bb', 'Bottom bracket', '^bb$', X['bb'][2], [same('bearing', X['bb'][0] + ' bottom bracket', 'Needs the right tool. Many riders leave this one to a shop.')])]),
        part('stem', 'Cockpit', 'Stem', X['stem'], f'{B["stem"]} mm long', {}, ['stem'], [slot('stem', 'Stem', '^stem$', X['stem_must'], [opt('Shorter or longer', f'gravel stem 31.8 mm {B["stem"] - 10} mm' if bid != 'diverge' else 'Specialized Future Stem', 'Changes how far you reach. 10 mm is a lot.', X['stem_check'])])]),
        part('bar', 'Cockpit', 'Handlebar', X['bar'], f'{B["bar"] / 10:g} cm wide', {'Clamp': '31.8 mm'}, ['bar'], [slot('bar', 'Handlebar', '^bar$', ['31.8 mm in the middle', '23.8 mm where the levers sit'], [opt('More flare', 'gravel handlebar flared 31.8', 'Wider at the bottom: more control downhill.', 'Tape has to come off, and hoses may be too short for a wider bar.')])]),
        part('tape', 'Cockpit', 'Bar tape', X['tape'], 'One pair', {}, ['tape'], [slot('tape', 'Bar tape', '^tape$', ['For drop bars, one pair'], [opt('Thicker tape', 'gravel bar tape 3 mm gel', 'Takes the buzz out of rough roads.')])]),
        part('saddle', 'Seat', 'Saddle', X['saddle'], 'Rails: 7 mm round', {}, ['saddle'], [slot('saddle', 'Saddle', '^saddle$', ['7 mm round rails', 'Fits your sit bones'], [opt('Another width', 'gravel saddle sit bone width measure', 'The width matters more than the padding.', 'Have your sit bones measured. Many shops lend test saddles.')], 'Oval carbon rails need a different clamp.')]),
        part('post', 'Seat', 'Seatpost', X['post'], X['post_spec'], {}, ['post'], [slot('post', 'Seatpost', '^post$', X['post_must'], [opt('Softer ride', X['post_must'][0].split(',')[0].replace(' round', '').replace('Giant D-Fuse shape', 'Giant D-Fuse') + ' carbon seatpost gravel', 'A bending post takes the sting out of bumps.', X['post_check'])])]),
    ]
    order = [u['id'] for p in parts for u in p['upgrades']]
    cables = dict(runs=[], upgrade=slot('hoses', 'Hoses and cables', '^hoses$', ['Brake hose of the same maker', 'Shift cable and housing: 4 mm'], [opt('New shift cable set', f'{"Shimano" if shimano else "SRAM"} road shift cable housing set', 'The cheapest way to crisp shifting.')], 'Do not cut hydraulic hoses without a bleed kit at hand.'))
    where = {pc: p['id'] for p in parts for pc in p['pieces']}
    pieces = [dict(id=pc, name=NAMES[pc] if pc != 'rings' or two else 'Chainring', **({'part': where[pc]} if pc in where else {'slot': 'hoses'})) for pc in NAMES if pc in have]
    mount = lambda id, area, name, spec, fits, check: dict(id=id, area=area, name=name, spec=spec, state='ok', sure='listed', fits=fits, check=check)
    mounts = [
        mount('tyre-room', 'Wheels', 'Tyre room', X['room_note'], f'Any 28 inch tyre up to {X["room"]} mm', 'Measure the real tyre on your rim, with some room for mud.'),
        *([mount('racks', 'Frame', *X['racks'])] if X['racks'] else []),
        mount('bottles', 'Frame', 'Bottle bosses', 'M5 bolts, 64 mm apart', 'Bottle cages, small pumps, some locks', 'Usually two on the down tube and two on the seat tube. Count yours.'),
        mount('front-axle', 'Wheels', 'Front axle', '12 × 100 mm thru axle', 'Disc wheels with the same axle', 'Quick-release wheels do not fit.'),
        mount('rear-axle', 'Wheels', 'Rear axle', f'{disc} thru axle', 'Disc wheels with the same axle, some trailers', 'Axle threads differ by maker. Keep the old axle.'),
        mount('hanger', 'Frame', 'Gear hanger', X['hanger'], 'The rear derailleur', 'UDH hangers are the same on many bikes.' if 'UDH' in X['hanger'] else 'Order the one for this frame and year.'),
        mount('bb-shell', 'Frame', 'Bottom bracket shell', X['bb'][1], 'Cranks: ' + X['bb'][2][1], 'Read the name printed on the old one.'),
        mount('seat-tube', 'Seat', 'Seatpost', X['post_must'][0], 'Seatposts, clip-on lights and bags', X['post_check']),
        mount('bar-clamp', 'Cockpit', 'Handlebar', '31.8 mm next to the stem', 'Lights, bells, bike computers', 'Measure the round part beside the stem.'),
        mount('brake-mount', 'Brakes', 'Brake mounts', 'Flat mount', 'Flat mount disc brakes', 'Post mount brakes need another frame.')]
    P = geo['points']; mx = (P['ra'][0] + P['fa'][0]) / 2; r3 = lambda *q: [round(v, 3) for v in q]; bar, ra, fa = P['bar'], P['ra'], P['fa']
    views = [
        dict(name='Side', position=r3(mx, .55, 3.1), target=r3(mx, .5, 0)), dict(name='Three-quarter', label='Angle', start=True, position=r3(mx + 1.67, 1, 2.3), target=r3(mx, .47, 0)), dict(name='Rear', position=r3(-2.1, 1.1, 1.7), target=r3(-.08, .5, 0)),
        dict(name='Front brake', position=r3(fa[0] - .42, .60, -.62), target=r3(fa[0] - .01, .40, -.03)), dict(name='Rear brake', position=r3(ra[0] + .40, .66, -.62), target=r3(ra[0] + .06, .38, -.03)),
        dict(name='Cockpit', position=r3(bar[0] + .52, bar[1] + .32, .80), target=r3(bar[0] - .02, bar[1] - .06, 0)), dict(name='Drivetrain', position=r3(-.05, .42, 1), target=r3(-.19, .29, 0))]
    c = B['colour']; zone = lambda id, name, mat, own, *sw: dict(id=id, name=name, mats={mat: 1}, sw=[own, *[x for x in sw if x != own]])
    colours = dict(zones=[
        zone('frame', 'Frame', 'z_frame', c['frame'], '#1d2023', '#d8d2c2', '#7d1f22', '#1f3f63', '#2f4a3a', '#c9a227'), zone('fork', 'Fork', 'z_fork', c['fork'], '#1d2023', '#d8d2c2', '#7d1f22', '#1f3f63', '#2f4a3a', '#c9a227'),
        zone('decal', 'Lettering', 'z_decal', c['decal'], '#17181a', '#f1efe9', '#c9a227'), zone('tyre', 'Tyre sidewalls', 'z_tyre_side', c['tyre_side'], '#1c1c1d', '#b98d4c', '#8a5a36', '#e6dcc3'),
        zone('rim', 'Rims', 'z_rim', '#1e1f22', '#b9bdc2', '#6b4a2c'), zone('tape', 'Bar tape', 'z_tape', c['tape'], '#1b1c1e', '#e9e6df', '#7a4a2a', '#a33b2e'), zone('saddle', 'Saddle', 'z_saddle', c['saddle'], '#1b1c1e', '#e9e6df', '#7a4a2a')],
        dots=['frame', 'fork', 'tyre', 'tape'], presets=[
            dict(name='As sold', colours={}), dict(name='Stealth', colours=dict(frame='#1d2023', fork='#1d2023', decal='#3b3e43', tyre='#1c1c1d', tape='#1b1c1e', saddle='#1b1c1e')),
            dict(name='Sand', colours=dict(frame='#d8d2c2', fork='#d8d2c2', decal='#17181a', tyre='#b98d4c', tape='#7a4a2a', saddle='#7a4a2a')), dict(name='Racing green', colours=dict(frame='#2f4a3a', fork='#2f4a3a', decal='#c9a227', tyre='#8a5a36', tape='#7a4a2a', saddle='#7a4a2a'))])
    R = (311 + w) / 1000
    return dict(schemaVersion=1, bike=dict(id=bid, name=short, brand=brand, model=B['model'], size=B['size'], gearing=f'{"2" if two else "1"}×{n}', tyre=f'{w}-622', wheelCircumferenceM=round(2 * 3.14159 * R * .985, 3), gearTableRpm=85,
                hubSpacing=dict(front='100 mm (12 mm thru axle)', rear='142 mm (12 mm thru axle)'), hubSpacingNote='From the maker’s parts list.', poster='poster.webp', roll=['^(tyre|wheel|rotor)_f$', '^(tyre|wheel|rotor)_r$'],
                start='forest', move=dict(front='^(fork|axle_f|brake_f|levers|bar|tape|stem)$', head='^headset$', crank='^(crank|rings)$', axle='^bb$', bend='^hoses$')),
        intro=dict(title='Help', lead=f'The {B["model"]} at true size. Turn it, recolour it and see what fits.', what='What you can do', items=[
            dict(title='See every part', text='What is on it, and what it takes.', go='parts'), dict(title='Try new colours', text='Share the result as a link.', go='look'), dict(title='Tap any part', text='See it alone.', go='see.rd'),
            dict(title='Find upgrades that fit', text='What to match, check and search for.', go='upgrades'), dict(title='Look at other bikes', text='Popular gravel bikes and my own.', go='bikes'), dict(title='Go for a ride', text='City, gardens and a forest. You steer.', go='ride')]),
        about=dict(title='About', sections=[
            dict(title='About this model', text=f'Size {B["size"]}, {B["years"]}, in {X["paint"]}. Angles and lengths follow {brand}’s size table; the shapes of the parts are simplified from pictures. Not made or checked by {brand}.'),
            dict(title='Where the facts come from', text='Parts and limits are from the pages below. Makers change parts without notice, so check your own bike before you buy.', links=[dict(label=f'{brand}: {B["model"]}', href=B['source'])] + [dict(label=a, href=u) for a, u in X['also']]),
            dict(title='Behind the model', links=[dict(label='How the 3D models are built', href='https://github.com/thejeswi/rc100/tree/main/model/gravel')])]),
        parts=parts, pieces=pieces, groups=[], groupIcons={}, jobs=[], cables=cables, mounts=mounts, colours=colours, views=views, spares=[], wish=[], extras=[], upgradeOrder=order + ['hoses'], fitNames={}, fitNotes=[])


if __name__ == '__main__':
    src, out = sys.argv[1:3]; index = json.load(open(f'{out}/index.json')); keep = [b for b in index['bikes'] if b['id'] not in BIKES]; keep[0]['line'] = 'My own bike · 1×7 · comes apart'
    for bid, B in BIKES.items():
        d = make(bid, json.load(open(f'{src}/{bid}/geo.json'))); os.makedirs(f'{out}/{bid}/thumbs', exist_ok=True)
        for p in d['parts']:   # the advice must stay readable on a phone
            for u in p['upgrades']:
                for t in u['must']: assert len(t) <= 40, (bid, u['id'], len(t), t)
                for t in [u.get('avoid', '')] + [q for o in u['options'] for q in (o['why'], o.get('check', ''))]: assert len(t) <= 110, (bid, u['id'], len(t), t)
        for f, v in (('bike.json', d), ('rig.json', {}), ('sheet.json', dict(box=[[0, 0, 0], [0, 0, 0]], at={})), ('fit.json', dict(pairs=[], numbers={}))): json.dump(v, open(f'{out}/{bid}/{f}', 'w'), ensure_ascii=False, indent=1)
        keep.append(dict(id=bid, name=B['model'], line=SPEC[bid]['line']))
    json.dump({**index, 'bikes': keep}, open(f'{out}/index.json', 'w'), ensure_ascii=False, indent=2); print('wrote', ', '.join(BIKES))
