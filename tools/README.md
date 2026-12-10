# tools/ — the TeX engine

`tectonic.exe` is **tracked in git on purpose.**

The first version of this project ignored the whole directory, which meant a
fresh clone came without an engine. Every compile then answered *"No TeX engine
found"* and the editor showed that as if the teacher's LaTeX were wrong — the
symptom was a preview that refused to render perfectly valid questions. Keeping
the binary here is the only way that cannot happen again after a re-clone.

| | |
|---|---|
| engine | [tectonic](https://tectonic-typesetting.github.io/) 0.17.0, `x86_64-pc-windows-msvc` |
| source | <https://github.com/tectonic-typesetting/tectonic/releases/tag/tectonic%400.17.0> |
| asset | `tectonic-0.17.0-x86_64-pc-windows-msvc.zip` |
| size | 51 538 432 bytes |
| sha256 | `99ffcfdbf1ebf8bdda9e791942e3d06aedb12463fddc33f07de6f5211c8bf08d` |

`server/latex.py` finds it by path (`find_engine` checks `tools/tectonic.exe`
after `PATH`), so no installation step is needed: clone the repository and PDF
compilation works.

**Other platforms.** The binary is Windows-only. On macOS or Linux, install
tectonic normally (`brew install tectonic`, `cargo install tectonic`) or drop the
platform's binary here under the name `tectonic` — `find_engine` looks for that
too.

**Updating.** Replace the file, update the table above, and commit both. The
engine keeps its typesetting bundle in `%LOCALAPPDATA%\TectonicProject`, not
here: the first compile after a version bump may download a few files, and works
offline afterwards.

**Not tracked:** the `.zip` / `.conda` archives the binary is unpacked from —
they are only a way to obtain it. If the repository size becomes a problem,
`git lfs track "tools/tectonic.exe"` before the next update is the usual answer;
the history is small today, so plain git keeps the install a single `git clone`.
