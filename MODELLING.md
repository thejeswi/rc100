# Modelling the RC100: how to get it right

Read this before changing geometry. It comes from reviewing the build sessions of 26–28 Dec 2026 and from fixing what they left behind.

## What went wrong

**The front brake took ten Ralph iterations, after several earlier rounds, and still had no working shape.**

The task file quoted the real part as "47–60 mm reach". It also said "do NOT change mount coords". The mount in the model needed about 74 mm at the front and 92 mm at the rear. No caliper with the right shape could fit, so every pass stretched the arms and then polished them. Moving the two mounts and laying the arms out from the owner's photo fixed it in one pass.

Other causes seen in the logs:

- **References went unread for most of the loop.** The Ralph agent opened the product photos in iterations 1, 2 and 10. In iterations 3 to 9 it looked only at its own render, so drift was invisible.
- **Some parts were built without looking at a photo.** The wheel sessions returned no images at all. The result was a tyre with loose boxes as tread.
- **Detail came before shape.** Grooves, hex sockets, knurling and pockets were added to arms that did not reach their pivots.
- **"PASS" came from questions with easy answers.** "Does it read as a dual-pivot caliper?" got a yes. The local 9B model called the same part single-pivot and dual-pivot on different runs.
- **Occlusion was explained away.** A camera was moved until the pads looked equal. The arms were still wrong.
- **Lighting hid errors.** The scene was about one stop too bright. Tan tyres rendered white, so nobody noticed the tread or the colour.
- **A helper bug survived every audit.** `_knurled_cyl` drew parts half their length too high, so the barrel adjuster floated.
- **Confident numbers were not checked.** Tyres were 32 mm in the code. The owner's are 37 mm.

## Rules

1. **Numbers before shapes.** List the part's real dimensions and where each came from: datasheet, photo measurement, or guess. Compute what the model implies (reach, clearance, bolt spacing) and compare. If they disagree, fix the parent geometry first.
2. **No frozen constraint without a check.** If a task says "do not change X", first prove the part can fit with X as it is. If it can't, stop and say so.
3. **Work in the part's own axes.** A caliper lives in the plane across its bolt. Define that frame once, lay the part out in 2D millimetres from a straight-on photo, then transform. See `Frame` in `parts/brakes.py`.
4. **Measure the photo.** Pick two points with a known distance, get mm per pixel, and read off the main points. Write them in the code as mm.
5. **Order: silhouette, connections, proportions, surface, small detail.** Do not start a stage until the one before matches. Every arm must reach its pivot and every bolt must go through something.
6. **Put the reference beside the render every time.** Same angle, same crop, one image. Never judge a render alone.
7. **Ask for differences, not a verdict.** Use: "List the five largest shape differences between left and right, biggest first, with a position for each." Do not ask "does it look right?".
8. **Stop after two failed tries at the same defect.** The cause is then upstream: mount, axis, scale or a helper. Go up a level.
9. **Let code check what code can check.** Distances, collisions, floating parts and symmetry come from the mesh, not from a vision model. `export_web.py` shows how with BVH trees.
10. **Look at colour under neutral exposure.** Compare one known colour, such as the tyre, with the photo before judging materials.
11. **Take it apart.** If a part can't be separated into real pieces with real bolts, the model is a sculpture. The take-apart page exposes this quickly.
12. **Label guesses.** "Estimate" in a comment costs nothing. A wrong number that looks measured costs a day.

## Cables

`parts/cables.py` holds one continuous path per cable: lever, housing, bare cable, housing, pinch bolt, end cap. Change the route there. Blender draws it for renders, and `rig.json` passes the same path to the page, where `tryon/cables.js` builds the cable, housings and ferrules.

- Use Park Tool's names: cable, housing, ferrule, housing stop, barrel adjuster, pinch bolt, cable end cap.
- Housing only where the cable bends. Between frame stops the cable is bare.
- Brake housing is 5 mm and wound. Shift housing is 4 mm with lengthwise wires.
- The first model ran full housing on top of the top tube with invented clips. The photos showed two stops underneath.

## Measuring from a photo

`tools/photo_camera.py` solves the camera of `refs/photos/01-profile-full.jpg` from nine known frame points. `onplane()` then turns any pixel into millimetres on a plane you choose. `./bz.sh inspect.py -- photo01` renders the model through the same camera, so you can lay it over the photo. Use it for every part that shows in that picture.

- The fit is good to about 5 px at most points. Two points on the down tube and top tube are off by about 20 px, so the frame angles in the model are not exact. Expect about 3 mm on small parts, more far from the frame plane.
- The photo is taken from the front right. The far side of a part shows up to the right of the near side.
- Bottle cage, lock holder, clamp band and the TRIBAN lettering were placed this way (`parts/carriers.py`, `build_bike.py`).
- Confirmed by the owner: lock holder and bottle cage each have two screws, and the cage is half wire, half plastic.
- The RC / TRIBAN / 100 sticker is on top of the top tube only, not on the sides. RC is drawn in diagonal lines (photo 09).
- Estimated: left side of the lock holder, exact screw positions, cage spine width. The clamp band low on the seat tube is copied from the photo; its purpose is unknown.

## Moving parts that drive each other

