# Gravel bikes

`gravel.py` builds a gravel bike in Blender 5.3.1 from the maker's size table. `bikes.py` holds the tables and the looks, `make_bikes.py` the parts and the fit advice.

```bash
blender -b --factory-startup -P gravel.py -- grizl out/grizl --pictures     # raw.glb, geo.json and check pictures
npx -y @gltf-transform/cli@4 optimize out/grizl/raw.glb model.glb --compress meshopt --join false --flatten false --instance false --palette false --simplify false
python3 make_bikes.py out <app>/data/bikes                                   # bike.json of every bike, and the list
```

**A new bike:** one entry in `bikes.py`, one in `SPEC` of `make_bikes.py`. Numbers come from the maker's own page. The build stops when the fork does not fit the table, which catches most typing errors.

**What is true to size:** all frame angles and lengths, wheels, tyres, gears, crank, stem and bar width. **What is simplified:** tube shapes, levers, brakes, derailleurs, saddles. They were matched by eye and by outline to the makers' side pictures, which are not in this repo. None of the makers made or checked these models.
