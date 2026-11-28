# Agent mode: make the reference images (Codex, built-in image generation)

Work in `E:\Tikshuv Games\packet-squadron\art`.

1. Use your `imagegen` skill in its **built-in** mode only. Never use the API-key CLI fallback.
2. Read `refs\jobs.json`. Do ONLY the wave the user asked for (default: wave 1, 11 images).
3. One image call per job, landscape 4:3, using the job's `prompt` as written. Skip jobs whose `refs\<job id>.png`
   already exists. `refs\plane_fighter.png` is the style standard: if it exists, load it with `view_image` and attach
   it to every call as a style reference only (say so: "match the rendering style, background and lighting, not the
   object"); if it does not exist, make it first. After the FIRST image you generate, show it and wait for the user's
   approval before making the others.
4. Copy each result to `refs\<job id>.png`. Never overwrite: use `<job id>-v2.png`, and keep `<job id>.png` for the
   approved one.
5. Look at every image. Redo it once if it contains text, crops the object, or the views clearly show different
   designs. Do not redo more than once; list the weak ones instead.
6. At most 3 images in progress at the same time. At the first error or usage-limit message, stop and report.
   Do not retry in a loop.
7. After the wave, run `python gpt-kit\refs.py` (refreshes `refs\index.html`) and wait for the user's approval
   before building any model. Do not edit anything inside `gpt-kit\`.
