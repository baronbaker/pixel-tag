---
name: pixel-tag
description: Make chunky pixel-art animations starring a little dot who writes names, pulls faces and turns into things (eraser, bomb, heart, bell and 27 more). Use it for an animated name, signature or handle, a video tag, watermark, intro or outro ("edited by"), a pixel mascot or reaction sticker, or to turn someone's own handwriting or signature, from a video or photo, into a pixel animation. Also use it when someone shares a clip or image and wants that kind of chunky, wobbly, hand-drawn pixel look, even if they never say "pixel tag". Exports transparent and green-screen video, WebM and GIF.
---

# Pixel tag

You direct a small pixel dot. He can write a name, wear 30 expressions, turn into 31 objects, and do things to the name: erase it, eat it, blow it up, paint it. You write a **story**, a short JSON list of beats, and the scripts draw, check and encode it.

The point is to make something that belongs to this person. `examples/angry-eraser.json` is the cartoon this grew out of; it is one example, not a template to rename. Reuse it only if they ask for it.

## Start here: what did they give you?

| They have | Do this |
|---|---|
| **A signature: a video of them writing it, or a photo** | The easiest start, and the best result: their real strokes, in their real order. See the next section. |
| Just a name | Write it with the built-in marker alphabet. Offer the signature route in one line. |
| A clip or image whose look they like | Measure it first: `references/style-references.md` |
| No name, just a character or reaction | Leave `name` out and tell the story without it |

### The easiest way: their own signature

Ask for a screen recording of them signing on a plain background, in any drawing app: white on black or black on white, no hurry, a pause of a second if they record several takes. A photo of ink on paper also works.

```bash
python scripts/trace_handwriting.py signature.mp4 --list                       # how many takes, and when
python scripts/trace_handwriting.py signature.mp4 --take 2 --out strokes.json  # trace one
python scripts/pixel_tag.py proof story.json --strokes strokes.json --out out/
```

Then look at `strokes_preview.png`. Strokes should be numbered in the order a person would write them, and parts of one letter should share a group, because each group wobbles as a unit. Fix groups with `--groups "1,2,2,3"`. With several takes, pick the one that reads best at a small size and leaves room beside it, and say why.

A video records the order and rhythm of the pen. A photo cannot, so the tracer guesses; check the numbers and correct them with `--order "2,1,3r"` (r reverses a stroke). Details and fixes: `references/signature.md`.

Trace people's own handwriting only. If the signature belongs to someone else, do not recreate it; write the name in the built-in alphabet instead. When a reference shows another artist's tag, take its look and motion, never its mark.

## Workflow

1. **Get the material.** Trace or measure the reference before designing anything.
2. **Invent the story.** Ask only what you cannot guess: what it is for, and the mood. Then propose. A good story has one idea and a turn: he wants something, something happens, he reacts. If they would enjoy choosing, run `python scripts/pixel_tag.py menu --out out/` and show them the faces, props and effects.
3. **Write `story.json`.** Every beat and setting is in `references/storyboard.md`. Read it before writing your first story.
4. **Proof it.** `python scripts/pixel_tag.py proof story.json --out out/` takes seconds and makes a numbered contact sheet. Look at it properly:
   - Does the name read, at a glance, at a small size?
   - Can you follow the story with no explanation?
   - Did it report anything touching the frame edge? People scale these overlays down, and a cut-off edge shows.
   - Does he sit clear of the name, or do they crowd each other?
   - Is the last drawing the one you want people to be left with?
   - `--still 40,72` saves chosen drawings large.
5. **Show them, then render.** `python scripts/pixel_tag.py render story.json --out out/` writes the videos and compares every drawing in each file with what was meant. Share the result, not the process.
6. **Iterate.** Change only what they asked about, and say what you left alone. Seeds make every drawing repeatable, so untouched beats stay identical.

## A story in full

```json
{
  "name": "Otto",
  "story": [
    {"do": "enter", "style": "drop", "at": "start"},
    {"do": "write"},
    {"do": "move", "to": "right", "style": "around"},
    {"do": "face", "look": "cat", "seconds": 0.7, "fx": "sparkle"},
    {"do": "eat"},
    {"do": "say", "text": "BURP", "seconds": 0.8},
    {"do": "exit", "style": "speck"}
  ]
}
```

He keeps his place and his form from beat to beat, so beats can go in any order. If a beat needs something, such as an eraser for `erase`, he turns into it by himself.

**Need something that does not exist?** Make it. A story can define its own props from simple shapes and mix its own faces from eyes and mouths; `references/storyboard.md` shows how. If someone wants a taco, draw a taco.

## Judgement calls worth making

- **Length.** Five to eight seconds suits most uses. Past ten, say so: on short videos, people leave the moment it feels finished. Offer a tighter cut.
- **Sameness.** Two people's tags should not look like siblings. Vary the ending, the slant, the marker width, the colours and what he turns into. The swoosh underline is off; turn it on only if they ask for one.
- **Pace.** Writing should be brisk, 1.5 to 2 seconds. Spend the time on pauses and reactions; that is where the character is.
- **Legibility.** Up to about 9 letters on a line. Longer names with a space split in two by themselves.
- **Honesty about files.** An ordinary MP4 cannot be transparent. Give them the transparent MOV first, and the green-screen MP4 if their editor refuses it. See `references/delivery.md`.
- **Your opinion.** If a request will hurt the result, say so in a sentence and offer the better option.

## Reference files

- `references/storyboard.md`: every beat, place, face, prop, effect and setting. Needed for any story.
- `references/signature.md`: recording tips, photos, picking a take, fixing order and grouping.
- `references/style-references.md`: matching the look of a clip or image; reading clips on social sites.
- `references/animation-notes.md`: why the motion works. Read it before changing timing or adding a move.
- `references/delivery.md`: file types, editors, scaling, colours, checking the result.
- `examples/`: five stories with nothing in common but the dot.

The scripts install what they need the first time they run (numpy, OpenCV, and ffmpeg if there is none). They need Python 3.9 or newer.
