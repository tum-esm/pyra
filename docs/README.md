# Pyra documentation

Run these commands from `docs/` with Bun and Node.js 22.12 or later:

```sh
bun install --frozen-lockfile
bun run dev
bun run build
bun run preview
```

Open `/pyra/` on the local server. The static build is written to `dist/`
and is configured to be served under `/pyra/`.

Edit pages in `src/content/docs/` and put public images in `public/`.
Run `python scripts/sync_schemas.py` from the repository root to regenerate
the Known Exceptions page after changing Pyra's exception catalog.
