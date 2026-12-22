# Changelog

## 2.1.2

- GitHub is the main repository again. Clone, lab list, update check, screenshots, and docs use https://github.com/JxDog72/htb-helper-v2. If `origin` still points at another host, run `git remote set-url origin https://github.com/JxDog72/htb-helper-v2.git` once, then `git pull`. Your `machines/` folder and `config.json` are not touched.
- Gobuster dir (Tools → Web / Fuzzing, and CLI option 4 in directory mode) accepts an optional extension list. `.db,.txt,.html` or `db, txt, html` becomes `-x .db,.txt,.html`. A blank field leaves the command as it was, with no `-x`.
- The in-app lab checker is shelved for this release. Check Lab, the header lab status, the create-lab warning, and the session-log lab check are not shown or run. The approved list stays in `labs/approved_labs.json`.

## 2.1.1

- CHANGELOG, RELEASING and the student update notes moved into `docs/`.

## 2.1.0

- One version number. Older session logs may say GUI `2.0.0` or CLI `3.4.0`. Those files are left as they were. New session logs record `v2.1.0` and the short commit hash.
- `main` checks GitHub for a newer release and prints `git pull --ff-only` when one exists. A `dev` checkout shows `Dev build` and the latest student release, and does not ask you to update.
- Check Lab is green when the open lab is approved, red when it is not approved, and orange when the name is not on the list. Orange says to reach out to the Team Lead. Acknowledge and continue still opens the lab. The header beside Session matches the open lab. The approved list shows AI, ICS, or General, and the difficulty. If the list cannot be downloaded, work can still continue. Lab folders are not deleted.
- Student update steps are in `docs/htb-update10-22.md`. A lab check request is a pull request that adds one line to `labs/CHECK_REQUESTS.md`, with no link or hint.
- ZIP layout is unchanged: `studentID_machinename/` and `studentID_machinename_report/` side by side.
