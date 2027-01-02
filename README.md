# Bikes in 3D

Live at **https://thejeswi.github.io/rc100/**

My own Triban RC100 and five popular gravel bikes, at true size. Turn them, recolour them, see every part and what fits.

![The RC100 in the apartment](screenshots/apartment.webp)

| Bike | What you can do |
|---|---|
| **Triban RC100** (mine, modified) | Take it apart in 52 jobs, follow every cable, colours, luggage, parts, wish list, mounts, upgrades |
| Canyon Grizl 7 · Specialized Diverge 4 Comp Alloy · Trek Checkpoint ALR 5 · Giant Revolt 1 · Cube Nuroad Race | Colours, parts, mounts, upgrades that fit |

![Parts of the RC100](screenshots/parts.webp)

![The Grizl in the forest](screenshots/forest.webp)

There are two places, the apartment and outside, and one menu strip at the bottom for everything. On a ride you steer it yourself, with keys, touch or a gamepad, through a few Berlin streets, past gardens and into a forest with a gravel loop.

Colours and views are in the address, so every setup can be shared as a link. `#bike=grizl` opens a bike, `#go=parts` its parts, `#go=bikes` the list.

## How sure are the facts?

- **RC100:** read from the real bike and its photos. What was never measured says so.
- **Gravel bikes:** from each maker's own page, linked under Help. Frame angles and lengths follow the size tables; the shapes of the parts are simplified. Not made or checked by the makers. Names belong to their owners.
- Fit advice is a starting point. Check your own bike before you buy.

## Source

- `app/` is the built site: static files, no server, no tracking. Built with TypeScript, Preact and three.js.
- `model/gravel/` builds the gravel bikes from their size tables.
- `model/build_bike.py` and `model/parts/*.py` build the RC100 in Blender 4.3; `model/export_web.py` and `model/slim_web.py` turn it into the web model. `drivetrain_v3.glb` comes from `model/drivetrain_studio_v3.html`.
- `MODELLING.md` has the measuring method, known estimates and lessons. The owner's photos it mentions are not in this repo.
- The full RC100 model, `rc100.glb`, is on the [Releases page](https://github.com/thejeswi/rc100/releases/latest).
- `tryon/`, `parts/` and `care/` only forward old links to the app.
