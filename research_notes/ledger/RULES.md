# Reference ledger rules

One JSON object per line in `<topic>.jsonl`. A reference counts only if it was opened and read, or the photo was downloaded and looked at.
A search-result snippet does not count. Never guess a number: leave `dims` empty if the source gives none.

Fields:
- `id`: topic prefix + number, e.g. `weld-001`
- `url`: the exact page or image opened
- `kind`: datasheet | manual | standard | paper | deployment | photo | video-page | technique | asset
- `opened`: `text` (page or PDF read) or `image` (picture viewed)
- `title`
- `observed`: concrete facts seen in this source (one to three sentences, in your own words)
- `dims`: object of measured values with units, only as stated by the source
- `conclusion`: what we must model, light, animate or frame because of it
- `confidence`: high | medium | low

Do not commit downloaded pictures or copied text. Notes only.
Do not copy a manufacturer's trade dress or logo: learn the engineering, design our own machine.
