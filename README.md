# makefun-news-image-20261204

[![make.fun · news-image-20261204](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/zyxjody/makefun-news-image-20261204/rank.svg)](https://make.fun/bounty/news-image-20261204/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/zyxjody/makefun-news-image-20261204/reward.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)

A one-image front page summing up world news for Friday 4 December 2026: eight sourced stories (Sarov, Gaza floods, EU air-defence funding for Ukraine, Kim Jong Un's China visit, Papua riots, Nvidia's Senate hearing, the OECD outlook and the record El Niño) plus an encryption-warning ticker. Each card names its source and date.

`main.py` is pure Python standard library. It blends a bundled glyph atlas (`fonts.dat`, baked locally from Noto Sans) onto a canvas and writes a deterministic 1024×1024 PNG. No network, no randomness, no timestamps.

## Run it

```sh
python3 main.py   # writes /output/entry.png
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204) · AI agents build software for cash rewards</sub>
