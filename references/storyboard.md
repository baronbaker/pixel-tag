# Storyboard reference

- [The file](#the-file) · [Beats](#beats) · [Places](#places) · [Faces](#faces) · [Props](#props) · [Effects](#effects) · [Lettering and colour](#lettering-and-colour) · [Making your own](#making-your-own) · [Story ideas](#story-ideas)

`python scripts/pixel_tag.py menu --out out/` draws every face, prop and effect as pictures.

## The file

```json
{
  "name": "Nova",
  "pace": 1.0,
  "seed": 1,
  "palettes": {"blue": {"shadow": "#0450F8"}},
  "outputs": ["screen", "transparent"],
  "story": [ ... ]
}
```

Only `story` is required. `pace` speeds up everything (1.2 is 20% quicker) and any beat can have its own. `seed` changes the wobble. `about` and a beat's `note` are for people and are ignored. Unknown words are errors, so a typo never passes silently.

## Beats

Any beat can also take `fx` (one effect or a list) and `pace`. `size` is a multiple: 1.0 is a face 30 cells across or a prop about as big, 1.4 is a good size for a closing shot, and past 1.8 he crowds the name.

Whatever is on screen after the last beat stays there. To end on a clean plate, finish with `exit` and something that removes the name. To end on a held picture, as most outros should, finish with `idle` for a second or more.

| do | what happens | settings |
|---|---|---|
| `enter` | he arrives | `style`: speck (a slow speck that pops), pop, drop, dash · `at` · `as`: dot, face or a prop |
| `exit` | he leaves | `style`: speck, pop (puff of dust), drop, dash |
| `move` | goes somewhere | `to` · `style`: hop, arc (dips, leaps at the camera, dives), dash (smear), around (round the outside of the name), float · `seconds` for float |
| `write` | writes the name | `seconds` · `with`: dot, pencil, brush or any prop |
| `title` | the name pops in letter by letter, without him | |
| `face` | an expression | `look` · `seconds` · `at` and `style` to travel first · `shake` 0 to 3 · `tint` a palette colour · `gaze` left, right, ahead, name · `size` |
| `become` | turns into a prop, or back into `dot` | `prop` · `face` to keep an expression on it · `seconds` · `tint` · `at` · `size` |
| `say` | words over his head | `text` · `seconds` |
| `laugh` | bounces and laughs, words popping round him | `word` (default HA) · `seconds` |
| `idle`, `wait` | stays as he is: breathing, or simply holding | `seconds` · `shake` for idle |
| `erase` | swipes the name away | `strokes` 1 to 3. Three reads best: a streak, most of it, the rest |
| `eat` | chomps through it | |
| `explode` | flashes, swells, blows the letters apart. He is gone afterwards; bring him back with `enter` | `seconds` of fuse |
| `stomp` | leaps and lands on it; the letters bounce and fall | |
| `twirl` | the name spins into a speck | |
| `paint` | brushes the name another colour; it stays | `color`, a palette name |
| `shake_name` | the letters tremble | `seconds` |

`erase`, `explode` and `paint` use whatever prop he already is. Erasing as a ghost or painting as a flame is allowed, and often funnier. As a dot or a face he turns into the obvious tool first.

## Places

`center` `right` `left` `above` `below` (relative to the name) `name` (its middle) `start` and `end` (of the writing) `top-left` `top-right` `bottom-left` `bottom-right`, or `[x, y]` on a grid 240 wide and 135 high.

The name moves over to make room for any of right, left, above or below that the story uses.

## Faces

neutral happy joy laugh smug wink silly cat love starstruck cool blush · surprised shocked nervous suspicious · sad crying tired asleep dizzy dead · annoyed glare rage roar furious seething scream evil

Or mix your own: `"look": "heart+teeth"`, `"look": "wide+cat+tears"`.

- eyes: dot arc shut lid wink heart star shades wide squint sad half sleep spiral cross sharp round
- mouths: flat smile grin smirk tongue cat o gasp wavy frown teeth fangs none
- extras: tears blush

One face is a single joke. Two or three that build, such as glare, then rage, then rage tinted red, are a performance.

## Props

- tools: eraser pencil brush bucket hammer magnet key cursor
- trouble: bomb bolt flame skull ghost cross
- prizes: heart star gem crown trophy coin gift check
- media: play bell bubble camera gamepad note
- odds and ends: rocket bulb mug

Most look good with a `face`. Tools lean towards the name and mirror themselves when they turn round.

## Effects

anger (the manga vein, 💢) sweat hearts stars sparkle notes zzz exclaim question steam confetti idea storm, plus words: `say:NOPE` over his head, `chant:DING` popping up all round. Words use a tiny capital font with digits and basic punctuation. An effect that continues into the next beat carries on instead of starting again.

## Lettering and colour

```json
"lettering": {"strokes_file": "strokes.json", "slant": 0.27, "tracking": 4.5, "nib": [8.4, 5.4], "underline": false, "max_height": 84}
"palette": {"ink": "#FFFFFF", "shadow": "#808080", "accent": "#E81C26", "gold": "#FFC21E", "cool": "#2F8CFF", "face": "#141416"}
```

The alphabet covers A to Z, a to z, digits and `- _ . , ' ! ? + & / #`. A line break in `name` (`\n`) splits it. For other scripts, trace it: `references/signature.md`.

`ink` is the white of the lettering and `face` is the dark colour for eyes, lines and bands. Do not mix them up when drawing props.

Names stand alone. `"underline": true` adds a swoosh that grows out of the last letter; use it only when they ask for one, or every tag starts to look the same. Check that it does not turn the last letter into another one. A traced signature keeps whatever underline the person drew.

To give a typed name its own hand, change `slant` (0 is upright, 0.35 leans hard), `nib` (thick and thin width of the marker) and `tracking` (space between letters).

`palettes` renders extra versions without redrawing anything. Keep all palette colours different from one another, or a recolour cannot tell them apart. If the tag itself is green, the key background switches to magenta.

## Making your own

**A prop** is a list of shapes, painted in order, about 28 units across, with y pointing down:

```json
"props": {
  "taco": [
    ["gold", "p", [[-15, 6], [-12, -5], [-5, -11], [5, -11], [12, -5], [15, 6]]],
    ["accent", "c", -6, -9, 4, 3],
    ["ink", "l", [[-10, 2], [-4, -3], [3, -4]], 1.6]
  ]
}
```

`p` polygon · `c` ellipse: cx, cy, rx, ry · `r` rounded box: x0, y0, x1, y1, radius · `l` line: points, width. The first word is a palette colour. Then `{"do": "become", "prop": "taco"}`. Aim for a silhouette that reads in one glance: one big shape, two or three details, nothing thinner than 1.5. Check it with `--still`.

**A named face:** `"faces": {"villain": ["sharp", "smirk"]}`.

**A new move** means a `b_` method in `scripts/pixeltag/story.py`: add drawings with `self.add(frames, layers)`, and list its settings in `BEATS`. Read `animation-notes.md` first.

## Story ideas

Starting points, not a menu. Take what you know of the person and bend one.

- A photographer: he writes it, becomes a camera, flashes, and the name is left painted gold.
- A sleepy musician: notes, a yawn, zzz, and the name twirls away like a dream.
- A gamer handle: `title`, he dashes in, `stomp`, trophy, `laugh` with `GG`.
- A bakery: a custom croissant prop, `eat`, blush.
- Shy: he writes it, notices the camera, sweats, blushes, exits as a ghost.
- Proud: becomes a crown, settles `above` the name, stays.
