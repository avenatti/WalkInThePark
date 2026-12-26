<p align="center">
  <img src="img/witp-whippet.png" width="800" alt="WitP Application Architecture and Data Flow">
</p>

# WalkInThePark (WitP)

---

## Author & License

**Bernard Avenatti**  
LinkedIn: https://www.linkedin.com/in/avenatti/

Provided under the **MIT License**. Copyright (c) 2022–2026 Bernard Avenatti.

---

**Walk in the Park (WitP)** is a spatial password-policy research tool designed to identify physically predictable keyboard patterns that conventional password complexity requirements may fail to detect. Its outputs support the development of password denylists and improved password-strength assessment mechanisms.

Instead of relying solely on static wordlists or brute-force permutations, WitP models keyboards and keypads as spatial adjacency graphs—allowing you to generate realistic geometric walks (straight lines, diagonals, snake zig-zags, two-hand mirrored patterns, double-taps, and shifted variants) constrained by password policy rules and known characters.

---

## Research Objective

WitP investigates physical key predictability that length and character-composition checks can miss. Synthetic samples support defensive denylist development and spatial password-strength research; they are not exhaustive denylists or substitutes for compromised-password screening.

**Version:** 1.05 (research prototype).

## Features

- **Unified Spatial Graph Engine (`witp.py`):** Automatically normalizes both directional keyboard layouts (QWERTY and Dvorak) (`NW`, `NE`, `E`, `SE`, `SW`, `W` + shifted `NWs`–`Ws`) and compact PIN pad adjacency lists (`key,neighbors`).
- **Ergonomic & Pattern-Based Walk Generators:**
  - **Standard DFS Walks (`iter_keyboard_walks`):** Straight-line and bounded-turn (`max_turns`) walks with Shift-aware compass tracking.
  - **First-Key Shifted Walks (`first_shift_only`):** Requires `Shift` on the first physical key (e.g., `!qaz2wsx`, `Qazwsxedc`) and walks unshifted afterward.
  - **Repeat-Tap Walks (`repeat_tap`):** Repeats each physical key N times per step (e.g., `11223344`, `qqwweerr`).
  - **Snake / Zig-Zag Walks (`iter_snake_walks`):** Boustrophedon row-sweeps (`1234567890poiuytrewq`) and diagonal sawtooth zig-zags (`qazwsxedc`).
  - **Two-Hand Mirrored Walks (`iter_mirrored_walks`):** Symmetric inward and outward keystrokes across both hands (`qpwoeiruty`, `1029384756`).
- **Policy & Complexity Filtering (`PasswordCriteriaBuilder`):** Filter and prune candidates early using `min_length`, `max_length`, `req_upper`, `req_lower`, `req_numbers`, `req_special`, and `omitted` keys.
- **Known-Character Hints (`PasswordKnownsBuilder`):** Constrain walks by a known starting character, ending character, or both.
- **Streaming and legacy hash lookup export:** Generator interfaces support streaming; some legacy workflows materialize lists. Plaintext/digest CSV exports are precomputed hash lookup tables, not rainbow tables. CSV serialization remains under review.
- **Bounded revisit modes:** The synthetic policy-sampling interface distinguishes physical-key identity, character identity, and unrestricted revisits. The underlying legacy engine retains its Boolean revisit parameter.

---

## Project Structure

- **`witp.py`**: Core graph engine, criteria/hint builders, spatial walk generators, and hash streamer.
- **`readkeys.py`**: Strict-string CSV loader and spacebar normalizer.
- **`run.py`**: Eight legacy preset routines, the `WORKFLOWS` registry, and a bounded policy-sampling wrapper.
- **`cli.py`**: Command-line parser supporting preset modes and custom flags.
- **Layout CSVs**: Five physical keymaps in the repo root—`keyboard_qwerty.csv` (48-key default), `keyboard_dvorak.csv` (48-key Dvorak), `pin_1of12.csv` (10-digit phone/ATM keypad), `numpad_pc_std10.csv` (10-digit desktop numpad), and `numpad_pc_full.csv` (15-key numpad with operators).

