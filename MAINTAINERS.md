# Maintainers

All plugin repos live under [`Digital-Frontier-LDA`](https://github.com/Digital-Frontier-LDA).

## Archives

Archives follow Daintree's spec: PKZIP, `plugin.json` as entry 0, lexicographic order, DOS-epoch timestamps.

## Flynn Code

**Flynn Code** is the reference integration: Digital Frontier's own branded Pi fork, whose default inference backend is Digital Frontier's own model gateway. It is the template for routing any agent here through that gateway. Until its plugin has a release, it is listed in the README but not in `catalog.json`.

## Regenerate the README

`README.md`, `art/` and `agents/` are generated from each plugin's `plugin.json` and brand icon by `harness2-factory` via `tools/gen_readme.py` (with `tools/build_fleet.py` and `tools/dntr_pack.py`). Never edit `README.md` by hand: edit the template in `tools/gen_readme.py`, then regenerate:

```sh
python3 tools/gen_readme.py                  # README, art and tiles
python3 tools/gen_readme.py --readme         # README and art, without the 160px tiles
python3 tools/gen_readme.py --catalog PATH   # versions and URLs from another catalog.json
```

The generator reads the plugin repos from `~/code`. This file is written by hand, and the README does not link to it.

## Test

```sh
python3 -m unittest tools/test_gen_readme.py
```
