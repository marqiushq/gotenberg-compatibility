# Gotenberg 9 breakage tracker: the data

Which self-hosted apps work on Gotenberg 9, which setting to keep if one does not, and the evidence for each. The page is [marqius.com/gotenberg/gotenberg-9-status](https://marqius.com/gotenberg/gotenberg-9-status/). This folder holds the same facts as data, together with every answer the servers gave.

## What is here

| File | What it holds |
|---|---|
| [`data.json`](data.json) | Every app: the Gotenberg version it ships with, its status on Gotenberg 9 and on Marqius Kern, the setting to keep, the evidence, and each replayed request with every server's answer |
| [`replay/replay.py`](replay/replay.py) | The replay: each app's own Gotenberg request, copied from the source file it names |
| [`replay/results.json`](replay/results.json) | Every answer, as recorded |
| `replay/*.pdf`, `replay/*.png`, `replay/*.txt` | Each PDF or picture a server made, and each refusal in the server's own words |
| [`replay/versions.txt`](replay/versions.txt) | The three servers' versions and image digests |

## How a status is decided

- **Works:** every request we found in the app's code was answered with the file it asks for.
- **Broken:** at least one request the app sends is refused, by default or with a setting its users can choose.
- **Not verified:** not shown either way yet. It is never filled in by guessing.

A status changes only on evidence: a new replay, or the maintainers' own words. Every change is dated in `changes`. A replay shows that a request is accepted and returns the file it asks for: a PDF, or a picture for a screenshot. It does not compare how the pages look, and it is not the app's full test suite.

## Run it yourself

Start the three servers:

```bash
docker run -d --name g8 -p 3008:3000 gotenberg/gotenberg:8.40.0
docker run -d --name g9 -p 3009:3000 gotenberg/gotenberg:9.11.1
docker run -d --name kern -p 3010:3000 marqius/kern:latest
```

Then, from this folder, with Python 3 and curl:

```bash
python3 replay/replay.py out
```

The script waits for all three servers, then writes each answer to `out/`: a PDF or a picture, or the refusal as text, along with `out/results.json`.

## Using the data

`data.json` is under this repository's licence. Text fields use Markdown for code. File paths are relative to `data.json`.

| Field | What it holds |
|---|---|
| `checked` | The day the tracker was last checked |
| `servers` | The three servers and their versions |
| `apps[].gotenberg9`, `apps[].marqiusKern` | `status` (`works`, `broken` or `unverified`) and a one-line `summary` |
| `apps[].safeSetting` | What to set if the app does not work on Gotenberg 9 |
| `apps[].evidence` | Each source, with its link |
| `apps[].requests[]` | Each replayed request: `route`, `fields`, its `source` in the app's code, the file it asks for (`output`: `pdf` or `png`), and `answers`, which gives each server's `status`, whether it `made` that file, the `file`, and its words (`said`) where it refused |
| `changes` | What changed on the tracker, newest first |