<p align="center">
  <img src="img/witp.svg" width="600" alt="WitP Application Architecture and Data Flow">
</p>

---

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/avenatti/WalkInThePark.git
cd WalkInThePark
```

### 2. Install Dependencies

Python 3.10 or later is recommended. Install the required Python packages:

```bash
pip install pandas numpy
```

### 3. Verify the Installation

Confirm the installed version:

```bash
python cli.py --version
```

Expected output:

```text
Walk in the Park (WitP) v1.05
```

### 4. Explore the Command-Line Interface

Display the available configuration and output options:

```bash
python cli.py --help
```

WitP supports configurable physical layouts, password complexity criteria, spatial traversal patterns, revisit restrictions, and output destinations for defensive password-policy research.

### 5. Select a Physical Layout

WitP includes five physical layout definitions:

| Layout | File | Physical Layout |
|---|---|---|
| US QWERTY keyboard (default) | `keyboard_qwerty.csv` | <img src="img/keyboard_qwerty.png" width="400" alt="QWERTY keyboard"> |
| US Dvorak keyboard | `keyboard_dvorak.csv` | <img src="img/keyboard_dvorak.png" width="400" alt="Dvorak keyboard"> |
| Telephone PIN pad | `pin_1of12.csv` | <img src="img/PIN.png" width="150" alt="Telephone PIN pad"> |
| Standard PC numeric keypad | `numpad_pc_std10.csv` | <img src="img/numpad_pcstd10.png" width="150" alt="Standard PC numeric keypad"> |
| Full PC numeric keypad | `numpad_pc_full.csv` | <img src="img/numpad_pcfull.png" width="150" alt="Full PC numeric keypad"> |

Custom physical layouts can also be defined using the supported CSV schemas.

### 6. Understand and Configure the Output

WitP supports three methods of handling research results:

| Output Method | Description |
|---|---|
| Console | Displays generated samples and a summary count. |
| Memory | Returns results through Python lists or generators. |
| File | Saves generated results to a specified text file. |

#### Output Configuration

| Argument | Description | Default |
|---|---|---|
| `-o`, `--output` | Specifies the destination output file. | `None` |
| `--preview` | Maximum number of samples displayed in the console. | `15` |
| `--limit` | Maximum number of records produced by the custom CLI. | `1000` effective limit |

#### Example A: Print Results to the Console

Run WitP with its default settings to display up to 15 samples:

```bash
python cli.py
```

#### Example B: Write Results to a File

Use the `--output` argument to save a small research sample to a text file:

```bash
python cli.py --output results.txt --limit 15
```

Results are written as UTF-8 plaintext, with one record per line. The file is saved in the current working directory unless another path is specified.

By default, no output file is created. Existing output files are protected against overwriting.


---

## Usage and Interface Status

The current custom CLI supports bounded synthetic policy testing. Its output is a sample for research, not a complete denylist. Custom samples are limited to 32 characters and 1,000 records; stdout previews default to 15 records. File output creates a new file and does not overwrite an existing file.

The eight legacy presets remain registered in `run.py`. They are separate from the bounded custom interface and do not uniformly inherit its limits or validation. The legacy identifier `rainbow` refers to a precomputed hash lookup export, not a true rainbow table. Legacy workflows are not the recommended interface for bounded policy testing.

### Revisit semantics

| Mode | Meaning |
| --- | --- |
| `physical` | A physical key and its shifted variant share one identity. |
| `character` | Shifted and unshifted characters have distinct identities (default). |
| `unrestricted` | Revisit restrictions are disabled. |

Consecutive repeat taps count as a single visit in the bounded standard sampling interface. Physical-mode filtering is applied to a bounded source sample and can return fewer records than requested. The legacy core API has not undergone a complete revisit-mode replacement.

### Configuration constraints

- Custom known-character hints and hash export are unavailable.
- First-shift and general shifted operation are mutually exclusive in the custom CLI.
- First-shift requires a layout with distinct shifted keys. An incompatible starting hint is rejected by the core validation.
- First-shift, repeat-tap, nondefault revisit and turn controls are specific to standard traversal. Mirrored traversal does not support shifted operation in the custom CLI.
- First-shift combined with repeat taps still needs a documented decision about physical-key versus character semantics.

### Python API status

`iter_policy_samples()` is the bounded standard policy-sampling interface; `run_policy_samples()` wraps it in `run.py`. The older traversal functions remain available internally and retain legacy configuration semantics. The bounded interface does not accept known-character hints or hash export. Consult the source docstrings for the current interface contract.

---

## Available Physical Layouts & Custom CSV Formats

WitP ships with five physical layout CSVs representing PIN pads, keyboards, etc. Feel free to add custom layouts using either of two schemas.

### Included Layout Files

| File | Default In | Schema | Physical Layout Represented |
| :--- | :--- | :--- | :--- |
| `keyboard_qwerty.csv` | **`cli.py` (default `-l`)** & `run.py` (`qwerty`, `rainbow`, `shifted`, `first_shift`, `snake`, `repeats`, `mirrored`) | Directional (20-col) | **Standard US QWERTY Keyboard (48 keys):** Full alphanumeric, symbol, and spacebar layout (`1234567890-=` / `qwertyuiop[]\` / `asdfghjkl;'` / `zxcvbnm,./`), mapping both unshifted and shifted physical neighbors. |
| `keyboard_dvorak.csv` | Optional (`-l keyboard_dvorak.csv`) | Directional (20-col) | **Standard US Dvorak Keyboard (48 keys):** Ergonomic Dvorak key arrangement (`1234567890[]` / `',.pyfgcrl/=\` / `aoeuidhtns_` / `;qjkxbmwvz`), capturing Dvorak-specific horizontal and diagonal walks (`aoeu`, `',.p`, `htns`). |
| `pin_1of12.csv` | **`run.py` (`pin` mode)** | Adjacency List | **Telephone / ATM Keypad (10 digits):** Standard 12-key phone/ATM grid (`1–2–3` on the top row, `4–5–6` middle, `7–8–9` bottom, and `0` centered below `8`, excluding `*` and `#`). |
| `numpad_pc_std10.csv` | Optional (`-l numpad_pc_std10.csv`) | Adjacency List | **PC Numeric Keypad — Digits Only (10 digits):** Vertically inverted desktop keyboard numpad (`7–8–9` on the top row, `4–5–6` middle, `1–2–3` bottom, and `0` below `1–2–3`). |
| `numpad_pc_full.csv` | Optional (`-l numpad_pc_full.csv`) | Adjacency List | **Full PC Numeric Keypad (15 keys):** Complete desktop numpad including `0–9` plus surrounding arithmetic and decimal keys (`/`, `*`, `-`, `+`, and `.`). |

### Supported CSV Schemas

1. **Directional Layout (`keyboard_qwerty.csv`, `keyboard_dvorak.csv`):**
   ```text
   key,s,NW,NE,E,SE,SW,W,NWs,NEs,Es,SEs,SWs,Ws,NWl,NEl,El,SEl,SWl,Wl
   ```
   Maps each physical key (`key`) and its shifted character (`s`) to its six compass neighbors (`NW`–`W`), shifted compass neighbors (`NWs`–`Ws`), and straight-line boundary hop counts (`NWl`–`Wl`).

2. **Adjacency List (`pin_1of12.csv`, `numpad_pc_std10.csv`, `numpad_pc_full.csv`):**
   ```text
   key,neighbors
   ```
   Maps each key to an unseparated string of all directly adjacent keys (e.g., `1,254`).
