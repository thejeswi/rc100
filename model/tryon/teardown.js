// Take-apart mode: jobs with prerequisites move pieces; chain and bar tape are simulated.
// All layout numbers are Blender millimetres (x forward, y left, z up; drive side is -y).
import * as THREE from 'three';
import { CableRun, linkOf } from './cables.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const conv = v => V(v.x, v.z, -v.y).multiplyScalar(0.001);       // Blender mm -> scene metres
const convDir = v => V(v.x, v.z, -v.y).normalize();
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ease = x => x * x * (3 - 2 * x);
const part = (t, [a, b]) => ease(clamp((t - a) / (b - a)));

/* ---------------------------------------------------------------- jobs */
// do: [piece pattern, move, {t: turns (+ = normal thread, - = left-hand), at: [from, to], rot: [pivot, axis, degrees]}]
function makeOps(rig) {
  const U = V(...rig.U), N = V(...rig.N), S = V(...rig.V), Y = V(0, 1, 0);
  const k = (v, s) => v.clone().multiplyScalar(s);
  const cal = (o, e, c, n) => ({ n, c, at: (x, y, z) => o.clone().addScaledVector(e, x).addScaledVector(c, y).addScaledVector(n, z), dir: (x, y, z) => V(0, 0, 0).addScaledVector(e, x).addScaledVector(c, y).addScaledVector(n, z) });
  const ss = V(0.5728, 0, 0.8197), sn = V(-0.8197, 0, 0.5728);
  const F = cal(V(425.6, 0, 693.6).addScaledVector(U, -19).addScaledVector(N, 15), V(0, 1, 0), U, N);
  const R = cal(V(-210.9, 0, 640.8).addScaledVector(sn, 9.5), V(0, -1, 0), ss, sn);
  const dt = V(-0.754, 0, 0.657), stf = V(0.9588, 0, 0.284), armL = V(0.817, 0, 0.576);
  const WR = /^(wr_|cog|casslock|dork)/, CR = /^(crankR|ring|pedalR)/, CL = /^(crankL|pinchL|pedalL|crankcap)/;
  const BAR = /^(bar$|plug|finish|lever|phone|headlight|tape)/, SAD = /^(saddle|rocker|post|taillight)/;
  const brake = (p, C, side, wheel, cable) => {          // side: L/R shoe tag that sits on the C-arm
    const o = side === 'L' ? 'R' : 'L', name = p === 'f' ? 'front' : 'rear', B = `b${p}_`, K = p === 'f' ? 'F' : 'R';
    const cArm = new RegExp(`^${B}(carm|qr|pinch|sbolt${side}|shoe${side})$`), yArm = new RegExp(`^${B}(yarm|adj|sbolt${o}|shoe${o})$`);
    const y = t => (t === 'L' ? -1 : 1);
    return {
      release: { id: `release_${p}`, g: 'Wheels', name: `Open the ${name} brake`, how: 'Flip the small quick-release lever on the caliper. The arms spread so the tyre fits past the pads.',
        do: [[cArm, null, { rot: [C.at(26, -17, 16), C.n, -5] }], [yArm, null, { rot: [C.at(0, 0, 7), C.n, 4] }]] },
      cable: { id: cable, g: 'Cables', run: K, dur: 4.5, name: `Draw out the ${name} brake cable`, how: 'Cut the end cap off and loosen the pinch bolt. Then squeeze the lever and push the cable out, head first.',
        do: [[`cable${K}_cap`, k(V(...rig.cables[K].segs.at(-1)[1].at(-1)).sub(V(...rig.cables[K].segs.at(-1)[1].at(-4))).normalize(), 30), { at: [0, .1] }], [B + 'pinch', C.dir(-10, 0, 0), { t: 2, at: [.05, .2] }]] },
      pads: { id: `pads_${p}`, g: 'Brakes', name: `${p === 'f' ? 'Front' : 'Rear'} brake pads`, needs: [wheel], how: 'One hex bolt per shoe. Note the washer order: it sets the pad angle.',
        do: [[B + 'sboltL', V(0, 55 * y('L'), 0), { t: 6, at: [0, .5] }], [B + 'sboltR', V(0, 55 * y('R'), 0), { t: 6, at: [0, .5] }], [new RegExp(`^${B}shoe`), C.dir(0, -65, 0), { at: [.45, 1] }]] },
      off: { id: `caliper_${p}`, g: 'Brakes', name: `Take the ${name} caliper off`, needs: [cable, wheel], how: 'One recessed nut behind the frame holds the caliper on its centre bolt.',
        do: [[new RegExp('^' + B), C.dir(0, 0, 130), {}]] },
      apart: { id: `apart_${p}`, g: 'Brakes', name: `Split the ${name} caliper`, needs: [`caliper_${p}`], how: 'Undo the outer pivot and the two arms separate. The return spring sits behind them.',
        do: [[B + 'pivot', C.dir(0, 0, 90), { t: 6, at: [0, .4] }], [cArm, C.dir(-35, -6, 45), { at: [.35, .8] }], [B + 'qr', C.dir(-6, 10, 26), { at: [.7, 1] }],
          [B + 'adj', C.dir(0, 40, 0), { t: 5, at: [.4, .9] }], [B + 'spring', C.dir(0, 0, -34), { at: [.4, .9] }], [B + 'bolt', C.dir(0, 0, 62), { t: 3, at: [.1, .5] }]] },
    };
  };
  const bf = brake('f', F, 'L', 'wheel_f', 'cable_f'), br = brake('r', R, 'R', 'wheel_r', 'cable_r');
  const tyre = (p, s, w) => ({ id: `tyre_${p}`, g: 'Wheels', name: `${p === 'f' ? 'Front' : 'Rear'} tyre and tube`, needs: [w], how: 'Unscrew the valve cap and ring and let the air out. Lift one side of the tyre over the rim with levers, then pull the tube.', dur: 1.8,
    do: [[`w${p}_valve_cap`, V(12, 0, 72), { t: 5, at: [0, .3] }], [`w${p}_valve_lockring`, V(8, 0, 44), { t: 5, at: [.1, .4] }], [`w${p}_tyre`, V(0, 155 * s, 0), { at: [.35, .8] }], [`w${p}_tube`, V(0, 80 * s, 0), { at: [.55, 1] }]] });
  const skewer = (p, w) => ({ id: `skewer_${p}`, g: 'Wheels', name: `${p === 'f' ? 'Front' : 'Rear'} quick-release skewer`, needs: [w], how: 'Spin the nut off one end and slide the rod out of the hollow axle.',
    do: [[`w${p}_acorn`, V(0, p === 'f' ? 75 : -75, 0), { t: 7, at: [0, .55] }], [`w${p}_qr`, V(0, p === 'f' ? -150 : 150, 0), { at: [.5, 1] }]] }); // the front lever is on the drive side
  // housings: each lifts away, then its ferrules slide off the ends
  const housing = (K, id, name, needs, moves, how) => {
    const hs = rig.cables[K].segs.filter(q => q[0] === 'housing').map(q => q[1].map(p => V(...p))), acts = [];
    hs.forEach((p, h) => { const mv = moves[h], pre = `cable${K}_`; acts.push([pre + 'housing' + (h + 1), mv, { at: [0, .6] }]);
      [[p[0], p[4]], [p.at(-1), p.at(-5)]].forEach(([a, b], e) => { const w = `${pre}ferrule${2 * h + e + 1}`; acts.push([w, mv, { at: [0, .6] }], [w, a.clone().sub(b).normalize().multiplyScalar(22), { at: [.6, 1] }]); }); });
    if (rig.cables[K].sleeve.length > 2) acts.push([`cable${K}_sleeve`, moves[0].clone().add(V(0, 0, -45)), { at: [0, .8] }]);
    return { id, g: 'Cables', name, needs, how, dur: 1.8, do: acts };
  };
  const cogs = [];
  for (let i = 1; i < 8; i++) cogs.push([`cog${i}`, V(0, -(172 - 20 * i), 0), { at: [.3, 1] }]);
  for (let i = 0; i < 6; i++) cogs.push([`cogspacer${i}`, V(0, -(142 - 20 * i), 0), { at: [.3, 1] }]);
  const tape = (s, side) => ({ id: `tape_${side}`, g: 'Handlebar', name: `Unwind the ${s < 0 ? 'right' : 'left'} bar tape`, dur: 7, tape: side,
    how: 'Pull the end plug, peel the finishing tape by the stem, then unwind towards the bar end. Old tape rarely goes back on neatly.',
    do: [['plug' + side, V(-75, 0, -6), { at: [0, .08] }], ['finish' + side, V(20, 0, 75), { at: [0, .08] }]] });
  const lever = (s, side, needs) => ({ id: `lever_${side}`, g: 'Shifters', name: `${s < 0 ? 'Right microNEW shifter (R7)' : 'Left microNEW shifter (L3)'}`, needs: [`tape_${side}`, ...needs], dur: 1.6,
    how: 'The clamp bolt hides under the rubber hood, so peel the hood forward to find it. Loosen it a few turns and slide the whole lever off the bar.',
    do: [[`lever${side}_bolt`, V(6, 0, 0), { t: 4, at: [0, .4] }], [new RegExp(`^lever${side}`), V(150, 95 * s, 70), { at: [.35, 1] }]] });
  const strip = (s, side) => ({ id: `strip_${side}`, g: 'Shifters', name: `Split the ${s < 0 ? 'right' : 'left'} shifter`, needs: [`lever_${side}`], dur: 2,
    how: 'The hood slides off, the clamp band lifts out, and the lever hangs on one pivot pin. Leave the ratchet inside closed: its springs are hard to refit.',
    do: [[`lever${side}_bolt`, V(-105, 0, -25), { t: 5, at: [0, .35] }], [`lever${side}_clamp`, V(-65, 0, -20), { at: [.15, .5] }], [`lever${side}_hood`, V(-25, 0, 85), { at: [.3, .75] }],
      [`lever${side}_blade`, V(75, 0, -45), { at: [.5, 1] }], [`lever${side}_paddle`, V(-5, 0, -75), { at: [.5, 1] }]] });

  const ops = [
    bf.release,
    { id: 'wheel_f', g: 'Wheels', name: 'Take the front wheel out', needs: ['release_f'], how: 'Open the quick release, give the nut a few turns to clear the fork tips, and drop the wheel out.', dur: 1.6, do: [[/^wf_/, V(30, 0, -100), { at: [0, .45] }], [/^wf_/, V(330, 0, 40), { at: [.4, 1] }]] },
    skewer('f', 'wheel_f'), tyre('f', -1, 'wheel_f'),
    { id: 'slack', g: 'Chain and gears', name: 'Slacken the derailleur', how: 'Push the lower cage forward against its spring. The bottom run of chain goes loose, so it can be opened safely.', dur: 1.4, slack: true,
      do: [[/^rd_(cage|tension|guide|pbolt)/, null, { rot: [V(-406, -50, 265), V(0, -1, 0), 38] }]] },
    { id: 'chain_open', g: 'Chain and gears', name: 'Open the chain', needs: ['slack'], how: 'Open the quick link with pliers. No quick link? Push one pin out with a chain tool.', open: true, do: [] },
    { id: 'chain_out', g: 'Chain and gears', name: 'Pull the chain out', needs: ['chain_open'], how: 'Pull it out by the lower end. The crank, cassette and both pulleys turn backwards with it until the end lets go.', dur: 6, pull: true, do: [] },
    { id: 'rd_off', g: 'Chain and gears', name: 'Take the derailleur off', needs: ['chain_out', 'cable_s'], how: 'One hex bolt into the hanger.', dur: 1.5, do: [['rd_bolt', V(0, -70, 0), { t: 7, at: [0, .45] }], [/^rd_/, V(-50, -140, -40), { at: [.4, 1] }]] },
    { id: 'rd_apart', g: 'Chain and gears', name: 'Split the derailleur cage', needs: ['rd_off'], how: 'Two small bolts hold the cage plates and pulleys. The guide and tension pulleys are different, so keep them apart.', dur: 1.6,
      do: [[/^rd_pbolt/, V(0, -120, 0), { t: 7, at: [0, .45] }], ['rd_cage_out', V(0, -78, 0), { at: [.35, .8] }], [/^rd_(guide|tension)/, V(0, -38, 0), { at: [.5, .95] }], ['rd_body', V(-25, 20, 75), { at: [.5, 1] }]] },
    br.release,
    { id: 'wheel_r', g: 'Wheels', name: 'Take the rear wheel out', needs: ['release_r', 'chain_out'], how: 'Open the quick release and drop the wheel out of the frame, cassette first.', dur: 1.6, do: [[WR, V(-20, 0, -110), { at: [0, .45] }], [WR, V(-410, 0, 40), { at: [.4, 1] }]] },
    skewer('r', 'wheel_r'), tyre('r', 1, 'wheel_r'),
    { id: 'cassette', g: 'Chain and gears', name: 'Pull the cassette', needs: ['wheel_r', 'skewer_r'], how: 'Hold the cogs with a chain whip and undo the lockring with the splined tool. The cogs then slide off the freehub.', dur: 2.4, do: [[/^(casslock|cog0)$/, V(0, -215, 0), { t: 5, at: [0, .4] }], ...cogs, ['dork', V(0, -14, 0), { at: [.6, 1] }]] },
    { id: 'pedal_r', g: 'Cranks', name: 'Right pedal', how: 'Normal thread: turn it anticlockwise.', do: [['pedalR', V(0, -100, 0), { t: 9 }]], dur: 1.6 },
    { id: 'pedal_l', g: 'Cranks', name: 'Left pedal', how: 'Left-hand thread: turn it clockwise to undo.', do: [['pedalL', V(0, 100, 0), { t: -9 }]], dur: 1.6 },
    { id: 'crank_l', g: 'Cranks', name: 'Left crank arm', how: 'Loosen both pinch bolts, unscrew the plastic preload cap, then slide the arm off the axle.', dur: 1.9, do: [['crankcap', V(0, 60, 0), { t: 4, at: [.25, .55] }], [/^pinchL/, k(armL, 42), { t: 6, at: [0, .4] }], [CL, V(0, 130, 0), { at: [.5, 1] }]] },
    { id: 'crank_r', g: 'Cranks', name: 'Right crank and axle', needs: ['crank_l', 'chain_out'], how: 'The axle is fixed to the right arm. Tap it through from the left and pull it out.', dur: 1.5, do: [[CR, V(0, -210, 0), {}]] },
    { id: 'ring', g: 'Cranks', name: 'Chainring', needs: ['crank_r'], how: 'Four bolts on a 104 mm bolt circle. Undo them a little at a time, in a cross pattern.', dur: 1.5, do: [[/^ringbolt/, V(0, -60, 0), { t: 7, at: [0, .5] }], ['ring', V(0, 62, 0), { at: [.45, 1] }]] },
    { id: 'cups', g: 'Cranks', name: 'Bottom bracket cups', needs: ['crank_r'], how: 'The drive-side cup has a left-hand thread: turn it clockwise. The other side is normal.', dur: 1.6, do: [['cupR', V(0, -80, 0), { t: -7 }], ['cupL', V(0, 80, 0), { t: 7 }]] },
    bf.cable, br.cable,
    { id: 'cable_s', g: 'Cables', run: 'S', dur: 5, name: 'Draw out the shift cable', how: 'Shift to the smallest cog. Cut the end cap off, loosen the pinch bolt on the derailleur, then push the cable out of the shifter, head first.',
      do: [['cableS_cap', V(18, -6, -20), { at: [0, .1] }], ['rd_pinch', V(0, -7, 0), { t: 2, at: [.05, .2] }]] },
    housing('F', 'housing_f', 'Front brake housing', ['cable_f', 'tape_R'], [V(90, -230, 20)], 'It is taped to the bar, so the bar tape comes off first. Check both ends for bent ferrules.'),
    housing('R', 'housing_r', 'Rear brake housing, two pieces', ['cable_r', 'tape_L'], [V(70, 230, 20), V(-20, 170, 70)], 'Pull each piece out of its housing stop. Keep them as templates for cutting the new ones.'),
    housing('S', 'housing_s', 'Shift housing, two pieces', ['cable_s'], [V(170, -90, 150), V(-70, -170, -20)], 'Pull each piece out of its housing stop. The rear loop wears first.'),
    { id: 'inside_b', g: 'Cables', name: 'Look inside brake housing', needs: ['housing_r'], strip: ['R', 1], dur: 1.6, how: 'Black jacket, then steel wire wound like a spring, then a plastic liner. It is strong under brake load but squashes a little, so it is wrong for gears.', do: [] },
    { id: 'inside_s', g: 'Cables', name: 'Look inside shift housing', needs: ['housing_s'], strip: ['S', 0], dur: 1.6, how: 'The steel wires run lengthwise, so it hardly shortens and the gears stay in tune. Brake load can burst it, so never use it for a brake.', do: [] },
    bf.pads, bf.off, bf.apart, br.pads, br.off, br.apart,
    { id: 'phone', g: 'Handlebar', name: 'Phone mount', how: 'Loosen the clamp and lift it off the bar.', do: [['phone', V(0, 0, 100), {}]] },
    { id: 'headlight', g: 'Handlebar', name: 'Headlight', how: 'It is held by a clamp and zip ties.', do: [['headlight', V(70, 40, 70), {}]] },
    tape(-1, 'R'), tape(1, 'L'), lever(-1, 'R', ['housing_f', 'housing_s']), lever(1, 'L', ['housing_r']), strip(-1, 'R'), strip(1, 'L'),
    { id: 'bar', g: 'Handlebar', name: 'Handlebar', needs: ['housing_f', 'housing_r', 'housing_s'], how: 'Four faceplate bolts. Hold the bar as the last one comes out.', dur: 1.9,
      do: [[/^facebolt/, V(50, 0, 0), { t: 7, at: [0, .4] }], [/^(facebolt|faceplate)/, V(250, 0, 10), { at: [.35, .9] }], [BAR, V(190, 0, 10), { at: [.45, 1] }]] },
    { id: 'stem', g: 'Handlebar', name: 'Stem', needs: ['bar'], how: 'Undo the top cap, then the two side bolts. The fork is loose from here on, so hold it.', dur: 1.9,
      do: [['capbolt', k(U, 110), { t: 7, at: [0, .4] }], ['topcap', k(U, 75), { at: [.3, .6] }], [/^stembolt/, V(0, -60, 0), { t: 6, at: [.2, .6] }], [/^(stem|topcap|capbolt)/, k(U, 95), { at: [.55, 1] }]] },
    { id: 'clipguard', g: 'Accessories', name: 'Front mudguard', how: 'It unclips from behind the fork crown.', do: [['clipguard', V(-60, -170, -50), {}]] },
    { id: 'fork', g: 'Fork', name: 'Fork and headset', needs: ['wheel_f', 'caliper_f', 'stem', 'clipguard'], how: 'With the stem off, the fork slides out below. Keep the bearings and spacers in order.', dur: 1.7,
      do: [['fork', k(U, -250), {}], ['cupLo', k(U, -55), { at: [.3, 1] }], ['spacers', k(U, 60), {}], ['cupUp', k(U, 26), { at: [.3, 1] }]] },
    { id: 'taillight', g: 'Accessories', name: 'Tail light', how: 'Stretch the rubber strap off its hook.', do: [['taillight', V(-120, 0, -10), {}]] },
    { id: 'saddle', g: 'Saddle', name: 'Saddle', how: 'One bolt from below clamps the rails. Note where the clamp sits on the printed scale first.', dur: 1.6, do: [[/^saddlebolt/, V(0, 0, -65), { t: 7, at: [0, .5] }], ['saddle', V(0, 0, 105), { at: [.45, 1] }], ['saddleclamp', V(0, 0, 52), { at: [.45, 1] }]] },
    { id: 'post', g: 'Saddle', name: 'Seatpost', how: 'Mark the height with tape first, then loosen the collar bolt and twist the post out.', dur: 1.6, do: [['collarbolt', V(0, -60, 0), { t: 7, at: [0, .45] }], ['collarnut', V(0, 45, 0), { at: [.2, .5] }], [/^collar/, k(S, 28), { at: [.4, .8] }], [SAD, k(S, 175), { at: [.4, 1] }]] },
    { id: 'lock_out', g: 'Accessories', name: 'Folding lock', how: 'Pull the rubber strap off its stud and slide the lock up and out.', dur: 1.3, do: [['lockunit', k(S, 104), { at: [0, .6] }], ['lockunit', V(60, -170, 0), { at: [.5, 1] }]] },
    { id: 'lock', g: 'Accessories', name: 'Lock holder', needs: ['lock_out'], how: 'Two screws at the back of the holder go into the threads on the seat tube. With the lock out you can see them.', dur: 1.8, do: [[/^lockframebolt/, k(stf, 85), { t: 7, at: [0, .55] }], ['lock', V(40, -190, 0), { at: [.45, 1] }]] },
    { id: 'cage', g: 'Accessories', name: 'Bottle cage', how: 'Two screws, sunk into the plastic spine, go into the threads on the down tube.', dur: 1.5, do: [[/^cagebolt/, k(dt, 110), { t: 7, at: [0, .5] }], ['cage', V(-20, -190, 25), { at: [.45, 1] }]] },
  ];
  for (const o of ops) { o.t = 0; o.goal = 0; o.dur ??= 1.2; o.needs ??= []; o.who = []; }
  return ops;
}
export const GROUPS = ['Wheels', 'Chain and gears', 'Cranks', 'Cables', 'Brakes', 'Shifters', 'Handlebar', 'Saddle', 'Fork', 'Accessories'];

