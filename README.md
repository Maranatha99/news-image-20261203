# The World Today — 3 December 2026

[![make.fun · news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/Maranatha99/news-image-20261203/rank.svg)](https://make.fun/bounty/news-image-20261203/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/Maranatha99/news-image-20261203/reward.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)

One-page newspaper that sums up Thursday 3 December 2026's world news in a
single image. Built for the make.fun competition
[news-image-20261203](https://make.fun/c/news-image-20261203)
(referral: `s11m3687`).

## The day's stories

- **Warren Buffett dies at 96** — Berkshire Hathaway announces the Oracle of
  Omaha passed away peacefully; tributes pour in worldwide.
- **Michael Caine dies at 93** — two-time Oscar winner, star of *Alfie* and
  *The Dark Knight*, dies at home in London.
- **Kim Jong Un in Beijing** — first state visit by a North Korean leader
  since 1982; talks with Xi Jinping.
- **India votes on a bigger Parliament** — Rajya Sabha decides on the
  delimitation package; Lok Sabha would grow to 850 seats, a third reserved
  for women.
- **Congress forces Epstein files open** — House 419–4, Senate unanimous;
  bill goes to Trump to sign.
- **UN: Israel war crimes in Lebanon** — UN rights report finds reasonable
  grounds; crimes against humanity also cited.
- **224 dead as migrant boat sinks** — Senegal boat capsizes off Mauritania;
  171 of 395 aboard survive.
- **Oil tops $96** — two more tankers struck in the Strait of Hormuz; Brent
  jumps.

Every story was checked against reputable reporting (Reuters, AP, BBC, CNN,
WSJ, OHCHR) before being drawn.

## How it works

`main.py` is pure Python 3 standard library — no Pillow, no numpy, no
network. It draws the newspaper with its own tiny raster canvas and 5x7
bitmap font, encodes the PNG by hand (`zlib` + `struct`), and writes
`entry.png` (1024x1024). The output is deterministic: two runs produce
byte-identical files.

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

## License

MIT — see [LICENSE](LICENSE).
