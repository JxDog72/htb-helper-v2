<p align="center">
  <img src="docs/readme/banner.svg" alt="HTB Helper v2: a field notebook for Hack The Box labs, from the Intelligent Systems Lab at Fayetteville State University" width="100%">
</p>

<p align="center">
  <img src="docs/readme/badges/version.svg" alt="Version 2.1.2" height="28">
  <img src="docs/readme/badges/python.svg" alt="Python 3.9+, standard library only" height="28">
  <img src="docs/readme/badges/platforms.svg" alt="Parrot, Kali and Windows" height="28">
  <img src="docs/readme/badges/localhost.svg" alt="Runs on 127.0.0.1 only" height="28">
  <a href="LICENSE"><img src="docs/readme/badges/license.svg" alt="MIT license" height="28"></a>
</p>

<p align="center">
  <a href="#quick-start"><b>Quick start</b></a> ·
  <a href="#screenshots"><b>Screenshots</b></a> ·
  <a href="#guide"><b>A lab, start to finish</b></a> ·
  <a href="#what-you-get"><b>What you get</b></a> ·
  <a href="#export"><b>Export off Pwnbox</b></a> ·
  <a href="#troubleshooting"><b>Troubleshooting</b></a> ·
  <a href="QUICKSTART.md"><b>QUICKSTART.md</b></a>
</p>

