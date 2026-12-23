# Files and delivery

| output | file | for |
|---|---|---|
| `transparent` | ProRes 4444 `.mov` | Premiere, After Effects, Final Cut, Resolve. Try this first |
| `screen` | H.264 `.mp4` on green (or magenta) | editors that refuse the MOV; key out the background |
| `webm` | VP9 with transparency | browser sources, OBS, web pages |
| `gif` | small, transparent, loops | placing on a dark page or chat. White lettering disappears on a white one |
| `preview` | the same GIF on a dark background | README files, showing someone the result |
| `black` | `.mp4` on black | previews. Do not use Screen blending: the grey shadow goes see-through |

Set them with `"outputs"` in the story or `--outputs screen,webm`.

**An ordinary MP4 cannot be transparent.** If someone asks for a transparent MP4, say so and give them the green-screen file. Suggest turning spill suppression off, since it can tint the shadow.

**CapCut and phone editors.** Go straight to the green-screen MP4. Add it as an overlay, then use the editor's chroma key (in CapCut, under Cutout or Remove background) and pick the green. Raise the strength only until the green is gone.

**Size.** 1920 x 1080 at 60 fps, with every pixel exactly 8 x 8. `"cell": 16` gives 4K. For a vertical video, lay the transparent or keyed file over it and scale; about the full width of the picture keeps the name readable. When scaling, nearest neighbour keeps the edges crisp.

**Checking.** `render` decodes each MP4 and MOV and compares every drawing with the original. "Every drawing matches" is the line to look for. Trust it over a screenshot, but still watch one render before handing it over.

**Placement.** Lay the tag over the last shot instead of cutting to black, and start it a second or two before the shot ends.
