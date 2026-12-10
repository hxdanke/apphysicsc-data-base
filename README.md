# AP Physics C: Mechanics — Question Bank

A local web app for browsing, assembling and exporting AP Physics C: Mechanics
questions. Every question is stored as **LaTeX** (with its figures kept as real image
files), so a practice set can be exported as a `.tex` file or compiled straight to PDF.

> **Status: v0.1 — first draft.** The bank is seeded with all **369 questions** of
> *Exercise Book 3 – Topic Questions 2026-2027* (7 units / 41 topics, 184 figures).
> The deterministic PDF→LaTeX converter is good but not perfect; see
> [Known limitations](#known-limitations).

---

## Quick start

```bash
pip install -r requirements.txt
python serve.py            # this computer + everything on the same network
# or: ./run.sh   /   run.bat
```

On a machine with more than one Python, install into a virtual environment
(`python -m venv .venv` then `.venv\Scripts\pip install -r requirements.txt`) —
`run.bat` uses `.venv` when it exists, otherwise the first Python it finds that
can import `uvicorn` and `fastapi`, so a shortcut never starts the wrong one.
Set `QB_PYTHON` to force a particular interpreter.

`serve.py` prints both addresses it will answer on:

```
AP Physics C: Mechanics question bank

  This computer     http://127.0.0.1:8765
  Other devices     http://192.168.1.23:8765
                    (same Wi-Fi or network cable; share that address)
  Opening           http://127.0.0.1:8765

  Sign-in is required; the owner and administrators manage accounts under Users.
```

The first address opens here by itself once the server is listening; type the
second one on a phone, tablet or another PC. Keep the console window open —
closing it stops the server.

### Serving the class (LAN install)

The server listens on **every interface** by default, so a teacher's laptop or a
small school server can serve the whole class over the local network. Nothing
else is needed for a plain HTTP install: the app uses relative URLs only, so the
same build works on `127.0.0.1`, on a LAN IP and behind a reverse proxy.

| flag / env | default | meaning |
|---|---|---|
| `--host` / `HOST` | `0.0.0.0` | every interface; `127.0.0.1` keeps it private to this machine |
| `--port` / `PORT` | `8765` | port to listen on |
| `--reload` / `RELOAD=1` | off | restart on a source edit — development only |
| `--open` / `--no-open` / `OPEN_BROWSER` | on | open the page on the serving machine once the server answers |

Starting the server opens the page on that machine as soon as it answers, so the
usual start is a double-click and nothing to type. The browser is only launched
after the port accepts a connection — a fixed delay opens the window before
uvicorn has finished importing, and "can't reach this page" reads as a broken
app. A headless server or a service unit turns it off:

```bash
python serve.py --no-open              # serve only
OPEN_BROWSER=0 python serve.py         # the same, for a unit file
python serve.py --port 8080            # a different port
python serve.py --host 127.0.0.1       # no network access at all
```

`--host <one LAN address>` opens that address rather than `127.0.0.1`, because a
server bound to one address is not reachable on loopback.

**Firewall.** The first start on Windows pops up a Defender prompt; allow it for
**Private** networks only. If it was dismissed, add the rule by hand from an
administrator prompt (change the port if you changed it):

```bat
netsh advfirewall firewall add rule name="AP Question Bank" dir=in action=allow ^
  protocol=TCP localport=8765 profile=private
```

On a Linux server, `ufw allow from 192.168.0.0/16 to any port 8765 proto tcp` is
the equivalent. Only open the port on a trusted network: the app speaks plain
HTTP, so passwords cross the LAN unencrypted. If that matters, put it behind an
HTTPS reverse proxy and set `QB_SECURE_COOKIES=1` so the session cookie is only
sent over TLS.

**Run it as a service.** Keep the process in the foreground of whatever
supervises it — uvicorn must run as **one** process, because the bank is a JSON
file written under an in-process lock (a second worker would overwrite the
first one's edits). A minimal systemd unit:

```ini
[Unit]
Description=AP Physics question bank
After=network-online.target

[Service]
WorkingDirectory=/srv/ap-question-bank
ExecStart=/srv/ap-question-bank/.venv/bin/python serve.py
Environment=PORT=8765
Environment=OPEN_BROWSER=0
Restart=always
User=apqb

[Install]
WantedBy=multi-user.target
```

Behind a reverse proxy, either point it at `127.0.0.1:8765` (run `serve.py
--host 127.0.0.1`) or start uvicorn directly with `--proxy-headers` so the
scheme and client address are taken from the forwarded headers.

**Everyday use.** Accounts, saved papers and the activity log live in
`data/app.sqlite`; the banks are the JSON files under `data/`. Both are plain
files — copy the repository directory and the install moves with it.

### Courses

Four courses are served, each with **its own independent bank**. A question in
one course is invisible to the others, and a paper never spans courses — switch
with the dropdown on the course name, top left.

| course id | name |
|---|---|
| `apc-mech` | AP Physics C: Mechanics |
| `apc-em` | AP Physics C: Electricity and Magnetism |
| `ap1` | AP Physics 1 |
| `ap2` | AP Physics 2 |

AP Physics C: Mechanics keeps the original `data/bank.json`; the others live
under `data/banks/<course>/`. Figures share `data/media/` with course-prefixed
filenames. The three newer courses ship a taxonomy and one sample question —
regenerate them with `python scripts/init_courses.py` (add `--force` to overwrite).

**AP Physics 1 follows the 2024 CED** (8 units, 43 topics, the ones on the
*Course at a Glance*): 5 in Kinematics, 9 in Force and Translational Dynamics,
4 in Oscillations, 4 in Fluids. `data/imports/ap1-taxonomy-2024.json` is the
source of truth; `scripts/apply_taxonomy.py` puts a course's tree in line with
such a file, refuses to leave questions filed against a topic that no longer
holds what they are about, and refreshes the unit/topic titles each question
caches:

```bash
python scripts/apply_taxonomy.py --course ap1 --file data/imports/ap1-taxonomy-2024.json
python scripts/apply_taxonomy.py --course ap1 --file data/imports/ap1-taxonomy-2024.json --apply
```

It never renumbers a topic to match a new CED — a question is filed by unit and
topic id, so renumbering would move it. A topic the new CED relocated (Circular
Motion moved 2.10 → 2.9) is reported as **renumbered**, not as a rename, so the
old occupant of that number is not mistaken for the topic that took its place.

### Sign-in

Three roles, in the order of how much they may do:

| role | may |
|---|---|
| `owner` | everything an administrator does, plus create administrators, delete accounts, and hand the owner role on |
| `admin` | add and edit **teacher** accounts, reset passwords, disable accounts, read the activity log |
| `teacher` | use the banks and keep their own papers; no account list, no activity log |

There is exactly **one** owner per installation. It cannot be demoted or deleted —
it is *transferred*: the owner invites an existing administrator, that person
accepts, and the two roles swap (§ *4. Users*).

On a brand-new database the first account is `admin` / `admin` (override with
`QB_ADMIN_USERNAME` / `QB_ADMIN_PASSWORD` before the first start), promoted to
owner automatically; change the password under **Account** immediately. This
install is owned by `akixue` — the password is not kept in this file.

New colleagues may add themselves from the sign-in screen (**Create an account**);
self-registration always produces the lowest role, `teacher`. Anyone who has
forgotten a password can set a new one from the sign-in screen by proving the old
one (**Forgot your password?**), or ask the owner / an administrator for a reset —
a reset needs no old password and signs the account out everywhere.

Set `QB_REQUIRE_LOGIN=0` to run without sign-in (a private, one-person
install); everything is then attributed to the owner account, so saved papers
still have an owner.

```bash
# optional configuration
export QB_APP_DB=data/app.sqlite      # where accounts and saved papers live
export QB_REQUIRE_LOGIN=1             # 0 disables sign-in
export QB_ADMIN_USERNAME=admin        # first-run account only
export QB_ADMIN_PASSWORD=...
```

Reseed the bank from a PDF at any time, then repair the extracted LaTeX:

```bash
python scripts/seed_from_pdf.py "path/to/book.pdf" --doc-id EB3 --dpi 300 --replace
python scripts/normalize_bank.py            # dry run: report what would change
python scripts/normalize_bank.py --apply    # rewrite data/bank.json (keeps a .bak)
```

---

## What it does

### 1. Browse
Sidebar tree **Unit → Topic → question**. KaTeX renders the LaTeX live in the browser;
figures are served from `data/media/`. Search box, "needs review" and "no difficulty"
filters, per-question LaTeX viewer.

### 2. Compose (组卷)
Add questions to the paper (individually or a whole topic at once), drag to reorder,
set a title / subtitle / instructions, choose whether to include answers and solutions,
then:

* **LaTeX source** — downloads a standalone, compilable `.tex` document.
* **Compile PDF** — runs a TeX engine on the server and downloads the PDF.

Figures are referenced with `\includegraphics`, `\graphicspath` is set automatically.

A practice set is **the questions and nothing else**. The generated PDF is A4,
**Times New Roman 11pt** throughout: the typeface is mapped onto the maths alphabets as
well, so quantities are set in Times New Roman *Italic*, units and multi-letter labels
upright (`a_{x}` italic, `a_{\mathrm{avg}}` upright); only the symbols Times New Roman
has no glyph for — integral, radical, sigma — come from Cambria Math. There is no cover
title, no unit or topic heading, no page number, no running head or foot, and no
provenance line under a question; the numbering runs straight through from 1. Short
multiple-choice options are set inline on one line, long ones (or ones carrying a
figure) as a list. These are set in `_HEAD` / `_FONTS_XE` in `server/latex.py`.

The browser renders the same data with KaTeX, and `web/css/app.css` pins the same
typeface there, so what you preview is what the PDF prints.

### 3. My Papers (保存与共享试卷)

A selection lives only in the browser tab until you save it. **My Papers** stores
it under your account: the ordered question ids plus the export options, so
reopening a paper restores Compose exactly as you left it.

* **Save selection** — captures what Compose is currently showing.
* **Open** — loads a saved paper back into Compose.
* **Share** — publish it to named colleagues by **username**.

Every account's papers are otherwise private and invisible to the others: the
papers table, the drafts and the activity log are filtered by account on the
server, and a cross-account read answers "not found" rather than "forbidden", so
the API never confirms that somebody else's paper exists.

Sharing is addressed by username, not chosen from a directory:

* the share dialog takes a username (or several, one chip each) and resolves it
  on the server; a name that matches nothing is an error, never a silent "shared
  with nobody";
* the account list itself stays admin-only (`/api/users`), and the dialog's
  suggestions are empty for a teacher, so the staff list cannot be enumerated
  from the sharing screen;
* a recipient can read, build and **Save a copy**, but never edit the owner's
  draft, and cannot see who else received the paper;
* sharing groups stay an administrator's tool — created and archived by an
  admin, and listed only to their own members, so a teacher cannot turn a group
  into a broadcast to the whole school.

Sharing is deliberately one-directional and frozen at publish time:

* each publish writes an **immutable revision**; editing your own copy afterwards
  never changes what a colleague already received;
* re-publishing unchanged content is rejected instead of producing a duplicate
  version;
* recipients can read, build and **Save a copy**, but never edit the owner's draft;
* private book-keeping (`question_exclusions`) is stripped before publishing.

### 4. Users (管理员)

The tab is visible to owners and administrators only, and the rules are enforced
server-side, not just hidden in the page:

| | owner | admin |
|---|---|---|
| add / edit teachers | yes | yes |
| add / edit administrators | yes | no |
| reset a password, disable an account | yes | teachers only — needs the owner's decision for a peer |
| delete an account, restore or purge it | yes | no |
| hand the owner role on | yes | no — may only accept or refuse the invitation |

**Password reset** takes no old password: the administrator types the new one and
the account is signed out of every device. The account holder changes their own
password under **Account** (the old one is asked for there).

**Deleting** is a soft delete with a **three-day undo window**. The account stops
being able to sign in at once, but it moves to *Archived* rather than vanishing:
within the window the owner can **restore** it, close the window early, and once
it is closed **purge** it for good. Purging asks for the username to be typed and
removes the account's drafts, publications and activity with it. An administrator
has to be demoted to teacher before it can be deleted, and the last active
manager can never be disabled or demoted — otherwise nobody could run the
install.

**Transferring the owner role** is an invitation, not a switch: the owner picks an
administrator, the invitation waits in the target's account (a banner on the
Users tab, and a toast the next time they sign in), and only their acceptance
swaps the two roles. The invitation can be cancelled by the owner or refused by
the target, and expires after three days.

This tab is the only place the full account list exists. Each account owns its
own saved papers and drafts; a paper reaches another account only when its owner
shares it with that account's **username** (see above), and sharing a paper gives
away nothing else — not the other drafts, not the activity, not the account list.

### 5. New question (自己编题)

Build a question without a PDF. The stem is a list of **blocks** — text and
figures in whatever order you want, each one moveable and removable:

* a **text block** holds LaTeX, as typed;
* an **image block** takes an uploaded figure, its width and an optional caption.
  Leave it empty and it renders as a visible placeholder, so a half-finished
  question looks half-finished rather than quietly missing a figure.

The blocks are the editable form; the LaTeX `stem` the paper uses is derived from
them, which is why a hand-written question composes into a paper exactly like one
seeded from the book. Editing the LaTeX directly drops the blocks.

This form is the **only** way into a bank from the app. There is no upload
channel: a PDF is turned into questions by the offline seeding script (§ *Reseed*
above), never by dropping a file into a browser.

You must file the question under at least one **knowledge block** (see below).

### 6. Knowledge blocks

A question is filed under a primary unit/topic, and may also list
**additional topics** — the other blocks it draws on. A question about a
collision that needs energy conservation can be found from either side, and
filtering by a topic matches questions that list it as primary *or* additional.

Both the authoring form and the **Knowledge blocks** button on any existing
question open the same multi-select picker; the first box you tick is the primary.

### 7. Tags (标签)

Any question can carry as many tags as you like. Tags are free text, but the
editor offers every tag already used in that course, so a tag gets reused rather
than retyped three different ways — the list *is* the vocabulary.

* type a new tag and press Enter, or click one of the suggestions;
* click **×** on a tag to remove it, or Backspace in the empty box to undo the
  last one;
* tags are matched by the search box, so typing a tag finds its questions;
* each course keeps its own vocabulary.

Tags are pure metadata: they never appear in the compiled paper.
`scripts/tag_all.py` adds or removes one tag across a whole course, and runs dry
by default:

```bash
python scripts/tag_all.py --course apc-mech --tag "Topic Questions"          # dry run
python scripts/tag_all.py --course apc-mech --tag "Topic Questions" --apply
```

### 8. Recycle Bin (回收站)

Deleting a question asks for confirmation, then moves it to the per-course
Recycle Bin instead of destroying it. There it keeps its whole body and can be:

* **restored** back into the bank, or
* **deleted permanently** by hand, or
* left alone — after **30 days** it is dropped automatically.

The retention sweep runs whenever the bin is read, so it needs no scheduled job.

### 9. Figures (图片缩放与裁切)

Click any figure in a question and it opens in a viewer: the **wheel** or **two
fingers** zoom (the pixel under the pointer stays put), a drag pans, and a frame
can be dragged to change where the figure is cut. **Apply crop** writes it, and
the question, its preview and the next PDF all follow.

A figure cut out of a page is rarely right the first time — the frame clips a
label, or keeps a sliver of the line below it — so the cut is never one-way:

* the **source** (the picture as it was before the first crop) is kept under
  `data/media/_source/`, and every crop is measured against *it*, which is why a
  boundary can be moved back out again rather than being lost;
* **Whole picture** restores the source in one click;
* the current rectangle is stored beside the source, so reopening a figure shows
  the frame where it was left.

Cropping needs `pillow` on the server. Without it the app browses, composes and
exports as usual; only the viewer reports that it is unavailable.

---

## Data layout

```
data/
  bank.json        # AP Physics C: Mechanics (git-friendly, diffable)
  taxonomy.json    # its 7 units / 41 topics (AP Physics C: Mechanics CED order)
  media/*.png      # figures referenced by the LaTeX bodies, all courses
  media/_source/   # the uncropped picture behind each cropped figure + its frame
  banks/<course>/  # bank.json + taxonomy.json for the other three courses
  imports/         # reviewed question sets, merged with scripts/import_topic_questions.py
  app.sqlite       # accounts, saved papers, sharing, activity log (gitignored)
  recycled.json    # recycle bin, transient (gitignored)
exports/           # generated .tex / .pdf (gitignored)
```

Question **content** stays in the bank JSON files; `app.sqlite` is server-owned
live state and is never edited by hand. Keeping them apart means reseeding a bank
never touches who can sign in or which papers teachers saved. The data root can
be relocated with `QB_DATA_DIR` (the tests use this to run against a throw-away
tree).

A question's `stem_table` holds a data table that belongs to the stem (readings to
reason from, as opposed to `choice_layout: "table"`, which lays out the options).
`position` is `"before"` when the book prints the table above the text and
`"after"` when it prints it below:

