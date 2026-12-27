# Rendering the room

These scripts made the images in `assets/layers`. The profile never runs them. You only need them to change the look of the room.

1. Install Blender as a module, plus the helpers: `pip install bpy numpy scipy scikit-image opencv-python-headless pillow`
2. Install the [MPFB2](https://github.com/makehumancommunity/mpfb2) extension for Blender. The body comes from its CC0 base mesh.
3. Run from this folder:

```sh
mkdir -p out
python human.py
for mood in awake panic asleep; do python pose.py $mood; done
for period in night dawn day dusk; do python outside3d.py $period out/view_$period.png 1.25; done
for room in "awake night" "awake day" "awake warm" "panic night" "panic day" "asleep night" "asleep day"; do
  set -- $room
  python scene3d.py $1 $2 out/$1_$2 1.25 40 frames
done
python pack.py awake_night awake_day awake_warm panic_night panic_day asleep_night asleep_day
```

A full run takes about 45 minutes on two CPU cores.
