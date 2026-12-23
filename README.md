# pixel-tag

A small pixel dot who writes your name, has opinions about it, and turns into things.

![He signs a name, hates it, turns into an eraser and wipes it out](docs/angry-eraser.gif)

Use it for a video tag, an intro or outro, a stream sticker or a mascot. You write a short story as a list of beats; pixel-tag draws it, checks it and exports transparent video, green screen, WebM or GIF.

It is a [Claude](https://claude.ai) skill, so you can simply describe what you want. The scripts also work on their own.

## The easiest way: use your own signature

Record your screen while you sign your name in any drawing app (white on black or black on white). Then:

```bash
python scripts/trace_handwriting.py signature.mp4 --out strokes.json
python scripts/pixel_tag.py render examples/angry-eraser.json --strokes strokes.json --out out/
```

The dot redraws your real strokes, in your order and at your rhythm. A photo works too, though you may have to correct the stroke order. More in [references/signature.md](references/signature.md).

## Or just type a name

```bash
python scripts/pixel_tag.py render examples/love-letter.json --name Priya --out out/
```

![A pencil writes a name, he falls in love with it and paints it red](docs/love-letter.gif)

## Install

You need Python 3.9 or newer. Everything else, ffmpeg included, installs itself the first time you run it.

```bash
git clone https://github.com/baronbaker/pixel-tag
cd pixel-tag
```

**As a Claude skill:** [download pixel-tag.skill](https://github.com/baronbaker/pixel-tag/raw/main/pixel-tag.skill) and add it where you manage your skills. For Claude Code, clone this repo into `~/.claude/skills/pixel-tag` instead. Then ask for something like *"make a pixel tag of my name where the dot turns into a ghost"*.

## Tell your own story

```json
{
  "name": "Otto",
  "story": [
    {"do": "enter", "style": "drop", "at": "start"},
    {"do": "write"},
    {"do": "move", "to": "right", "style": "around"},
    {"do": "face", "look": "cat", "fx": "sparkle"},
    {"do": "eat"},
    {"do": "say", "text": "BURP"},
    {"do": "exit"}
  ]
}
```

`python scripts/pixel_tag.py proof story.json --out out/` makes a contact sheet in a few seconds, so you can see the whole thing before rendering.

He has 30 faces, plus any mix of eyes and mouths:

![All the faces](docs/menu_faces.png)

31 things to turn into, and you can define your own from a few shapes:

![All the props](docs/menu_props.png)

And symbols that float around him:

![All the effects](docs/menu_effects.png)

Everything is listed in [references/storyboard.md](references/storyboard.md). For why it moves the way it does, see [references/animation-notes.md](references/animation-notes.md).

## Examples

| story | what happens |
|---|---|
| [angry-eraser](examples/angry-eraser.json) | signs it, hates it, erases it, laughs. The cartoon this grew out of |
| [love-letter](examples/love-letter.json) | a pencil writes it, he falls for it and paints it red |
| [bomb-prank](examples/bomb-prank.json) | a bomb with a plan |
| [snack-time](examples/snack-time.json) | eats it, burps, sleeps |
| [bell-sticker](examples/bell-sticker.json) | no name, just a reaction for a stream |

## Please

Trace your own handwriting, not someone else's signature.

MIT licensed. Made by Baron Baker.