```json
"stem_table": {
  "position": "before",
  "headers": ["$t$ (s)", "$x$ (m)"],
  "rows": [["0", "160"], ["2", "136"]]
}
```

A question looks like this (trimmed):

```json
{
  "id": "EB3-U1-1.1-Q1",
  "unit": 1, "unit_title": "Kinematics",
  "topic": "1.1", "topic_title": "Scalars and Vectors",
  "number": 1, "qtype": "mcq",
  "stem": "The $x$- and $y$-components ... $a_{x}\\ = (t\\ -\\ 6) \\mathrm{m/s}^{2}$ ...",
  "choices": [{"label": "A", "text": "$1 \\mathrm{m/s}^{2}$"}, ...],
  "answer": "", "solution": "", "difficulty": "", "tags": [],
  "images": [{"file": "u1_11_q7_5.png", "rel": "media/u1_11_q7_5.png", "width": 0.21}],
  "source": {"doc": "EB3", "pdf_page": 7, "book_page": 1},
  "layout": "inline", "needs_review": false
}
```

Editing is possible through `PATCH /api/questions/{id}`.

---

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | engine detection, bank stats |
| GET | `/api/taxonomy` | units / topics with counts |
| GET | `/api/questions?q=&unit=&topic=&needs_review=&untagged=` | search |
| GET | `/api/questions/{id}` · `/tex` | one question / its standalone LaTeX |
| PATCH · DELETE | `/api/questions/{id}` | edit · remove |
| POST | `/api/export/latex` · `/file` | `.tex` as JSON / as a download |
| POST | `/api/export/pdf` | compile and download a PDF |
| POST | `/api/questions` | author a question (the only way into a bank) |
| GET | `/api/images/meta` · `/api/images/source` | a figure's size and crop frame · the uncropped picture |
| POST | `/api/images/crop` · `/api/images/crop/reset` | re-cut a figure · put the whole picture back |

