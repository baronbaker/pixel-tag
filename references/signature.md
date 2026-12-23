# Signatures and handwriting

This is the easiest way in, and usually the best result. Lettering you invent will always look like lettering you invented. Their own hand, slashes and bad habits included, is something nobody else has.

## What to ask for

Best: a screen recording of them writing it in any drawing app.

- Plain background, one ink colour, strong contrast. Light on dark and dark on light both work.
- Nothing else on screen: no toolbar over the writing, no zooming or panning while they write.
- Write at a normal speed. The tracer keeps their rhythm: slow at corners, fast on slashes.
- Several takes are welcome. Clear the page between them and leave a second's pause.

A phone photo of ink on white paper works too: flat, evenly lit, cropped to the writing.

## From a video

```bash
python scripts/trace_handwriting.py sig.mp4 --list
python scripts/trace_handwriting.py sig.mp4 --take 2 --out strokes.json
```

It finds when each pixel of ink first appeared and joins those moments into pen strokes. Open `strokes_preview.png` and check:

1. **Count.** A connected letter should be one stroke. Many short pieces mean the pen marker or cursor was recorded ahead of the ink; ask for a clip without a visible cursor, or crop it.
2. **Order.** Numbers should run the way they wrote.
3. **Groups.** Printed in the summary. Each group wobbles as one, so give every stroke of a letter the same group: `--groups "1,2,2,3,3,3,4,5,5"`.

The "distance from real ink" figure says the trace sits on the ink. It does not say that no ink was missed; only the preview shows that.

## From a photo

```bash
python scripts/trace_handwriting.py sig.jpg --out strokes.json
python scripts/trace_handwriting.py sig.jpg --out strokes.json --order "2,1,3r,4"
```

A photo has no time in it. The tracer thins the ink to a line, goes straight on at crossings and works left to right. Loops and crossings often split into several strokes. Look at the numbered preview, work out how a hand would have written it, and give the order; `r` after a number reverses that stroke. If it is badly tangled, a ten-second recording will be quicker than untangling it.

## Choosing between takes

Judge them as pixels, not as handwriting. Proof two candidates and compare stills. Prefer the one where small letters stay open, and whose shape leaves room for the dot if the story puts him beside it. Tell them which you chose and offer the others.

## Editing strokes.json

```json
{"strokes": [{"group": "B", "points": [[253, 208, 0.13], [264, 209, 0.15]], "nib": 1.1}]}
```

Points are x, y and, for video, seconds. Optional per stroke: `nib` makes it heavier or lighter (big letters are already drawn heavier than small ones), and `smooth: true` runs a curve through a few hand-placed points. That is also how to write a name in a script the built-in alphabet lacks: place the points yourself, in stroke order.

## Privacy

A signature can identify someone and can be misused. Work on it locally, do not put it in a public example or repository, and mention once that a recognisable legal signature in a public video is worth a second thought. A simplified tag version is the safer thing to publish.