When the chain runs, everything it touches turns: chainring, both cranks, pedals (which stay level), cassette and jockey wheels. `Chain.turns()` in `tryon/teardown.js` gives the angle from chain travel divided by radius. Pulling the chain out by its lower end runs it backwards, so the freehub clicks and the rear wheel stays still. When refitting, the real wheel would turn with the cassette; the page leaves it still.

## Splitting work between agents

- One agent owns shared geometry (`bike_geo()`, mounts, axles). Part agents may report that it is wrong. They must not work around it.
- Give each part agent: two photos, the dimension table, the local axes, and a side-by-side check it must produce.
- Use the strongest model for layout and for the audit. Use a cheap one for bolts, text and small repeats.
- Three careful passes beat ten blind ones. Parallel polishing of a wrong shape is wasted.

## Prompt to reuse

```text
Part: <name>. Photos: <straight-on>, <three-quarter>. Known sizes: <mm, with source>.
1. Open both photos. Write a table: feature, photo position, mm, source (measured / datasheet / guess).
2. Compute what the current mounts imply for this part. If it is outside the known sizes, STOP and report.
3. Lay out the silhouette in the part's own 2D axes. Render it from the photo's angle.
4. Make one image: photo left, render right, same scale. List the five biggest shape differences.
5. Fix the biggest. Repeat 4. Add surface detail only when no difference is larger than 2 mm.
6. Finish with: gaps measured on the mesh, parts not connected to anything, and every remaining guess.
```

## Still guessed

- Brake bolt heights. The tyre-to-caliper gap (4 mm front, 4.9 mm rear) follows from them, so measure it on the bike.
- Pedal outer size (about 104 × 97 × 19 mm). It was read from pictures.
- Tyre model name. The size, 37-622, came from the owner.
- Handlebar bend. It has not had the treatment above yet and is the best next target.
- Lever blade depth, seen from the side. Outline and hood were measured from photos 08, 09 and 10.
- Bottom bracket cable guide. The photos show the bare shift cable on both sides of it, not the guide.

## Rear triangle

The chainstays are **straight**, confirmed by the owner and photos 01-05. They taper from about 24 mm at the
bottom bracket to 17 mm at the dropout. Both ends are set once in `parts/frame_bits.py` (`CS_F`, `CS_R`), and the
frame and the shift cable stop both read them. Move the stay there, never in `build_bike.py` alone.
The dropout is a flat plate with a curved inner edge; its two arms reach the seatstay and chainstay sockets.
Socket positions and diameters are scaled from photo 01, so treat them as about ±4 mm.
After any change here run `./bz.sh overlap_stays.py`. The cassette lockring and derailleur hanger overlapping the
dropout are old and hidden; the tyre, chain, chainring, crank and cables must not appear.

## Saddle, seatpost and tail light

The saddle is the FISCHER R.E.Med memory foam saddle in its **MTB version** (EAN 4008153856778, 28 x 14 x 8 cm).
The prints on it match photo 06. `parts/saddle.py` holds four curves along its length: top, bottom edge, half width
and pad thickness. They were measured off the maker's side, front and rear views, so change those lists, not the mesh.
Prints and texture are projected onto the cover and follow any change.
Its height and set-back come from `tools/photo_camera_06.py`, which solves the camera of photo 06. Expect about 10 mm of error.
The seatpost head (set back, one bolt from below) follows photo 06 and Decathlon's picture of the stock bike.
The bolt itself is hidden in the owner's photo. The tail light is 68 x 33 mm from the same camera; its width is a guess.

## Keeping the page fast

Pipeline: `build_bike.py -- final`, `inspect.py`, `export_web.py`, `slim_web.py`, then `./build_web.sh`.
- `slim_web.py` drops triangles buried inside the same piece and stores repeated shapes once. It never changes a visible surface.
  If a new part shows a hole on the page, add its piece name to `WHOLE` in that file.
- Pages use the WebP files that `pics.py` makes in `model/pics/`. Never link a page to the PNG renders: they are ten times bigger.
- `tryon/main.js` turns shader error checks off. Turn them on (`checkShaderErrors`) while changing materials.

## Upgrade suggestions

`tryon/upgrades.js` holds what is fitted, what a new part must match and what to search for. `tryon/search.js` holds the search sites.
Link to a web search, not a shop page: shop pages disappear. Never claim a fit that was not measured; set `lvl: 'check'` and say what to measure.

Wheel skewers follow the photos: front lever on the drive side (photo 07), rear nut on the drive side (photos 04, 05). The rear lever's angle is an estimate.

## Laid-out view and pictures

"All apart" ends in a flat lay at true relative size. The places are worked out once and shipped in `tryon/sheet.json`; run `node layout.mjs <page address>` again after adding or reshaping parts (`HOME` in `layout.py` says where each group goes).
`thumbs.mjs` makes the part and view pictures, `demo.mjs` the feature screenshots. Icons in `post-icons.js` come from the Swiss Post Design System (Apache 2.0, see `ICONS-LICENSE.txt`).

## Two views

The site is one bike seen two ways: **3D** (`tryon/`) and **Table** (`parts/`). The switcher comes from `shared/nav.py`. Switching keeps the open part (`IN3D` in the table, `part` in `tryon/upgrades.js`).
The address bar always describes what is open: `where()` writes it and `go()` reads it, both in `tryon/main.js`. Change them together.