Accounts and papers (all need a session unless listed under *public*):

| Method | Path | Who | Purpose |
|---|---|---|---|
| GET · POST | `/api/session` | anyone | read the session / sign in |
| POST | `/api/logout` | anyone | sign out |
| POST | `/api/register` | anyone (public) | self-registration, always a teacher |
| POST | `/api/password` | anyone (public) | signed-out password change, proves the old one |
| POST | `/api/profile/password` | signed in | change own password, keeps this session |
| GET | `/api/users` | manager | accounts, archive, invitation |
| POST | `/api/users` | manager | create (admins may only create teachers) |
| PATCH | `/api/users/{id}` | manager | edit, reset password, disable, change role |
| DELETE | `/api/users/{id}` | owner | soft delete, 3-day window |
| POST | `/api/users/{id}/restore` · `/finalize` | owner | undo · close the window early |
| DELETE | `/api/users/{id}/purge` | owner | delete for good |
| POST | `/api/owner-transfer` | owner | invite an administrator to take over |
| DELETE | `/api/owner-transfer` | owner | cancel the invitation |
| POST | `/api/owner-transfer/accept` · `/reject` | invitee | answer it |
| GET | `/api/activity` | manager | activity log |
| GET · POST | `/api/paper-drafts` · `/api/paper-sharing` | signed in | own drafts, publications, notifications |

