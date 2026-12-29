# RC100 Workshop

Interactive workshop for a modified **Triban RC100** — live at
**https://thejeswi.github.io/rc100/**.

## What it is for

I want one place to keep an **inventory of my bike parts** and **try combinations**
before buying or bolting anything on:

- **Inventory** — every part on the bike today with brand, spec, weight, price and
  where it sits: frame, cockpit, drivetrain, brakes, wheels, cargo/accessories.
  Plus a shelf for spares and take-offs, and a wishlist of parts I might buy.
- **Mount map** — every interface on the bike (eyelets, thread sizes, clamp
  diameters, seatpost, steerer, axle, brake mounts) with state `ok` / `unknown` /
  `none`, so I can see what can bolt where.
- **Try combinations** — before fitting a candidate part, check it against the
  current build and the mount map: speed class, bottom bracket standard, hub spacing,
  rack/pannier clearance, tyre clearance, brake type. The try-on report says what
  fits, what needs a check, and what breaks; "fit anyway" keeps warnings visible.
- **3D bike** — a photo-matched 3D model of the actual bike (1×7, drop bar, rim
  brakes, 37 mm tyres, racks, lock, lights) that can be recoloured, taken apart and used
  to follow cables and repairs.
- **Care** — fixes for this bike, e.g. spongy brakes, with steps and 3D links.

The goal is a small personal "bike configurator" backed by real data for this frame:
know what is fitted, what I own, what I could fit, and what it costs — without
guessing compatibility.

## Screenshots

Every piece of the bike at its true relative size:

![All pieces of the bike laid out](screenshots/rc100-all-components.png)

<table>
<tr><td width="25%"><img src="screenshots/rc100-try-colours.png" alt="Try new colours"><br>Try new colours</td><td width="25%"><img src="screenshots/rc100-take-apart.png" alt="Take the bike apart"><br>Take the bike apart</td><td width="25%"><img src="screenshots/rc100-inspect-a-part.png" alt="Look at one part"><br>Look at one part</td><td width="25%"><img src="screenshots/rc100-follow-a-cable.png" alt="Follow a cable"><br>Follow a cable</td></tr>
<tr><td width="25%"><img src="screenshots/rc100-find-upgrades.png" alt="Find upgrades that fit"><br>Find upgrades that fit</td><td width="25%"><img src="screenshots/rc100-check-luggage-fit.png" alt="Check if luggage fits"><br>Check if luggage fits</td><td width="25%"><img src="screenshots/rc100-parts-list.png" alt="See every part"><br>See every part</td><td width="25%"><img src="screenshots/rc100-repair-guide.png" alt="Fix spongy brakes"><br>Fix spongy brakes</td></tr>
</table>

## Pages

| Page | What |
|---|---|
| `/rc100/` | Home: pick a job |
| `/rc100/tryon/` | 3D bike: colours, take apart, cables |
| `/rc100/parts/` | Parts inventory, mounts, shelf, wishlist, try-on |
| `/rc100/care/` | Repair guides for this bike |
| `/rc100/model/` | How the 3D model was built, downloads, references |

The reference page links to the pictures used; they are not copied here.

## Source

- `model/build_bike.py` and `model/parts/*.py` build the bike in Blender 4.3. `drivetrain_v3.glb` comes from `model/drivetrain_studio_v3.html`.
- `model/export_web.py` and `model/build_web.sh` turn it into the web model.
- `model/tryon/` is the source of the 3D bike page. `tryon/` is the built copy.
- `shared/nav.py` writes the navigation into every page.
- `MODELLING.md` has the measuring method, known estimates and lessons. The owner's photos it mentions are not in this repo.
- The full model, `rc100.glb`, is a download on the [Releases page](https://github.com/thejeswi/rc100/releases/latest). It is not in the repo. The 3D page uses the small `tryon/rc100-web.glb`.
