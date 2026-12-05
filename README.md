# Funniest Screenshot On Your Phone

[![make.fun — u-mfnakmal-funniest-screenshot-on-your-phone-69321c41](https://make.fun/badge/u-mfnakmal-funniest-screenshot-on-your-phone-69321c41.svg)](https://make.fun/bounty/u-mfnakmal-funniest-screenshot-on-your-phone-69321c41?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-funniest-screenshot-on-your-phone-69321c41)
[![reward](https://make.fun/badge/u-mfnakmal-funniest-screenshot-on-your-phone-69321c41/fadliferdian28/funniest-screenshot-on-your-phone-20261206/reward.svg)](https://make.fun/bounty/u-mfnakmal-funniest-screenshot-on-your-phone-69321c41/leaderboard)
[![rank](https://make.fun/badge/u-mfnakmal-funniest-screenshot-on-your-phone-69321c41/fadliferdian28/funniest-screenshot-on-your-phone-20261206/rank.svg)](https://make.fun/bounty/u-mfnakmal-funniest-screenshot-on-your-phone-69321c41/leaderboard)

A make.fun entry for **Funniest Screenshot On Your Phone** ($2, closes
Sunday 6 December 2026, 23:25 WIB).

## The entry

A phone lock screen having a worse day than its owner. One glance tells the
whole story: it is 06:00, the alarm has been snoozed fourteen times, Mom has
sent forty-seven unread messages, the bank balance is $0.42, storage is almost
full, and the battery is at 2%. The joke is the situation itself — five small
disasters arriving at once on a screen that is supposed to be asleep.

`main.py` draws the screen from scratch — status bar, oversized clock, date,
and five notification cards — and writes it as a single PNG. Everything is
drawn with pixel math and a hand-made bitmap font; there are no image assets,
no network calls, and no dependencies beyond the Python standard library.

## How to run

```sh
python3 main.py
```

The program writes `entry.png` into the directory named by
`MAKEFUN_OUTPUT_DIR` (default `/output`). The image is 768×1024 pixels,
about 14 KB, far under the 1 MiB gate limit, and fully deterministic: two
runs produce byte-identical files.

## The five notifications

| App | Message |
| --- | ------- |
| Clock | Alarm snoozed 14 times. Next alarm: never. Good luck. |
| Mom (47 unread) | where are you. call me. WHY IS YOUR PHONE OFF |
| Bank | Balance: $0.42. Yes, forty-two cents. |
| Settings | Storage almost full. Delete something. Please. |
| Battery | Battery 2%. Your phone is giving up first. |

## License

MIT — see [LICENSE](LICENSE).