A manager is an owner or an administrator. A refusal is `403` when the caller is
known but not allowed, `400` when the request itself breaks a rule.

---

## PDF compilation

The server looks for `tectonic`, `xelatex`, `lualatex` or `pdflatex` on `PATH`, plus a
vendored `tools/tectonic.exe`. If none is found, **LaTeX export still works** and
"Compile PDF" returns a clear message.

That engine is **committed to the repository** (`tools/tectonic.exe`, 51 MB), because
ignoring it is how this installation lost it: a fresh clone had no `tools/`, every
compile answered "no engine", and the editor reported that as if the teacher's LaTeX
were wrong. See `tools/README.md` for the version, checksum and how to update it.

A compile that never ran is now reported as **unavailable**, never as a rejected
question: the editor keeps its preview and says the LaTeX was not checked. Only a run
that actually happened can fail a question, and the log is scanned for the error shapes
TeX really emits (`error: <file>:<line>: …` and `! …`) rather than for phrases anywhere
in the text — a warning echoes the source, so an overfull box quoting a question must
not read as a syntax error.

Recommended: [tectonic](https://tectonic-typesetting.github.io/) — a single binary that
fetches packages on demand. Drop it into `tools/` or put it on your `PATH`. The bundle
lives in `%LOCALAPPDATA%\TectonicProject`, so the first compile after a version change
may download a few files and later runs work offline.

---

## Tests

```bash
python -m pytest
```

The suite covers the account layer (roles and their limits, password hashing,
password reset, the owner transfer, soft deletion and purge, migration of an
older database), the paper layer (draft ownership, version conflicts,
append-only revisions, notifications) and the HTTP surface end to end (routes
locked until sign-in, cross-teacher isolation, stale-tab rejection). Database
tests each build a throw-away SQLite file in a temporary directory, so they never
touch `data/app.sqlite`.

## Syncing to GitHub

Work is committed locally on `main`; pushing is done by hand:

```bash
git remote add origin git@github.com:<you>/apphysicsc-data-base.git   # once
git push -u origin main
```

## Known limitations (v0.1)

* **No answer key.** Exercise Book 3 has none, so `answer` / `solution` are empty; the
  UI surfaces them but there is nothing to show yet.
* **Deterministic conversion is typographic, not semantic.** Stacked fractions
  (`\frac{a}{b}`), radicals spanning several spans and a handful of table-layout
  questions come out rough. **A few questions are flagged `needs_review`** — filter by
  that flag and fix or AI-polish them.
* **Three option cells are still garbled.** Stacked formulas whose fraction bar *and*
  base are both missing from the PDF text layer cannot be reconstructed:
  `EB3-U1-1.5-Q9 D`, `EB3-U5-5.1-Q2 D`, `EB3-U6-6.5-Q3 D`. Everything else renders — the
  KaTeX error count across 1 829 bank fields is 3, down from 90.
* **LaTeX is hardened before export.** `server/latex.py` (`tex_safe`) and
  `scripts/texfix.py` repair the extraction artefacts that also break a real TeX engine:
  cascaded scripts (`v^{0}^{t}^{cos}`), glued macro names (`\Deltat`), units detached
  from their value (`4 m/s 45°`, not `4 m/s45°`), a base letter the extractor left
  outside the maths run (`a$x$` -> `$a_{x}$`), multi-letter subscripts set upright,
  stray braces and unpaired `$`. Without this a single bad question aborts the whole
  export. `seed_from_pdf.py` runs the same repairs, so a re-import needs no extra step.
* Figures are captured from the page at the chosen DPI; a figure that the book places
  *above* the question referring to it is re-attached by a heuristic, which can
  occasionally be off by one.
* Bank writes are not transactional beyond an atomic file replace, which is why the
  server must stay **one** process (see *Serving the class*); accounts, papers and the
  figure crops live in files that are written the same way.

---

## Layout

```
serve.py       start the server (HOST/PORT, prints the LAN address)
server/
  extract.py   PDF -> draft questions (offline seeding, no HTTP route)
  bank.py      JSON storage, taxonomy, search
  latex.py     LaTeX rendering, engine detection, compilation
  imaging.py   re-cutting a figure from its source, for the zoom viewer
  main.py      FastAPI app
web/           vanilla ES-module SPA + vendored KaTeX (no build step)
scripts/
  seed_from_pdf.py         extract a book into data/bank.json
  texfix.py                LaTeX repair rules (shared by the extractor and the normaliser)
  normalize_bank.py        run texfix over the whole bank, in place
  import_topic_questions.py  merge a reviewed topic (data/imports/*.json) into a bank
  fit_figures.py           size every figure so it prints at the right scale
```

### Figure sizing

A figure's printed width is not a matter of taste: it decides whether the labels
inside it read as part of the text or as a foreign object. Every figure is sized by
`scripts/fit_figures.py`, and the importer runs the same rule on anything new.

* **Figures with text** are scaled so that text prints at roughly the body size
  (11 pt). The measurement is the cap height of the glyphs in the picture itself, so
  the DPI of the source raster never has to be known. A reading within a wide band
  around 11 pt is left alone — the measurement is only good to about 10%, and
  12.7 pt next to 11 pt reads as matching.
* **Figures with no text** are line art, where weight matters more than size: the
  main strokes should land near 0.75 pt. Only a clear departure is corrected, and
  the correction is capped so a heavy-line drawing cannot end up postage-stamp
  sized.
* The baseline in both cases is the size the figure had in the book it came from
  (`px / 300 / 6.83 in`), which is right by construction for anything extracted at
  300 dpi from a page whose body text is 10.8 pt.

```bash
python scripts/fit_figures.py                  # report only
python scripts/fit_figures.py --apply          # rewrite the banks and the payloads
python scripts/fit_figures.py --course ap1 -v  # one course, every figure listed
```

Widths live in the LaTeX (`width=0.42\linewidth`), in the question's `images`
metadata, and in `data/imports/*.json`, so a re-import cannot undo them. The rule is
idempotent: running it twice changes nothing the second time.
