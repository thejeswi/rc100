# Gravel bikes

`gravel.py` builds a gravel bike in Blender 5.3.1 from the maker's size table. `bikes.py` holds the tables and the looks, `logos.py` the names on the frames, `make_bikes.py` the parts and the fit advice.

```bash
blender -b --factory-startup -P gravel.py -- grizl out/grizl --pictures     # raw.glb, geo.json and check pictures
npx -y @gltf-transform/cli@4 optimize out/grizl/raw.glb model.glb --compress meshopt --join false --flatten false --instance false --palette false --simplify false
python3 make_bikes.py out <app>/data/bikes                                   # bike.json of every bike, and the list
CHROME=... node thumbs.mjs <address of the built app> pics grizl diverge     # new pictures, after the new model.glb is in the built app
python3 make_pictures.py pics <app>/data/bikes                               # poster.webp and thumbs/, needs Pillow
```

**A new bike:** one entry in `bikes.py`, one in `WORDS` of `logos.py`, one in `SPEC` of `make_bikes.py`. Numbers come from the maker's own page. The build stops when the fork does not fit the table, which catches most typing errors.

**What is true to size:** all frame angles and lengths, wheels, tyres, gears, crank, stem and bar width. **What is simplified:** tube shapes, levers, brakes, derailleurs, saddles. They were matched by eye and by outline to the makers' side pictures, which are not in this repo: lay the picture over the model so that both axles meet, then read the tubes off in mm (`tt`, `dt`, `ss`, `cs` in `bikes.py`). Colours are set so that the model in the app's workshop light looks like the picture. None of the makers made or checked these models.

**The names** on the frames are drawn by hand as plain shapes in `logos.py`, with size, place and slant per bike. They are not the makers' logo files.