> Builds on [**htb-research-helper**](https://github.com/tjoliveros25/htb-research-helper) by [@tjoliveros25](https://github.com/tjoliveros25), the original CLI. Its `htb_helper.py` is still the capture engine here.

**HTB Helper** is a local field notebook for the HTB Enterprise research study. It records your terminal, keeps timestamped Markdown notes, saves tool output, screenshots and evidence, helps you write the report, and exports everything as one ZIP you can carry off the box.

It keeps the original helper's job (session logs, captured tool output, timestamped notes, evidence, screenshots, validation, ZIP backup) and adds a **localhost GUI** so notes can be real Markdown (`##` headings, lists, ` ```python `).

The GUI is **not a remote service**. Python serves a page on `127.0.0.1` only. The terminal you started it from is still the place you type HTB commands; `script` (Linux/Parrot) or a captured Windows `cmd.exe` session records that work, including `ping` / `tracert` / `ipconfig` output. Ctrl+C stops the current scan, not the logger.

Target lab OS: **Parrot OS** HTB VMs (also Kali/Debian). Windows lab VMs are supported with the same GUI. No pip packages: Python 3.9+ standard library only.

> [!IMPORTANT]
> A study aid for **authorized HTB Enterprise labs only**. The author is **not responsible** for damage, data loss, misuse, or attacks. You are solely responsible for staying in scope and following HTB rules and the law. See [License and disclaimer](#license).

---

<a id="quick-start"></a>
## `$ ./htb` · Quick start

**Fresh Parrot (or Kali) VM**

```bash
git clone https://github.com/JxDog72/htb-helper-v2.git
cd htb-helper-v2
chmod +x install.sh htb
./install.sh
./htb
```

**Windows lab VM**

```powershell
cd htb-helper-v2
.\install.ps1
.\htb.cmd
```

The browser opens `http://127.0.0.1:8765/`. Create your lab (HTB_ID, machine name, target IP), and `./htb` turns **this** terminal into a logged shell. Keep it open, type your HTB commands there, and use the browser for notes. Do **not** use `sudo ./htb`; if you see `Permission denied`, run `chmod +x htb` or `bash ./htb`.

`install.sh` detects Parrot/Kali/Debian and installs only helper packages if they are missing (`python3`, `nmap`, `bsdutils` for `script`, `xdg-utils`, `scrot`). It does **not** pull the whole parrot-tools metapackage; the VM image already has gobuster/ffuf/nmap.

<details>
<summary><b>All start options</b></summary>

```bash
chmod +x htb install.sh   # needed once if git lost the execute bit
./htb                     # GUI + logged shell
./htb --gui-only          # browser only, no logged shell
./htb --cli               # numbered menu (option 14: view/change machine or start a new lab)
./htb --no-save           # test mode: temporary copy, deleted on exit (also --nosave)
# GUI: Lab details (left menu, Lab group, or click the machine name in the header)
#      updates this lab's student ID/name/IP/port in place
./htb --check             # environment check
./htb --port 9000         # if 8765 is taken (it also tries 8766–8784 by itself)
./htb --no-update-check   # skip the GitHub release lookup
```

On Windows the same options work with `.\htb.cmd`.

</details>

---

<a id="screenshots"></a>
## `$ ls screenshots/` · See it

All screenshots use a fictional demo lab.

<table>
  <tr>
    <td width="50%"><img src="docs/readme/start.png" alt="Start screen with saved labs and Continue from an exported ZIP"><br><b>Start screen.</b> Your labs, newest first, or continue from an exported ZIP.</td>
    <td width="50%"><img src="docs/readme/notes.png" alt="Notes tab with step buttons and a live preview"><br><b>Notes.</b> Click a step to stamp <code>[HH:MM] [STEP]</code>, then type. Live preview beside it.</td>
  </tr>
  <tr>
    <td><img src="docs/readme/tools.png" alt="Tools tab with nmap presets"><br><b>Tools.</b> Ready-made commands. Output is saved to <code>logs/</code>.</td>
    <td><img src="docs/readme/logs.png" alt="Logs tab with open and closed terminals"><br><b>Logs.</b> Every terminal has its own log. Reopen one you closed by accident.</td>
  </tr>
  <tr>
    <td><img src="docs/readme/evidence.png" alt="Evidence tab"><br><b>Evidence.</b> Numbered E-IDs that point at real files, ready to cite.</td>
    <td><img src="docs/readme/report.png" alt="Report tab with the template and preview"><br><b>Report.</b> The template is ready on day one. E-IDs drop into Findings.</td>
  </tr>
  <tr>
    <td><img src="docs/readme/status.png" alt="Status tab with validation and export"><br><b>Status.</b> Validate, capture milestone screenshots, export ZIP or 7z.</td>
    <td><img src="docs/readme/help.png" alt="Help tab with search, quick links and contents"><br><b>Help.</b> Search, "I need to…" quick links, contents and shortcuts.</td>
  </tr>
  <tr>
    <td><img src="docs/readme/example.png" alt="Example notes with numbered labels and a guide"><br><b>Example.</b> A finished lab, labelled so you can see what each part is for.</td>
    <td><img src="docs/readme/settings.png" alt="Settings with themes, defaults and safety"><br><b>Settings.</b> Themes, side menu, corners, idle reminder. This browser only.</td>
  </tr>
</table>

<p align="center"><img src="docs/readme/themes.png" alt="The seven built-in themes" width="100%"><br><sub>Seven built-in themes plus your own colors. ISL blue is the default.</sub></p>

The team's original [GUI + CLI quick-start graphic](https://raw.githubusercontent.com/JxDog72/htb-helper-v2/screenshots/gui-cli-info-img.jpg) is still on the `screenshots` branch.

---

<a id="guide"></a>
## `$ cat guide.md` · A lab, start to finish

| | Step | What to do |
|---|---|---|
| **1** | **Start** | Run `./htb` (or `.\htb.cmd`) in a terminal and keep that window. It is your logged shell. |
| **2** | **Pick your lab** | On **Choose a machine**, open one of **Your labs** or create a new one (student ID, machine name, target IP, optional port). Later, **Switch lab ▾** in the header jumps between labs. |
| **3** | **Take notes as you go** | In **Notes**, click a step (RECON, ENUMERATION, FINDING, DEAD END, …). `[HH:MM] [STEP]` appears where your cursor is; type what you did and why. Keep dead ends: they are study data. `Alt+N` stamps too. |
| **4** | **Work in the terminal** | Type HTB commands in the logged shell, or use **Tools** (Send to terminal / Run and capture). Need more shells? **Logs → New terminal**. Closed one by mistake? **Reopen** keeps its log going. |
| **5** | **Capture proof** | **Status → Capture milestone screenshot** at recon, foothold, vulnerability, privesc, user flag and root flag. **Evidence → Record next E-ID** for files you will cite. |
| **6** | **Write the report** | **Report** starts with the template. Fill each section; **Insert findings** adds your E-IDs. Open **Example** to see a finished one. |
| **7** | **Check and export** | **Status → Run validation**, then **Create ZIP** (or encrypted 7z). Copy it off the box: SCP, wormhole.app, or a shared folder. On Pwnbox it can also keep a copy in `~/my_data`. |
| **8** | **Stop** | Type `exit` in the logged terminal, then Ctrl+C in the same window. |
| **↻** | **Back on a new Pwnbox** | Start the helper and choose **Continue from an exported ZIP or 7z** on the start screen. Your lab comes back as it was. |

Stuck? Press <kbd>?</kbd> in the GUI for the shortcuts, or open **Help** and type in **Find in Help**.

---

<a id="what-you-get"></a>
## `$ tree machines/` · What you get

Per machine, under `machines/<student>_<machine>/`:

```
logs/              session.log, terminal2_session.log, … + captured tool output
screenshots/
notes/             notes.md + evidence.md
report/            report.md + media/
files_given/       files the lab handed you
machine_json/      app-only (not in the ZIP)
```

The parent folder is still `student_machine`. ZIP/7z export is written beside the lab folder (not inside it) and opens as two folders: `student_machine/` (work: `student_machine_logs/`, `_screenshots/`, `_notes/` with notes.md + evidence.md, `_files_given/`) and `student_machine_report/` beside it. `machine_json/` is omitted.

### GUI sections

| Tab | Job |
|-----|-----|
| Notes | Full `.md` editor + live preview that keeps your line breaks and blank lines. `# Machine` title, `### Lab instructions`, `### Workflow`. Click a step (RECON, ENUMERATION, …) or **Stamp time** to put `[HH:MM] [STEP]` on its own line where your cursor is (or at the end), then type. Click a time in the left column to jump to that note. |
| Logs | Optional live tail of `session.log`. **New terminal** opens another captured shell as `terminal2_session.log`. **Terminals in this lab** shows each terminal as open or closed; **Reopen** gives a closed one a new window that keeps writing to the same log under a "Reopened" line. Header **Speed up** skips 2.5s polling. |
| Tools | Categories with sub-tools (including XSS/SQLi). Nmap presets include `-Pn`. Wordlist tools use a dropdown of installed lists. **Gobuster dir** (Web / Fuzzing) has an optional Extensions box: `.db,.txt,.html` or `db, txt, html` becomes `-x .db,.txt,.html`. Leave it blank and the command is unchanged. CLI option 4 asks the same question in directory mode. **Send to terminal** types the command into the logged shell. **Run and capture** also appends to `session.log`. Optional notes stamp can include the full command and/or a findings summary. Custom: one Command box. |
| Evidence / Files / Report / Status | Evidence without hashes. Status: validation, milestone screenshots, ZIP then SCP, or encrypted 7z then [wormhole.app](https://wormhole.app). |
| Help | Find box, **I need to…** quick links, contents, keyboard shortcuts (press `?`), and a before-you-submit checklist. |
| Tool Info | Cheat sheet with category tabs, nmap flags (`-Pn` explained), XSS/SQL injection, ICS/Modbus |
| CTF | Event cheat sheets (crypto, cracking, logs, enum, scanning, traffic, web, OSINT, forensics, reverse/pwn, stego, privilege escalation). Left menu, under Reference. |
| Lab details | Fix the student ID, machine name, target IP or port of the open lab. Saved with the lab; renames the folder and its exports when needed. |
| Settings | Browser-local: seven themes (ISL blue default) + custom colors, side menu order/groups/hidden tabs, rounded or square corners, GUI defaults, and **Safety** (idle reminder, ask before closing). Not in the lab ZIP. |

### Keyboard shortcuts

| Keys | What it does |
|---|---|
| <kbd>Ctrl</kbd>+<kbd>S</kbd> | Save notes (or the report on the Report tab). Both also auto-save. |
| <kbd>Alt</kbd>+<kbd>N</kbd> | Stamp the time with the selected step. <kbd>Ctrl</kbd>+<kbd>N</kbd> too, where the browser allows it. |
| <kbd>Ctrl</kbd>+<kbd>1</kbd>…<kbd>9</kbd> | Open the 1st–9th tab in the side menu's order. |
| <kbd>Ctrl</kbd>+<kbd>Enter</kbd> | Append the Quick add box to notes.md. |
| <kbd>Ctrl</kbd>+<kbd>V</kbd> | Paste a copied screenshot into notes or the report. |
| <kbd>?</kbd> | Open Help at the shortcut list. |

### Rename a machine

Easiest: open **Lab details** (or click the machine name in the header), change the student ID or machine name, and save. That moves `machines/oldstudent_oldname/` to the new name with everything inside, and renames matching ZIP/7z exports. CLI option **14** does the same.

By hand: the GUI label comes from `machines/<folder>/machine_json/metadata.json` (`machine_name`), not from the folder name alone. Stop `./htb`, edit that field (and `research_manifest.json` if present), then start again and open the folder that still has your `logs/`. Do not create a new workspace for the new name.

---

<a id="export"></a>
## `$ zip` · Export off Pwnbox

**Status** tab → **Create ZIP**, or install 7z and **Create encrypted 7z** (password box). Archive lands next to `machines/`.

```bash
sudo apt install p7zip-full
```

> [!WARNING]
> Pwnbox clears the box between instances. Only `~/my_data` is kept: it holds 50 MB, Hack The Box makes no backup of it, and the Academy Pwnbox doesn't have it. When `~/my_data` exists, **Create ZIP** can also put a copy there (if it fits). Keep a copy on your PC as well.

**Continue on a new box:** on the start screen, open **Continue from an exported ZIP or 7z**. The helper lists exports it finds in `machines/`, `~/my_data`, `~/Downloads` and `~/Desktop`, or you can choose the file yourself. It rebuilds `machines/student_machine/` with the original files and file times, reads the student ID, machine and IP back from `notes.md` (you can enter a new target IP), and opens the lab. It never overwrites a lab folder that is already there, and it refuses archives with unsafe paths or links. Logs are not edited: the next terminal logs to a new file.

### 1. Pwnbox → host (SCP)

Fill hostname and username from HTB **View instance details**. Path is filled after you create the archive. Run this **on the PC**, then type the instance password. No space after `host:`.

Command Prompt:

```text
scp USERNAME@htb-xxxxx.htb-cloud.com:/full/path/to/file.zip %USERPROFILE%\Downloads\
```

PowerShell:

```text
scp USERNAME@htb-xxxxx.htb-cloud.com:/full/path/to/file.zip $env:USERPROFILE\Downloads\
```

### 2. Encrypted 7z (not SCP)

Set a password in Status and click **Create encrypted 7z**. Then open [wormhole.app](https://wormhole.app), upload the `.7z`, and share it for **one download**. Do not use the SCP box for this path.

### 3. Personal VM

Shared folder or drag-and-drop instead of SCP.

---

## `$ .\htb.cmd` · Windows HTB labs

```powershell
cd htb-helper-v2
.\install.ps1
.\htb.cmd
```

Session logging uses a captured `cmd.exe` session (not `Start-Transcript`, which drops `ping.exe` / `ipconfig.exe` / `tracert.exe` output). `install.ps1` adds a Start Menu shortcut with **Ctrl+Alt+H**. The first window stays with the GUI; a second window titled **HTB Helper — type here (session.log)** is the logged shell.

---

## `$ ./htb --cli` · Original CLI

`htb_helper.py` is still the capture engine and the numbered menu:

```bash
./htb --cli
python3 htb_app_lib/htb_helper.py
python3 htb_app_lib/htb_helper.py --check
```

Menu **14** shows the current machine name and workspace, lets you rename this lab (machine / IP / port), switch to an existing folder under `machines/`, or start a **new** machine (new workspace; the old one stays). Renaming only the `machines/` folder does not update the GUI until `machine_json/metadata.json` is edited (or you use this menu or Lab details). While a logged session is active, workspace moves are blocked until you exit the menu and run `./htb --cli` again.

---

## `$ git pull` · Updating without losing lab data

`machines/` (your notes, logs, evidence, report) and `htb_app_lib/config.json` are **not** in git. Pulling will not delete them.

```bash
cd htb-helper-v2
# 1. Stop the helper: type exit in the logged terminal, then Ctrl+C
git stash          # only if git says you have local edits
git pull
./htb              # pick the same lab on the start screen
```

If `git pull` complains about local files, `git stash` then `git pull` then `git stash pop`. Your lab folders stay on disk either way.

---

## `$ git checkout dev` · Students and the dev copy

Students clone once and stay on `main`. The update steps are in [docs/htb-update10-22.md](docs/htb-update10-22.md). The terminal and the Status tab say when a newer release exists, and they print the exact `git pull --ff-only` command. `./htb --no-update-check` skips that lookup.

The test copy is a second folder on the `dev` branch. Its terminal says `Dev build v2.1.0 (dev @ abc1234)` and `Latest student release: vX.Y.Z`. It does not tell you to pull `main` over the test copy. Day to day, `git pull` inside the dev folder stays on `dev`.

```bash
git clone https://github.com/JxDog72/htb-helper-v2.git htb-helper-dev
cd htb-helper-dev
git checkout dev
./htb
```

Do not delete either folder. `machines/`, notes, logs, and `config.json` are not in git.

To try a change without touching anything, add `--no-save` (or `--nosave`) to any start command, for example `./htb --gui-only --no-save` or `.\htb.cmd --gui-only --no-save`. The helper copies `config.json` and your existing labs (up to 200 MB) into a temporary folder and works there. Nothing in the clone changes, no `__pycache__` is left behind, update checks are skipped, and settings changes in the browser last only until that tab closes. The header shows **Test · not saved**. The temporary folder is deleted when you stop with Ctrl+C or close the window. Do not use it for a real lab: the work is thrown away.

The approved-lab list stays in `labs/approved_labs.json`. The in-app lab checker is not shown in this release.

See [docs/RELEASING.md](docs/RELEASING.md) before putting a build on `main` for students. Changes are listed in [docs/CHANGELOG.md](docs/CHANGELOG.md).

App source lives in `htb_app_lib/`. `README.md` stays in this directory. README images live in `docs/readme/`.

Optional hotkey: Parrot keyboard settings → custom shortcut → command `~/htb-helper-v2/htb` → `Ctrl+Alt+H`.

---

<a id="troubleshooting"></a>
## `$ pkill` · If localhost:8765 will not stop

Start with `./htb` in a terminal. Type `exit` in the logged shell, then Ctrl+C in that same window.

Clicking the `htb` file in a file manager can start the page with no terminal. `http://127.0.0.1:8765/` stays up until you stop the process. On Linux, from any terminal:

```bash
pkill -f htb_app.py
```

Refresh the browser. If the page does not load, it is stopped. The helper may use ports 8765–8784. If the address bar shows a different port:

```bash
fuser -k 8765/tcp
```

On Windows, Ctrl+C in the `htb.cmd` window, or close that window.

If the GUI shows a red **HTB Helper isn't responding** bar, its terminal was closed or the VM lost its connection. Press **Copy unsaved notes**, start `./htb` again, and reload.

---

## Important

Data-collection aid only. It does not exploit anything or decide what to attack. Authorized HTB Enterprise targets only. Follow the research team's instructions. Keep failed attempts — they are study data.

---

<a id="license"></a>
## License and disclaimer

MIT License — see [`LICENSE`](LICENSE).

HTB Helper is provided **as is**, with **no warranty**. The author (JxDog72) is not liable for any claim, damage, data loss, or other liability arising from use of the software. Use it only on systems you are authorized to test (HTB Enterprise labs for this study). Misuse, attacks, or out-of-scope scanning are your responsibility.

<p align="center"><sub>HTB Helper v2 by <a href="https://github.com/JxDog72">@JxDog72</a> · original CLI by <a href="https://github.com/tjoliveros25">@tjoliveros25</a> · Intelligent Systems Lab, Fayetteville State University</sub></p>
