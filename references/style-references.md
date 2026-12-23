# Matching a style reference

Someone shows you a clip and says "like this". Measure it before drawing, because the eye is a poor judge of holds and grid sizes.

```bash
python scripts/analyze_reference.py clip.mp4 --start 12 --end 15 --crop 480,1100,520,360 --out out/
```

It prints how long drawings are held, the size of one pixel and the main colours, and writes a timestamped sheet. Crop to the animated part; a moving background hides the holds.

Then write down, in plain words: how it arrives, how it moves between drawings, what it does while it waits, how it leaves, and which small thing gives it charm. That last one is easy to miss. In the clip that started this project it was that each new stroke overshot and snapped back.

| In the reference | Here |
|---|---|
| pixel size as a share of frame width | fixed at 240 cells across; scale the tag in the edit to match |
| hold length | `pace` (1.0 is roughly 12 to 15 drawings a second) |
| stroke weight | `lettering.nib` |
| wobble | `wiggle`, 0 to about 1.6 |
| colours | `palette` |
| how it leaves | `twirl`, `erase`, `exit`, or a new move |

Take the look and the motion. Do not copy the mark itself: another artist's tag, logo or character is theirs. Say what you matched and what you made new.

## Clips on social sites

If you have a browser tool, open the page. Many posts play without signing in; if one asks for a sign-in, ask the person for the file instead. Step through the video by setting `video.currentTime`, draw frames to a canvas laid over the page as a contact sheet, and screenshot that. Look at the end of the video first when they mention an outro. Do not download other people's videos to pass on.

## A still image

Read the outline, shadow direction, palette and proportions from it, then proof one still next to it before animating anything.
