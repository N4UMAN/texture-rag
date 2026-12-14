# tracker — the progress board

A small notebook for *what is being built and in what order*. It lives beside
the project, not inside it: **stdlib only, no virtualenv, no install, nothing
from `backend/`**. It has to keep working on a day when the app does not.

Two front doors onto one SQLite file, so the browser and the agent are never
looking at different boards:

| | |
|---|---|
| The GUI | `python tracker/serve.py` → http://127.0.0.1:8765 |
| The CLI | `python tracker/track.py board` |

The page polls every five seconds, so a task struck off on the command line
appears in the browser without a reload — and the reverse.

---

## The model

**Feature cards, in sequence, each holding tasks, in sequence.** Nothing else.
A feature is a named piece of work; a task is a thing you do. Both carry a
position, and position *is* the plan — the top card is what comes next.

| Feature status | Means |
|---|---|
| `planned` | not started |
| `active` | being worked on now |
| `blocked` | waiting on something outside the card |
| `done` | finished |
| `parked` | deliberately set aside — a choice, not a wall |

| Task status | Means |
|---|---|
| `todo` · `doing` · `blocked` · `done` | `done` renders struck through |

A card does **not** flip to `done` on its own when its last task is struck off.
Finishing the tasks and calling the feature finished are two different claims,
and this project has been bitten by state that changed itself.

---

## The GUI

Everything is in place on the page — click a title to rename it, tab out to
save.

- **checkbox** — strike a task off
- **the `todo` chip** — click to cycle `todo → doing → blocked`
- **drag the `≡` handle** — reorder tasks inside a card, drag a task *onto
  another card* to move it, drag a card to resequence the plan
- **↑ ↓** — the same reorder without the mouse gymnastics. These always work;
  drag is switched off while a filter is on, because reordering a list you can
  only half see is how rows end up somewhere nobody chose
- **Export** — writes `board.md` and `board.json` next to the database

Collapse state, the theme and "hide done" are remembered per browser. The board
itself is not: it is in SQLite.

---

## The CLI

Every verb that names a feature or a task takes an **id or a unique title
substring**. An ambiguous substring is refused and lists what it matched.

```bash
python tracker/track.py board                 # the whole board
python tracker/track.py board --open-only     # hide what is finished

python tracker/track.py add "Storyboard pass" --status active
python tracker/track.py task storyboard "Register the STORYBOARD runner"
python tracker/track.py task 11 "one" "two" "three"      # several at once

python tracker/track.py done 70 71            # strike off
python tracker/track.py doing "register the storyboard"
python tracker/track.py block 62 && python tracker/track.py note task 62 "why"

python tracker/track.py status "image provider" active
python tracker/track.py move 43 "phase machine"          # task -> other card
python tracker/track.py order-tasks storyboard 71 70 72  # resequence
python tracker/track.py order-features 9 10 6            # partial is fine

python tracker/track.py log -n 20             # what changed, and who changed it
python tracker/track.py export                # board.md + board.json
```

`import` bulk-loads a JSON file shaped like `seed.json` — a list of features,
each with `status`, `notes` and its `tasks`. That is how a chat full of
half-captured ideas becomes rows in one go:

```bash
python tracker/track.py import tracker/seed.json --replace --yes
```

---

## What is on disk

| File | |
|---|---|
| `tracker.db` | the board. **Untracked** — a binary in git is a merge conflict waiting to happen |
| `board.md` / `board.json` | the readable copies, written by `export`, safe to commit |
| `seed.json` | the board as it stood on 2026-09-26, read off `docs/STATE.md` and the devlogs |
| `store.py` | schema and every query — the GUI and the CLI both go through it |
| `serve.py` | loopback-only HTTP server, port 8765 |
| `track.py` | the command line |
| `render.py` | board → markdown, board → console |
| `index.html` | the page. One file, no CDN, works offline |

**Run `export` before you finish for the day.** The database is the source of
truth, but `board.md` is what survives into a session that has no history — the
same argument as `docs/STATE.md`, applied to the plan instead of the state.

No authentication, bound to `127.0.0.1`. It is a notebook, not a service.