/* ---------------------------------------------------------------- names for tapped pieces */
const NAMES = [
  [/^wf_tyre/, 'Front tyre', 'Schwalbe, 37-622'], [/^wr_tyre/, 'Rear tyre', 'Schwalbe, 37-622'], [/^w._tube/, 'Inner tube', '28 inch, Presta valve'], [/^w._valve_cap/, 'Valve cap'], [/^w._valve_l/, 'Valve ring'],
  [/^w._rim/, 'Wheel: rim, spokes and hub'], [/^w._acorn/, 'Skewer nut'], [/^w._qr/, 'Quick-release skewer'],
  [/^chain/, 'Chain', 'Shimano CN-HG71, 6/7/8-speed'], [/^cogspacer/, 'Cassette spacer'], [/^(casslock|cog0)/, 'Cassette lockring and axle'], [/^dork/, 'Spoke protector'],
  [/^rd_bolt/, 'Derailleur mounting bolt'], [/^rd_body/, 'Rear derailleur', 'Shimano Altus RD-M310'], [/^rd_cage_in/, 'Inner cage plate'], [/^rd_cage_out/, 'Outer cage plate'], [/^rd_guide/, 'Guide pulley', '13 teeth'], [/^rd_tension/, 'Tension pulley', '15 teeth'], [/^rd_pbolt/, 'Pulley bolt'],
  [/^ringbolt/, 'Chainring bolt'], [/^ring/, 'Chainring', 'SNAIL 38T narrow-wide, 104 BCD'], [/^crankcap/, 'Preload cap'], [/^pinchL/, 'Pinch bolt'], [/^crankL/, 'Left crank arm', 'BUCKLOS TRX'], [/^crankR/, 'Right crank and axle', 'BUCKLOS TRX, 24 mm axle'],
  [/^cup[RL]$/, 'Bottom bracket cup', 'BSA 68 mm'], [/^cupLo/, 'Lower headset cup'], [/^cupUp/, 'Upper headset cup'], [/^pedalR/, 'Right pedal', 'Shimano PD-EF202 family, rubber pads'], [/^pedalL/, 'Left pedal', 'Shimano PD-EF202 family, left-hand thread'],
  [/^b._carm/, 'Side-pull caliper arm'], [/^b._yarm/, 'Center-pull caliper arm'], [/^b._qr/, 'Brake quick release'], [/^b._pinch/, 'Pinch bolt', 'Clamps the brake cable'], [/^rd_pinch/, 'Pinch bolt', 'Clamps the shift cable'], [/^rd_adj/, 'Barrel adjuster', 'On the rear derailleur'], [/^b._adj/, 'Barrel adjuster'], [/^b._spring/, 'Return spring'], [/^b._bolt/, 'Caliper centre bolt'], [/^b._pivot/, 'Outer pivot bolt'], [/^b._shoe/, 'Brake shoe'], [/^b._sbolt/, 'Brake shoe bolt'],
  [/^facebolt/, 'Faceplate bolt'], [/^faceplate/, 'Stem faceplate'], [/^stembolt/, 'Stem clamp bolt'], [/^stem/, 'Stem', 'Triban, 100 mm'], [/^capbolt/, 'Top cap bolt'], [/^topcap/, 'Top cap'], [/^spacers/, 'Headset spacers'],
  [/^tape/, 'Bar tape'], [/^bar/, 'Handlebar', '31.8 mm clamp'], [/^plug/, 'Bar end plug'], [/^finish/, 'Finishing tape'], [/^lever._hood/, 'Rubber hood', 'microNEW'], [/^lever._blade/, 'Brake lever', 'microNEW'], [/^lever._paddle/, 'Shift paddles', 'microNEW'], [/^lever._clamp/, 'Clamp band'], [/^lever._bolt/, 'Clamp bolt'], [/^leverR/, 'Right shifter body', 'microNEW R7, 7 gears'], [/^leverL/, 'Left shifter body', 'microNEW L3, not connected'],
  [/^stop_dtleft/, 'Housing stop, left', 'For a front derailleur. Not used.'], [/^phone/, 'Phone mount', 'GUB'], [/^headlight/, 'Headlight', 'FUXON'], [/^taillight/, 'Tail light'],
  [/^saddlebolt/, 'Saddle clamp bolt'], [/^saddleclamp/, 'Rail clamp'], [/^saddle/, 'Saddle', 'FISCHER R.E.Med, MTB version, 28 × 14 cm'], [/^rocker/, 'Seatpost cradle'], [/^post/, 'Seatpost', '27.2 mm'], [/^collarbolt/, 'Seat collar bolt'], [/^collarnut/, 'Seat collar nut'], [/^collar/, 'Seat collar'],
  [/^lockframebolt/, 'Lock holder screw', 'One of two'], [/^lockunit/, 'Folding lock', 'ABUS Bordo'], [/^lock/, 'Lock holder', 'ABUS, with rubber strap'], [/^cagebolt/, 'Bottle cage screw', 'One of two'], [/^cage/, 'Bottle cage', 'Half wire, half plastic'], [/^clipguard/, 'Clip-on mudguard'], [/^fork/, 'Fork'], [/^frame/, 'Frame', 'Triban RC100, size M'],
];

