# WalkInThePark (WitP)

---

## Author & License

**Bernard Avenatti**  
LinkedIn: https://www.linkedin.com/in/avenatti/

Provided under the **MIT License**. Copyright (c) 2022–2026 Bernard Avenatti.

---

**Walk in the Park** demonstrates a new way to build password dictionaries based on k-Nearest Neighbors (kNN) physical key layouts.

Instead of relying solely on static wordlists or brute-force permutations, WitP models keyboards and keypads as spatial adjacency graphs—allowing you to generate realistic geometric walks (straight lines, diagonals, snake zig-zags, two-hand mirrored patterns, double-taps, and shifted variants) constrained by password policy rules and known characters.

---

## Features

- **Unified Spatial Graph Engine (`witp.py`):** Automatically normalizes both directional QWERTY layouts (`NW`, `NE`, `E`, `SE`, `SW`, `W` + shifted `NWs`–`Ws`) and compact PIN pad adjacency lists (`key,neighbors`).
- **Ergonomic & Pattern-Based Walk Generators:**
  - **Standard DFS Walks (`iter_keyboard_walks`):** Straight-line and bounded-turn (`max_turns`) walks with Shift-aware compass tracking.
  - **First-Key Shifted Walks (`first_shift_only`):** Holds `Shift` only on the first key (e.g., `!qaz2wsx`, `Qazwsxedc`) and walks unshifted afterward.
  - **Repeat-Tap Walks (`repeat_tap`):** Repeats each physical key N times per step (e.g., `11223344`, `qqwweerr`).
  - **Snake / Zig-Zag Walks (`iter_snake_walks`):** Boustrophedon row-sweeps (`1234567890poiuytrewq`) and diagonal sawtooth zig-zags (`qazwsxedc`).
  - **Two-Hand Mirrored Walks (`iter_mirrored_walks`):** Symmetric inward and outward keystrokes across both hands (`qpwoeiruty`, `1029384756`).
- **Policy & Complexity Filtering (`PasswordCriteriaBuilder`):** Filter and prune candidates early using `min_length`, `max_length`, `req_upper`, `req_lower`, `req_numbers`, `req_special`, and `omitted` keys.
- **Known-Character Hints (`PasswordKnownsBuilder`):** Constrain walks by a known starting character, ending character, or both.
- **Memory-Safe Streaming & Rainbow Tables:** Lazily yields candidates via Python generators and streams plaintext/digest pairs directly to CSV via `hash_walks()`.

---

## Project Structure

| File | Description |
| :--- | :--- |
| `witp.py` | Core library: graph builder, builder classes (`PasswordCriteriaBuilder`, `PasswordKnownsBuilder`), spatial walk generators (`standard`, `snake`, `mirrored`), and rainbow table streamer. |
| `readkeys.py` | CSV loader (`read_keys`) with strict string preservation and spacebar normalization. |
| `run.py` | Pre-configured walk workflows (`qwerty`, `rainbow`, `shifted`, `first_shift`, `snake`, `repeats`, `mirrored`, `pin`) exposed as callable functions and a `WORKFLOWS` registry. |
| `cli.py` | `argparse` command-line interface supporting both `--mode` presets and custom walk/pattern/export flags. |
| `keyboard_qwerty.csv` | 48-key standard US QWERTY layout with unshifted/shifted neighbors and directional run lengths. |
| `pin_1of12.csv` | 10-digit telephone/ATM PIN pad adjacency map (`0`–`9`). |

---

## Installation

1. Clone your repository:
   ```bash
   git clone https://github.com/avenatti/WalkInThePark.git
   cd WalkInThePark
   ```
2. Install dependencies (`pandas` and `numpy`):
   ```bash
   pip install pandas numpy
   ```

---

## Usage

### Option A: Run Preset Workflows (`run.py` or `cli.py --mode`)

Run all 8 built-in workflows sequentially:
```bash
python run.py
```

Or run a specific preset mode via `cli.py`:
```bash
python cli.py --mode snake
python cli.py --mode all
```

#### Available Preset Modes (`run.WORKFLOWS`)

| Mode (`--mode`) | Description |
| :--- | :--- |
| `qwerty` | Unshifted QWERTY walks (`10–18` chars) starting with `'1'`. |
| `rainbow` | Streams unshifted QWERTY walks (`8–12` chars, starting with `'q'`) into `qwerty_rainbow.csv` (`SHA-256`). |
| `shifted` | Shifted QWERTY walks (`8–12` chars, starting with `'!'`) requiring uppercase, lowercase, digit, and special characters. |
| `first_shift` | Walks holding `Shift` **only** on the first key (e.g., `!qaz2wsx`, `Qazwsxedc`) for `8–12` chars. |
| `snake` | Boustrophedon row-sweeps and sawtooth zig-zag walks (`8–20` chars, e.g., `1234567890poiuytrewq`). |
| `repeats` | Straight-line double-tap key walks (`8–12` chars, e.g., `11223344`, `qqwweerr`). |
| `mirrored` | Symmetric two-hand inward/outward walks (`8–12` chars, e.g., `qpwoeiruty`, `1029384756`). |
| `pin` | `4–6` digit PIN pad walks on `pin_1of12.csv` starting on `'1'` and ending on `'0'` without revisiting keys. |

