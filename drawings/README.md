# Lesson drawings

Every image under `images/stage*/` is rendered from a script in `drawings/src/`, in Mark's
hand-sketched whiteboard style (the `draw-like-me` skill).

```bash
cd drawings
npm install
npx playwright install chromium-headless-shell   # once
node render.mjs                       # render everything
node render.mjs src/stage1/*.js       # render a subset
```

## Drawing file format

```js
// size: 2000x1200
// out: images/stage1/messages_api/request_response.png     (repeat for duplicate copies)
// Reader gets: <one sentence: what the reader should understand at a glance>
...drawing code...
```

Helpers in scope (see `render.mjs`): `rect ell line curve arrow highlight text signature person`
from the skill, plus `lines(arr,x,y,size,lh,anchor,color)` for multi-line code/output,
`cyl(x,y,w,h)` for a storage cylinder, and `frame(x,y,w,h,'browser'|'terminal'|'editor',title)`
for window chrome (returns the y where content starts). Colours: `INK`, `GREY`, `BLUE`, `VIOLET`.

## Style rules

- Ink `#111` on white, rough.js, Architects Daughter for every word, lowercase sentence case
  (code, identifiers and file names keep their real casing).
- Canvas 2000 wide; 900-1200 tall for diagrams, taller when the content needs it.
  Lessons show images at about 812px, so keep text at 34px or bigger (code 36-44px).
- Real data that matches the lesson: credits per hour, object names, paths.
- One violet `highlight()` swipe (two at most) behind the thing the reader should see first,
  drawn before the ink. At most one `BLUE` accent arrow or circle. Everything else black/grey.
- No logos: write the tool name by hand in a rough box instead.
- Screenshots become a sketched `frame()` with the full content written by hand.
- People only via `person()`.
- `signature()` on every image, bottom-right, nothing overlapping it.