const TEETH = { cog1: 12, cog2: 14, cog3: 16, cog4: 18, cog5: 21, cog6: 26, cog7: 32 };
export function describe(id) {
  if (TEETH[id]) return [`${TEETH[id]}-tooth cog`, 'Shimano CS-HG200-7'];
  const c = /^(cable|stop_)/.test(id) && linkOf(id); if (c) { const q = c.run.items[c.i]; return [q[1], q[2]]; }
  const n = NAMES.find(([re]) => re.test(id)); return n ? [n[1], n[2] ?? ''] : [id, ''];
}

/* ---------------------------------------------------------------- chain */
function floatGeometry(mesh) {                                    // undo quantisation so it can be instanced
  const g = new THREE.BufferGeometry(); mesh.updateWorldMatrix(true, false);
  for (const n of ['position', 'normal']) {
    const a = mesh.geometry.attributes[n], out = new Float32Array(a.count * 3);
    for (let i = 0; i < a.count; i++) { out[3 * i] = a.getX(i); out[3 * i + 1] = a.getY(i); out[3 * i + 2] = a.getZ(i); }
    g.setAttribute(n, new THREE.BufferAttribute(out, 3));
  }
  if (mesh.geometry.index) g.setIndex(mesh.geometry.index.clone());
  return g.applyMatrix4(mesh.matrixWorld);
}
class Polyline {
  constructor(pts) { this.p = pts; this.s = [0]; for (let i = 1; i < pts.length; i++) this.s.push(this.s[i - 1] + pts[i].distanceTo(pts[i - 1])); this.length = this.s.at(-1); }
  at(s, out = V()) {
    let a = 0, b = this.s.length - 1; s = clamp(s, 0, this.length);
    while (b - a > 1) { const m = (a + b) >> 1; if (this.s[m] <= s) a = m; else b = m; }
    return out.lerpVectors(this.p[a], this.p[b], (s - this.s[a]) / ((this.s[b] - this.s[a]) || 1));
  }
}
class Chain {
  constructor(rig, tpl) {
    const r = rig.chain.rollers.map(p => V(...p)); this.n = r.length; this.y = r[0].y;
    const dist = (p, c) => Math.hypot(p.x - c[0], p.z - c[1]);
    const mean = (c, f) => { const d = r.filter(f).map(p => dist(p, c)); return d.reduce((a, b) => a + b, 0) / d.length; };
    const min = c => Math.min(...r.map(p => dist(p, c)));
    const ring = [0, 271], cog = [-419, 343]; this.P = [-406, 265]; const low = [-360, 213];
    this.lowV = [low[0] - this.P[0], low[1] - this.P[1]];
    this.c = [{ c: ring, r: mean(ring, p => p.x > 25), o: 1 }, { c: cog, r: mean(cog, p => p.x < -445 && p.z > 335), o: 1 }, { c: this.P, r: min(this.P), o: -1 }, { c: low, r: min(low), o: 1 }];
    this.L = 0; const rest = this.path(0); this.L = rest.length; this.pitch = this.L / this.n;
    let best = [1e9]; for (let s = 0; s < this.L; s += 0.5) { const d = rest.at(s).distanceTo(r[0]); if (d < best[0]) best = [d, s]; }
    this.phase = best[1] % this.pitch; const j0 = Math.round((best[1] - this.phase) / this.pitch);  // our index of exported roller 0
    this.outer = (rig.chain.outer_parity + j0) % 2;
    this.fitError = Math.max(...r.map(p => { let m = 1e9; for (let s = 0; s < this.L; s += 2) m = Math.min(m, rest.at(s).distanceTo(p)); return m; }));
    this.group = new THREE.Group(); this.inst = [];
    for (const m of tpl) {
      const kind = m.userData.kind, count = kind === 'roller' ? this.n : this.n / 2;
      const im = new THREE.InstancedMesh(floatGeometry(m), m.material, count); im.frustumCulled = false; im.userData = { kind, piece: 'chain' };
      this.inst.push(im); this.group.add(im);
    }
  }
  path(deg) {
    const a = deg * Math.PI / 180, [x, z] = this.lowV, C = this.c.map(q => ({ ...q }));
    C[3].c = [this.P[0] + x * Math.cos(a) - z * Math.sin(a), this.P[1] + x * Math.sin(a) + z * Math.cos(a)];
    const tan = C.map((A, i) => {                                 // directed tangent from circle i to i+1
      const B = C[(i + 1) % 4], dx = B.c[0] - A.c[0], dz = B.c[1] - A.c[1], w = B.o * B.r - A.o * A.r;
      const nu = Math.atan2(dz, dx) - Math.acos(clamp(-w / Math.hypot(dx, dz), -1, 1)), n = [Math.cos(nu), Math.sin(nu)];
      return { p: [A.c[0] + A.o * A.r * n[0], A.c[1] + A.o * A.r * n[1]], q: [B.c[0] + B.o * B.r * n[0], B.c[1] + B.o * B.r * n[1]] };
    });
    const build = sag => {
      const pts = [], add = (x, z) => pts.push(V(x, this.y, z)); this.lower = null;
      for (let i = 0; i < 4; i++) {
        const { p, q } = tan[i], B = C[(i + 1) % 4], nx = tan[(i + 1) % 4].p, steps = i === 3 ? 40 : 12, from = pts.length;
        for (let s = 0; s <= steps; s++) { const u = s / steps; add(p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u - (i === 3 ? 4 * sag * u * (1 - u) : 0)); }
        if (i === 3) this.lower = [from, pts.length - 1];
        let a0 = Math.atan2(q[1] - B.c[1], q[0] - B.c[0]), a1 = Math.atan2(nx[1] - B.c[1], nx[0] - B.c[0]);
        while ((a1 - a0) * B.o < 0) a1 += B.o * 2 * Math.PI;
        const m = Math.max(4, Math.ceil(Math.abs(a1 - a0) / 0.09));
        for (let s = 1; s < m; s++) { const t = a0 + (a1 - a0) * s / m; add(B.c[0] + B.r * Math.cos(t), B.c[1] + B.r * Math.sin(t)); }
      }
      pts.push(pts[0].clone()); return new Polyline(pts);
    };
    let pl = build(0);
    if (this.L && pl.length < this.L - 0.01) {                     // the freed length hangs as sag in the lower run
      let lo = 0, hi = 200; for (let i = 0; i < 22; i++) { const m = (lo + hi) / 2; if (build(m).length < this.L) lo = m; else hi = m; } pl = build((lo + hi) / 2);
    }
    return pl;
  }
  // how far each wheel has turned (radians) while the chain ran `pull` of the way out. It turns with the chain until the tail
  // lets go, then coasts to a stop. Pulling the lower end runs everything backwards, so the freehub clicks and the wheel stays put.
  turns(pull) {
    if (!this.reach) {
      const pl = this.path(38), end = (c, r) => { let e = 0; for (let i = 0; i < pl.p.length - 1; i++) if (Math.abs(Math.hypot(pl.p[i].x - c[0], pl.p[i].z - c[1]) - r) < .6) e = pl.s[i]; return e; };
      const [a, b] = this.lower, start = (pl.s[a] + pl.s[b]) / 2 - this.L, low = [this.P[0] + this.lowV[0] * Math.cos(38 * Math.PI / 180) - this.lowV[1] * Math.sin(38 * Math.PI / 180), this.P[1] + this.lowV[0] * Math.sin(38 * Math.PI / 180) + this.lowV[1] * Math.cos(38 * Math.PI / 180)];
      this.reach = [-start, end(this.c[1].c, this.c[1].r) - start, end(this.P, this.c[2].r) - start, end(low, this.c[3].r) - start];
    }
    const D = ease(pull) * (this.L + 330);
    return this.c.map((q, i) => { const m = this.reach[i], x = D - m; return q.o * (x < 0 ? D : m + 70 * (1 - Math.exp(-x / 70))) / q.r; });
  }
  update(slack, open, pull) {
    const deg = 38 * ease(slack), pl = this.path(deg), [a, b] = this.lower, cut = (pl.s[a] + pl.s[b]) / 2;
    const lead = Math.floor((cut - this.phase) / this.pitch), E = pl.at(this.phase + lead * this.pitch), sLead = this.phase + lead * this.pitch;
    const c1 = E.clone().add(V(110, -8, -14)), c2 = V(-70, -240, -60), c3 = V(70, -240, -60), ex = [];
    for (let i = 0; i <= 24; i++) { const t = i / 24, u = 1 - t; ex.push(V(0, 0, 0).addScaledVector(E, u ** 3).addScaledVector(c1, 3 * u * u * t).addScaledVector(c2, 3 * u * t * t).addScaledVector(c3, t ** 3)); }
    ex.push(V(1700, -240, -60)); const exit = new Polyline(ex);
    const D = ease(pull) * (this.L + 330), pos = [];
    for (let j = 0; j < this.n; j++) {
      const s = this.phase + j * this.pitch + (j > lead ? -this.L : 0) + D;
      pos.push(s <= sLead + 1e-6 ? pl.at(((s % this.L) + this.L) % this.L) : exit.at(s - sLead));
    }
    const M = new THREE.Matrix4(), y = V(0, 1, 0), t = V(), n = V(), X = V(), idx = { outer: 0, inner: 0, roller: 0 }, put = (kind, i, m) => { for (const im of this.inst) if (im.userData.kind === kind) im.setMatrixAt(i, m); };
    for (let j = 0; j < this.n; j++) {
      const A = pos[j], B = pos[(j + 1) % this.n], link = j === lead;
      if (link && pull > 0) t.subVectors(A, pos[(j + this.n - 1) % this.n]).normalize(); else t.subVectors(B, A).normalize();
      const yy = y.clone().addScaledVector(t, -t.y).normalize(); n.crossVectors(t, yy);
      const mid = link && pull > 0 ? A.clone().addScaledVector(t, this.pitch / 2) : A.clone().add(B).multiplyScalar(0.5);
      if (link) mid.add(V(0, -34 * ease(open), -8 * ease(open)));
      M.makeBasis(convDir(t), convDir(n), convDir(yy).negate()).setPosition(conv(mid));
      const kind = j % 2 === this.outer ? 'outer' : 'inner'; put(kind, idx[kind]++, M);
      put('roller', idx.roller++, M.clone().setPosition(conv(A)));
    }
    for (const im of this.inst) { im.instanceMatrix.needsUpdate = true; im.boundingSphere = null; im.boundingBox = null; }
    this.pos = pos;
  }
}