---

### Option B: Custom Command-Line Walks (`cli.py`)

**1. First-key-shifted walks (e.g., `!qaz2wsx`, `Qazwsxedc`):**
```bash
python cli.py --first-shift --min-len 8 --max-len 12 --max-turns 1
```

**2. Double-tap walks on a PIN pad (e.g., `112255`, `225588`):**
```bash
python cli.py --layout pin_1of12.csv --repeat-tap 2 --min-len 6 --max-len 6
```

**3. Snake zig-zag or two-hand mirrored walks exported to a wordlist:**
```bash
python cli.py --pattern snake --min-len 8 --max-len 16 -o snake_walks.txt
python cli.py --pattern mirrored --min-len 8 --max-len 12 -o mirrored_walks.txt
```

**4. Complex shifted walks saved to a wordlist file:**
```bash
python cli.py --shifted --start "!" --min-len 8 --max-len 12 \
  --req-upper 1 --req-lower 1 --req-numbers 1 --req-special 1 \
  -o shifted_walks.txt
```

**5. Stream a SHA-256 rainbow table starting from `q`:**
```bash
python cli.py --start q --min-len 8 --max-len 12 --hash sha256 -o qwerty_rainbow.csv
```

#### All `cli.py` Flags

| Flag | Description | Default |
| :--- | :--- | :--- |
| `-m`, `--mode` | Run a preset workflow (`qwerty`, `rainbow`, `shifted`, `first_shift`, `snake`, `repeats`, `mirrored`, `pin`, `all`) | `None` |
| `-l`, `--layout` | Path to layout CSV (`keyboard_qwerty.csv` or `pin_1of12.csv`) | `keyboard_qwerty.csv` |
| `--pattern` | Spatial traversal mode: `standard`, `snake`, or `mirrored` | `standard` |
| `--min-len` | Minimum walk length | `8` |
| `--max-len` | Maximum walk length | `12` |
| `--req-upper` | Minimum uppercase characters required | `0` |
| `--req-lower` | Minimum lowercase characters required | `0` |
| `--req-numbers` | Minimum numeric digits required | `0` |
| `--req-special` | Minimum special/symbol characters required | `0` |
| `--omit` | String of characters to exclude from traversal | `""` |
| `--start` | Known starting character | `None` |
| `--end` | Known ending character | `None` |
| `--shifted` | Allow shifted neighbor transitions throughout the walk (QWERTY only) | `False` |
| `--first-shift` | Hold `Shift` only on the first key, then walk unshifted | `False` |
| `--repeat-tap` | Repeat each physical key N times per step (e.g., `2` -> `11223344`) | `1` |
| `--max-turns` | Max compass direction changes per walk in `standard` mode (`-1` for unlimited) | `1` |
| `--allow-revisit` | Allow stepping back onto already-visited keys in `standard` mode | `False` |
| `-o`, `--output` | Output file path for wordlist or rainbow table | `None` (stdout preview) |
| `--hash` | Hash algorithm (`sha256`, `md5`, etc.) to export `walk,digest` CSV | `None` |
| `--limit` | Cap maximum number of generated walks | `None` |
| `--preview` | Number of sample walks printed to stdout when `-o` is not set | `15` |

---

### Option C: Python API

```python
import witp

# 1. Load keyboard layout
keys = witp.read_csv_into_dataframe("keyboard_qwerty.csv")

# 2. Define password policy criteria
criteria = (
    witp.PasswordCriteriaBuilder()
    .set_min_length(8)
    .set_max_length(12)
    .set_req_upper(1)
    .set_req_lower(1)
    .set_req_numbers(1)
    .set_req_special(1)
    .build()
)

# 3. Define known starting/ending characters
hints = witp.PasswordKnownsBuilder().set_pass(["!"]).build()

# 4. Generate standard walks (or use iter_snake_walks / iter_mirrored_walks)
walks = witp.generate_keyboard_walks(
    keys,
    criteria=criteria,
    knowns=hints,
    include_shifted=True,
    max_turns=1,
)
print(f"Generated {len(walks)} candidates: {walks[:5]}")
```

---

## Available Physical Layouts & Custom CSV Formats

WitP ships with five physical layout CSVs representing POIN pads, keyboards, etc. Feel free to add custom layouts using either of two schemas.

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



