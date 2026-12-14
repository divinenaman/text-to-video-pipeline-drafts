# text-to-video-pipeline-dataset

Frozen drafts and references from the text-to-video pipeline, kept as the
raw material for an eval.

- `refs/`: style references: `style/` (images used on drafts), `pins/`
  (individual Pinterest images that set the quality bar), and the
  pipeline's style packs (`style_packs/`). `refs.json` lists them.
- `drafts/<slug>/`: `inspect.json` (the pipeline inspector's view of the
  draft, with asset URLs rewritten to local files), `assets/` (grids,
  frames, clips, cast sheets), `request.json` when known (the `POST /draft`
  body), and `notes.md` for verdicts and defects.
- `index.json`: one entry per draft with its tags (`img-gen` or
  `lottie-gen`), used by `index.html`. `python snapshot.py --reindex`
  rebuilds it and `refs.json` from local files.

## View

```
python -m http.server 8800
```

Open http://localhost:8800/ and click a draft. `viewer.html` is the
pipeline's `static/inspect.html` reading local files instead of the API.

## Add a draft

With the pipeline API running on :5000:

```
python snapshot.py <idea_id> <version> <slug>
```
