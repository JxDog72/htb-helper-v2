# Changelog

## Unreleased

- New default theme, ISL blue, in the Intelligent Systems Lab colors, with the ISL logo at the right end of the header (hidden on windows narrower than 1220px so the header stays one row). The other six themes are unchanged and can still be picked in Settings. A theme you already picked is kept.
- Scrolling fixes for HTB VMs and short or zoomed browser windows. The start screen now scrolls, so Create workspace is always reachable. On windows under 680px tall the whole page scrolls instead of squeezing each tab. The header can wrap without pushing the page off the bottom. Scrollbars are always visible, and long tabs show small up / down buttons in the corner: up appears once you have scrolled, down disappears at the bottom, and neither shows on tabs that fit.
- Easier to read: secondary text meets 4.5:1 contrast in every theme, links use the theme color, header labels, menu items and note timestamps are larger, and category chips are taller and easier to click.
- The side menu is grouped under Work, Reference and Lab, with an icon for each tab. Group names are small labels with a line above them, not menu items, and clicking one folds that group away. Reference tabs use smaller rows. Same tabs, nothing removed.
- Settings is pinned at the bottom of the menu and marked "this browser", apart from the lab tabs.
- Lab-Config is now **Lab details**, and it says it is saved with the lab (with the folder name). Settings says it is kept by this browser only. Clicking the machine/target/port in the header also opens Lab details.
- Ctrl+1–9 now follows the menu as shown (it used an old fixed order, so Ctrl+4 opened Tool Info).
- Notes opens first after choosing a lab (Help is one click away). Quick add starts at two lines and grows when you click into it, which leaves more room for notes.md.
- Status puts Validate and Export first and runs validation when the tab opens. Environment and Statistics follow.
- Quick add and the Tool Info and CTF search boxes have labels for screen readers.
- Notes: clicking a step (RECON, ENUMERATION, …) now puts `[HH:MM] [STEP]` straight into the notes on its own line, at your cursor or at the end, with the cursor ready after it. **Stamp time** and Ctrl+N do the same with the selected step. While Quick add has text, a step click only picks the tag for that line. "None" is now "Time only". Times in the left column jump to their note.
- Nice view keeps your lines: lines next to each other stay together with line breaks, a blank line starts a new block, and extra blank lines add space. Before, every line became its own spaced-out paragraph.
- Logs → **Terminals in this lab**: each terminal log shows as open or closed. **Reopen** starts a new window that keeps writing to the same log, under a "Reopened" line, so an accidentally closed terminal can carry on. (Logs from older versions show "open or closed?" and ask before reopening.)
- Start screen: saved labs are listed as cards (newest first, with student ID, IP and when you last worked on each). **Switch lab** in the header is now a menu for jumping straight to another lab, and it warns if terminals are still logging in the current one.
- **Continue from an exported ZIP or 7z** on the start screen: rebuilds the lab from its export (found in `machines/`, `~/my_data`, `~/Downloads`, `~/Desktop`, or chosen by hand) with original file times, reads the details back from `notes.md`, accepts a new target IP, and opens it. Never overwrites an existing lab folder; refuses unsafe paths and links.
- Create ZIP / 7z can also save a copy in `~/my_data` on Pwnbox (the folder kept between instances, 50 MB max).
- Help is reorganized: a **Find in Help** box, **I need to…** quick links (with buttons that open the right tab), a contents list, sections grouped into Get started / While you work / Labs, saving and exporting / Updates and troubleshooting, a keyboard shortcut table, and new sections on stamping, milestone screenshots, continuing on a new Pwnbox, the idle reminder, a before-you-submit checklist and the "not responding" bar. All the old text is kept; two out-of-date lines were corrected.
- New shortcuts: **Alt+N** stamps a step (browsers usually keep Ctrl+N for a new window) and **?** opens the shortcut list.
- Settings → **Safety**: a **Still working?** reminder after no activity in the page or the logged terminals (15 min to 1.5 h, default 30, or off) that shows the save state and last export and can export a ZIP right away; and **Ask before closing or reloading this page** (on by default).
- A red **HTB Helper isn't responding** bar appears if the helper stops answering (terminal closed, VM disconnected), with **Copy unsaved notes**. It goes away when the helper is back.
- The example page has the ISL logo, Notes/Report switcher, and numbered labels with a side guide explaining what each part of the sample is for. It follows theme changes from the main tab while open.
- README rewritten as a friendly guide: ISL banner, badges, quick start, screenshot gallery from a fictional demo lab, a start-to-finish table, and a shortcut list. All the old reference sections are kept further down. Images are in `docs/readme/`.
- Status: the "Also save a copy in ~/my_data" checkbox no longer stretches across the panel.
- New `--no-save` (or `--nosave`) start option for testing: the helper works on a temporary copy of `config.json` and your labs, changes nothing in the clone, and deletes the copy when it stops. The header shows **Test · not saved**.
- Settings → Side menu: move tabs up or down, put them in another group, or hide ones you don't use. Reset menu restores the default. Saved in this browser only.
- Settings → Corners: Rounded (new default) or Square (classic). Rounded also drops the ruled boxes in the notes timestamp column.
- The example write-up (Notes → Example) now uses your current theme, custom colors included, instead of always the Field colors.
- Help opens with a short table on what the GUI, the logged terminal and `./htb --cli` are each for, and the start screen says the same in one line.
- No text cursor on buttons, the menu or other text you can't edit (seen with caret browsing, F7). Fields you type in are unchanged.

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
