# Tiny Robot Coffee Buddy Art Jam

Entry for `u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f` — one square
picture of the cutest tiny robot buddy holding a cup of coffee.

## What it is

`main.py` draws the picture programmatically with only the Python standard
library — no images are fetched, no third-party packages are needed. It
builds the scene from shapes (rounded rectangles, circles, capsules, arcs,
polygons) on a 2x-supersampled canvas, then downsamples and writes a
deterministic PNG:

- a cream-and-orange robot with big sparkling eyes, blush, a happy smile,
  a heart-tipped antenna, and a heart badge on its belly;
- one arm waving hello, the other holding up a steaming terracotta mug of
  coffee with latte-art heart;
- a warm peachy background with soft bokeh, sparkles, a rug, and coffee
  beans — one complete square picture that reads as a game icon.

## Run

```sh
python3 main.py            # writes /output/entry.png
OUTPUT_DIR=./output python3 main.py   # local run
```

Output: `entry.png`, 1024x1024, ~59 KB (limit: 1024x1024, 1 MiB).
The program is deterministic: repeated runs produce byte-identical PNGs.

## License

MIT — see `LICENSE`.
