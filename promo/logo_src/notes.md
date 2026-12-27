# hands: logo and cover

**Idea.** The palm of the hand is the classic Windows arrow, its tail is the wrist, five fingers are five agents, each in its own colour. White is the human. One look gives both words: hand and cursor. On the cover the word has five letters, so every letter gets its own cursor and is lit by it; the wall is full of tiny pressed arrows that show only where the light falls.

**Geometry** (`geometry.py`, one source for 3D and SVG). The arrow is `ARROW` of `ref/scene_v1.py` made exactly symmetric (largest move 0.018 of its length): every edge lies on a multiple of 22.5 degrees. Fingers: one width, one gap, cut parallel to the arrow, leaning -11.25, 0, 11.25, 22.5 degrees, the thumb 45. All five tip centres lie on one circle whose centre is on the slanted edge of the arrow.

**Colours.** Thumb to little finger: orange #FF7A00, pink #FF3CA0, violet #965FFF, blue #00AAFF, green #28E15A; palm #FFFFFF; tile #0B0C16.

**Font.** Exo (variable), ExtraBold 800 for the word with softened corners, Medium 500 for the tagline. The font file says: "Copyright 2017 The Exo Project Authors (https://github.com/NDISCOVER/Exo-1.0)", "This Font Software is licensed under the SIL Open Font License, Version 1.1."

## Files
`logo.png` 1024, transparent corners · `logo.svg` flat, same geometry · `icon_64.png` own 3D render with thicker light · `icon_32.png` drawn again on the pixel grid · `cover.png` 1280 x 640 · `sketches.png` twelve ideas, variants, construction · `work/` tests, linear passes

## Commands (from this folder; every render holds the GPU about 50 s)
```
python geometry.py                      # mark.npz
python flat.py                          # logo.svg
R="python U:/many-hands-studio/render.py U:/many-hands-studio/logo/scene.py"; W=U:/many-hands-studio/logo/work
for s in 0 1 2; do $R logo $W/logo_$s.npy --res 2048 --spp 256 --seed $s; done
python post.py logo logo.png work/logo_0.npy work/logo_1.npy work/logo_2.npy
for s in 0 1; do $R cover $W/cover_$s.npy --res 2560 --spp 256 --seed $s; done
python post.py cover cover.png work/cover_0.npy work/cover_1.npy
python geometry.py small                # mark_small.npz
$R logo $W/s1.npy --res 768 --spp 256 --mark U:/many-hands-studio/logo/mark_small.npz --scale 1.24 --lift 5 --shine 0 --spill 34 --base .85 --tip 1.15 --hot .35 --hote 1.2 --low 1. --edge .4 --rim .7 --pg0 .95 --pg1 .85 --keyp 1.6 --pt .12
python icons.py work/s1.npy             # icon_64.png, icon_32.png
python sketches.py                      # sketches.png
```
Any number in `class P` of `scene.py` can be set on the command line: `--rim .8`. A quick look: `--res 1024 --spp 96`, a detail: `--crop x0,y0,x1,y1` (0 to 1).

The cover prints pixel boxes: mark 65.6 to 453.9, word 509.8 to 1151.8, cursors up to 1212.3 across; 92.2 to 539.0 down. The margin is 60.

## Weak points
- At 4x zoom a few tiny dark nicks sit on the glass edge near the finger tips (refraction). `--edgep 3 --gr .05` was meant to close them, not judged yet.
- `icon_32.png` has no light rim: on a dark page its tile melts into the page, only the hand is seen.
- The flat SVG has none of the glow; it is a plain sign, not a copy of the render.
- On the cover the cursors hide the lower right corner of each letter.
- Five bright fingers can remind of a children's or charity hand; the dark glass works against it, the flat version less so.
- Other products use a hand as a sign too. Likeness was judged from memory only: no search for marks or names was made here.
