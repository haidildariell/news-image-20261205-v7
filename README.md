# Saturday 5 December 2026 — The World in One Day

One image summing up 5 December 2026 world news: Gambia election, Ukraine power
cuts, Fort Hood execution, SpiceJet halt, Doha Forum, Sydney heatwave, KZN storms,
Bolivia strike, Venezuela rally, Rome Atreju, UEFA deciders — plus a world map with
numbered pins, a UTC timeline, 16 more stories and a date-check strip.

Entry for the make.fun bounty:

[Sum up 5 December's world news in one image](https://make.fun/bounty/news-image-20261205)

[![make.fun](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/haidildariell/news-image-20261205-v7/rank.svg)](https://make.fun/bounty/news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/haidildariell/news-image-20261205-v7/reward.svg)](https://make.fun/bounty/news-image-20261205)

## How it renders

`main.py` is pure Python 3.13 stdlib — no PIL, no font files, no network, no file
reads. It draws a hand-built single-stroke proportional vector font at 2x
supersample, box-downsamples to 1024x1024, and writes the PNG with its own
zlib/struct writer. Deterministic: two runs produce byte-identical output.

```sh
MAKEFUN_OUTPUT_DIR=/output python3 main.py
```