/* ---------------------------------------------------------------- bar tape */
class Ribbon {                                                      // one strip wound around a stretch of bar
  constructor(points, side, material, housing) {
    this.housing = housing;
    this.c = new Polyline(points.map(p => V(...p))); this.A = this.c.length; this.h = side === 'R' ? 1 : -1;
    this.pitch = 22; this.k = Math.hypot(2 * Math.PI * 12.8, this.pitch) / this.pitch; this.w = 29;
    this.want = V(0.35, side === 'R' ? -0.55 : 0.55, -0.75).normalize();
    this.n = Math.ceil(this.A / this.pitch * 40); this.g = new THREE.BufferGeometry();
    this.g.setAttribute('position', new THREE.BufferAttribute(new Float32Array((this.n + 1) * 9), 3).setUsage(THREE.DynamicDrawUsage));
    const ix = []; for (let i = 0; i < this.n; i++) for (let q = 0; q < 2; q++) { const a = 3 * i + q; ix.push(a, a + 3, a + 1, a + 1, a + 3, a + 4); }
    this.g.setIndex(ix); this.mesh = new THREE.Mesh(this.g, material); this.mesh.frustumCulled = false;
    // rotation-minimising frames along the bar
    this.f = []; const t0 = this.tan(0); let N = V(0, 0, 1).addScaledVector(t0, -t0.z).normalize();
    for (let i = 0; i <= 80; i++) { const t = this.tan(this.A * i / 80); N = N.clone().addScaledVector(t, -N.dot(t)).normalize(); this.f.push({ t, N, B: t.clone().cross(N) }); }
    this.bump = this.f.map((f, i) => { // where the brake housing lies beside the bar
      const c = this.c.at(this.A * i / 80); let best = 1e9, v = null; for (const h of this.housing) { const d = h.distanceTo(c); if (d < best) { best = d; v = h; } }
      if (best > 19) return null; const d = v.clone().sub(c); return { phi: Math.atan2(d.dot(f.B), d.dot(f.N)), h: Math.min(1, (19 - best) / 3) * 4.4 };
    });
    this.update(0, 0);
  }
  tan(a) { return this.c.at(Math.min(a + 4, this.A)).sub(this.c.at(Math.max(a - 4, 0))).normalize(); }
  frame(a) { return this.f[Math.round(clamp(a / this.A) * 80)]; }
  update(p, away) {
    const a0 = p * this.A, F = this.frame(a0), P = this.g.attributes.position, W = this.want.clone().addScaledVector(F.t, -this.want.dot(F.t)).normalize();
    const T = W, rad = W.clone().cross(F.t).multiplyScalar(-this.h), phi0 = Math.atan2(rad.dot(F.B), rad.dot(F.N));
    const centre = this.c.at(a0), th = 2.3, ri = 7, flat = 80, free = a0 * this.k, rolled = Math.max(0, free - flat), Ro = Math.sqrt(ri * ri + rolled * th / Math.PI);
    const base = centre.clone().addScaledVector(rad, 13), hub = base.clone().addScaledVector(T, Math.min(flat, free)).addScaledVector(rad, Ro), off = this.want.clone().multiplyScalar(110 * ease(away)), q = V(), w = V(), r = V();
    const blend0 = p === 0 ? 0 : 1;
    for (let i = 0; i <= this.n; i++) {
      const a = this.A * i / this.n; let c0;
      if (a >= a0 || !blend0) {
        const f = this.frame(a), phi = phi0 + this.h * 2 * Math.PI * (a - a0) / this.pitch; r.copy(f.N).multiplyScalar(Math.cos(phi)).addScaledVector(f.B, Math.sin(phi)); w.copy(f.t); c0 = this.c.at(a); const bp = this.bump[Math.round(clamp(a / this.A) * 80)], da = bp ? Math.atan2(Math.sin(phi - bp.phi), Math.cos(phi - bp.phi)) : 0, up = bp ? bp.h * Math.exp(-((da / .5) ** 2)) : 0;
        for (let e = 0; e < 3; e++) { q.copy(c0).addScaledVector(w, (e - 1) * this.w / 2).addScaledVector(r, [12.3, 13.3, 13.5][e] + up); this.set(P, 3 * i + e, q.add(off)); }
      } else {
        const l = (a0 - a) * this.k; w.copy(F.t);
        if (l < flat) q.copy(base).addScaledVector(T, l);
        else { const m = l - flat, rm = Math.sqrt(Math.max(ri * ri, ri * ri + (rolled - m) * th / Math.PI)), psi = 2 * Math.PI / th * (Ro - rm); q.copy(hub).addScaledVector(rad, -rm * Math.cos(psi)).addScaledVector(T, rm * Math.sin(psi)); }
        const s = q.clone(); for (let e = 0; e < 3; e++) this.set(P, 3 * i + e, q.copy(s).addScaledVector(w, (e - 1) * this.w / 2).add(off));
      }
    }
    P.needsUpdate = true; this.g.computeVertexNormals(); this.g.boundingSphere = null; this.g.boundingBox = null;
  }
  set(P, i, v) { P.setXYZ(i, v.x / 1000, v.z / 1000, -v.y / 1000); }
}

/* ---------------------------------------------------------------- engine */
const LIVE = o => o.t;
export class Teardown {
  constructor(rig, meshes, tpl, root, mats) {
    this.rig = rig; this.ops = makeOps(rig); this.by = Object.fromEntries(this.ops.map(o => [o.id, o])); this.pieces = new Map();
    for (const m of meshes) {
      const id = m.userData.piece; let p = this.pieces.get(id);
      if (!p) { p = { id, g: new THREE.Group(), acts: [] }; p.g.matrixAutoUpdate = false; root.add(p.g); this.pieces.set(id, p); }
      p.g.attach(m);
    }
    this.chain = new Chain(rig, tpl); this.special('chain', this.chain.group, root);
    this.tapes = {};
    for (const s of ['R', 'L']) {
      const b = rig.bar[s], hs = rig.cables[s === 'R' ? 'F' : 'R'].segs[1][1].map(p => V(...p)), black = new Ribbon(b.black, s, mats.black, hs), white = new Ribbon(b.white, s, mats.white, hs), g = new THREE.Group();
      for (const r of [black, white]) { r.mesh.userData.piece = 'tape' + s; g.add(r.mesh); }
      this.tapes[s] = { black, white, last: -1 }; this.special('tape' + s, g, root);
    }
    this.runs = {};
    for (const [id, d] of Object.entries(rig.cables)) {
      const c = this.runs[id] = new CableRun(id, d);
      for (const [name, g] of Object.entries(c.pieces)) { g.traverse(o => { if (o.isMesh) o.userData.piece = name; }); this.special(name, g, root); }
      this.pieces.get(`cable${id}_cable`).run = c;
    }
    const box = new THREE.Box3();
    for (const p of this.pieces.values()) {
      box.setFromObject(p.g, p.g.children.some(m => Math.abs(m.quaternion.w) < .9999)); p.box = box.clone(); p.mid = box.getCenter(V());
    }
    const ch = this.pieces.get('chain'); ch.box = new THREE.Box3().setFromPoints(rig.chain.rollers.map(p => conv(V(...p)))).expandByScalar(0.006); ch.mid = ch.box.getCenter(V()); // links are instanced: measure the rollers
    for (const o of this.ops) for (const [who, mv, opt] of o.do) {
      let n = 0;
      for (const p of this.pieces.values()) if (typeof who === 'string' ? p.id === who : who.test(p.id)) { n++; p.acts.push({ o, mv: mv ? conv(mv) : null, axis: opt.t ? convDir(mv) : null, turns: opt.t ?? 0, at: opt.at ?? [0, 1], rot: opt.rot ? [conv(opt.rot[0]), convDir(opt.rot[1]), opt.rot[2] * Math.PI / 180] : null }); }
      if (!n) console.warn('take-apart: no piece for', o.id, String(who));
      o.who.push(who);
    }
    // what turns with the chain: about which centre, and which jobs detach it
    const bb = V(0, 0, 271), ax = V(-419, 0, 343), off = (...ids) => ids.map(i => this.by[i]);
    for (const p of this.pieces.values()) {
      const c = p.id;
      if (/^(crankR|ring|pedalR)/.test(c)) p.spin = { w: 0, c: conv(bb), off: off('crank_r', ...(c === 'pedalR' ? ['pedal_r'] : [])), pedal: c === 'pedalR' };
      else if (/^(crankL|pinchL|crankcap|pedalL)/.test(c)) p.spin = { w: 0, c: conv(bb), off: off('crank_l', ...(c === 'pedalL' ? ['pedal_l'] : [])), pedal: c === 'pedalL' };
      else if (/^(cog\d|cogspacer|casslock)/.test(c)) p.spin = { w: 1, c: conv(ax), own: true };
      else if (/^rd_(guide|tension)$/.test(c)) p.spin = { w: c === 'rd_guide' ? 2 : 3, c: p.mid.clone(), own: true };
      if (p.spin) p.spin.held = 0;
    }
    this.last = null; this.pose();
  }
  // a part that was off the bike while the chain ran keeps its angle, and meets the others again when it is refitted
  spinAngle(p, tOf) {
    const s = p.spin, a = this.chain.turns(tOf(this.by.chain_out))[s.w]; if (!s.off) return a;
    const u = Math.max(...s.off.map(tOf)), now = Math.max(...s.off.map(o => o.t)); if (tOf === LIVE && now === 0) s.held = a;
    return a + ((now === 0 ? a : s.held) - a) * ease(u);
  }
  special(id, g, root) { const o = new THREE.Group(); o.matrixAutoUpdate = false; o.add(g); root.add(o); this.pieces.set(id, { id, g: o, acts: [] }); }
  owns(o, id) { return o.who.some(w => (typeof w === 'string' ? w === id : w.test(id))) || (o.tape && id === 'tape' + o.tape) || (o.run && id === `cable${o.run}_cable`) || (o.strip && id === `cable${o.strip[0]}_housing${o.strip[1] + 1}`) || ((o.open || o.pull) && id === 'chain'); }
  // the job that takes exactly this piece off: the most specific match wins
  opFor(id) {
    if (id === 'chain') return this.by.chain_out;
    const c = this.ops.filter(o => !o.slack && !o.strip && !/^release/.test(o.id) && this.owns(o, id));
    return c.sort((a, b) => this.count(a) - this.count(b))[0] ?? null;
  }
  count(o) { let n = 0; for (const id of this.pieces.keys()) if (this.owns(o, id)) n++; return n; }
  set(id, goal) {
    const o = this.by[id]; if (o.goal === goal) return; o.goal = goal;
    if (goal) for (const n of o.needs) this.set(n, 1); else for (const d of this.ops) if (d.needs.includes(id)) this.set(d.id, 0);
  }
  all(goal) { for (const o of this.ops) o.goal = goal; if (!goal) this.laid = false; }
  // everything off and laid out flat; each piece leaves for its place as soon as its own jobs are done
  layOut() {
    if (!this.sheet) {
      const S = this.rig.sheet, q4 = a => new THREE.Quaternion(...a), v3 = a => V(...a); this.sheet = { box: new THREE.Box3(v3(S.box[0]), v3(S.box[1])) };
      for (const p of this.pieces.values()) { const s = S.at[p.id] ?? (/^stop_/.test(p.id) ? S.at.frame : null); p.slot = s && { q: q4(s.q), mid: v3(s.mid), at: v3(s.at), w: s.w, h: s.h }; p.jobs = this.ops.filter(o => this.owns(o, p.id)); if (/^(frame$|stop_)/.test(p.id)) p.jobs = this.ops; }
      for (const o of this.ops) o.mine = [...this.pieces.values()].filter(p => p.slot && p.jobs.includes(o));
    }
    this.all(1); this.laid = true; return this.sheet.box;
  }
  freeze(fn) { const keep = this.ops.map(o => o.t); for (const o of this.ops) o.t = 1; this.pose(); fn(); this.ops.forEach((o, i) => { o.t = keep[i]; }); this.last = null; this.pose(); } // for layout.mjs
  toSlot(p) { return this.laid && p.slot && p.jobs.every(o => o.goal) ? 1 : 0; }
  get amount() { return this.ops.reduce((a, o) => Math.max(a, o.t), 0); }
  get moving() { return this.ops.some(o => o.t !== o.goal) || (!!this.sheet && [...this.pieces.values()].some(p => (p.L ?? 0) !== this.toSlot(p))); }
  step(dt) {
    if (!this.moving) return false; if (this.laid) dt *= 1.7;
    for (const o of this.ops) {
      if (o.t < o.goal && o.needs.every(n => this.by[n].t === 1)) o.t = Math.min(1, o.t + dt / o.dur);
      else if (o.t > o.goal && this.ops.every(d => !d.needs.includes(o.id) || d.t === 0) && !o.mine?.some(p => p.L)) o.t = Math.max(0, o.t - dt / o.dur);
    }
    if (this.sheet) for (const p of this.pieces.values()) { const g = this.toSlot(p), l = p.L ?? 0; if (g > l && p.jobs.every(o => o.t === 1)) p.L = Math.min(1, l + dt / 1.5); else if (g < l) p.L = Math.max(0, l - dt / .8); }
    this.pose(); return true;
  }
  finish() { for (let i = 0; i < 80 && this.moving; i++) this.step(1e3); }
  matrix(p, tOf = LIVE, out = new THREE.Matrix4()) {
    const pos = V(), R = new THREE.Matrix4(), A = new THREE.Matrix4(), B = new THREE.Matrix4(), rot = (c, ax, ang) => R.premultiply(A.makeTranslation(-c.x, -c.y, -c.z)).premultiply(B.makeRotationAxis(ax, ang)).premultiply(A.makeTranslation(c.x, c.y, c.z));
    const sp = p.spin, th = sp ? this.spinAngle(p, tOf) : 0, Yr = V(0, 0, 1);
    if (th && sp.own) rot(sp.c, Yr, th); if (th && sp.pedal) rot(p.mid, Yr, -th);      // pedals stay level
    for (const a of p.acts) {
      const u = part(tOf(a.o), a.at); if (!u) continue;
      if (a.turns) rot(p.mid, a.axis, a.turns * 2 * Math.PI * u);
      if (a.rot) rot(a.rot[0], a.rot[1], a.rot[2] * u);
      if (a.mv) pos.addScaledVector(a.mv, u);
    }
    out.makeTranslation(pos.x, pos.y, pos.z).multiply(R); if (!th || sp.own) return out;
    R.copy(out); rot(sp.c, Yr, th); return out.copy(R);
  }
  pose() {
    for (const p of this.pieces.values()) if (p.acts.length || p.slot) {
      this.matrix(p, undefined, p.g.matrix);
      if (p.L) { const u = ease(p.L), s = p.slot, a = V(), q = new THREE.Quaternion(), k = V(), c = s.mid.clone().applyMatrix4(p.g.matrix); p.g.matrix.decompose(a, q, k); q.slerp(s.q, u); c.lerp(s.at, u); c.z += Math.sin(Math.PI * u) * .25; p.g.matrix.compose(c.sub(s.mid.clone().applyQuaternion(q)), q, k); }
      p.g.matrixWorldNeedsUpdate = true;
    }
    const key = [this.by.slack.t, this.by.chain_open.t, this.by.chain_out.t].join();
    if (key !== this.last) { this.last = key; this.chain.update(this.by.slack.t, this.by.chain_open.t, this.by.chain_out.t); }
    for (const o of this.ops) { if (o.run) this.runs[o.run].pull(clamp((o.t - .2) / .8)); if (o.strip) this.runs[o.strip[0]].houses[o.strip[1]].set(o.t); }
    for (const [s, T] of Object.entries(this.tapes)) {
      const t = this.by['tape_' + s].t; if (t === T.last) continue; T.last = t; const L = (a, b) => clamp((t - a) / (b - a));
      T.black.update(L(.06, .36), L(.36, .46)); T.white.update(L(.4, .92), L(.92, 1));
    }
  }
  // world box of pieces with the given jobs finished
  bounds(ids, done = o => o.t) {
    const b = new THREE.Box3();
    for (const id of ids) { const p = this.pieces.get(id); if (!p) continue; if (this.toSlot(p)) { b.union(new THREE.Box3().setFromCenterAndSize(p.slot.at, V(p.slot.w, p.slot.h, .04))); continue; } if (p.run && done(this.ops.find(o => o.run === p.run.id)) > .5) { b.union(p.run.coil); continue; } b.union(p.box ? p.box.clone().applyMatrix4(this.matrix(p, done)) : new THREE.Box3().setFromObject(p.g)); }
    return b;
  }
}
