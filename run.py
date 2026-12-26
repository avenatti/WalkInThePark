#!/usr/bin/env python3

""" 
-----------------------------------------------------------------------------------------------
Walk in the Park (WitP) v1.05 - Preset Walk Workflows (run.py)
-----------------------------------------------------------------------------------------------
Walk in the Park (WitP) is provided by Bernard Avenatti under the MIT License agreement.

Bernard Avenatti
https://www.linkedin.com/in/avenatti/

Copyright (c) 2022-2026 Bernard Avenatti.  All rights reserved.

Permission is hereby granted, free of charge, to any person obtaining a copy of this software 
and associated documentation files (the "Software"), to deal in the Software without restriction,
including without limitation the rights to use, copy, modify, merge, publish, distribute, 
sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is 
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or 
substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT 
NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND 
NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, 
DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, 
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
-----------------------------------------------------------------------------------------------
Functions:
    run_qwerty_walks
    run_rainbow_table
    run_shifted_walks
    run_first_shift_walks
    run_snake_walks
    run_repeat_walks
    run_mirrored_walks
    run_pin_walks

Constants:
    WORKFLOWS
-----------------------------------------------------------------------------------------------
Change Log:
2026.12.26 - Add bounded policy sample workflow with revisit configuration.
2026.12.26 - Add preset workflow functions and CLI registry entries for first_shift, snake,
             repeats, and mirrored modes (v1.05).
2026.12.26 - Rename demo.py to run.py and refactor preset workflows into callable functions
             with a WORKFLOWS registry for cli.py integration (v1.04).
2026.12.26 - Implement Examples 1-4 (QWERTY walks, streaming rainbow table generation,
             shifted complexity walks, and PIN pad walks) using updated witp v1.03 API.
2022.01.31 - Created version 1.02
-----------------------------------------------------------------------------------------------
"""

from typing import Any
import numpy as np
import witp


# =============================
# MODE 1 - Standard QWERTY
#          Password Walks
# =============================
def run_qwerty_walks(layout_path: str = "keyboard_qwerty.csv") -> list[str]:
    """Generate unshifted QWERTY keyboard walks (10-18 chars) starting with '1'."""
    keys = witp.read_csv_into_dataframe(layout_path)
    criteria = (
        witp.PasswordCriteriaBuilder()
        .set_min_length(10)
        .set_max_length(18)
        .build()
    )
    hints = witp.PasswordKnownsBuilder().set_pass(np.array(["1"])).build()
    walks = witp.generate_keyboard_walks(
        keys, criteria, hints, include_shifted=False, max_turns=1
    )
    print(f"[QWERTY Walks] Generated {len(walks)} walks. Sample: {walks[:5]}")
    return walks


# =============================
# MODE 2 - Rainbow Table
#          Generator
# =============================
def run_rainbow_table(
    layout_path: str = "keyboard_qwerty.csv",
    output_path: str = "qwerty_rainbow.csv",
    algorithm: str = "sha256",
) -> None:
    """Stream unshifted QWERTY walks (8-12 chars, starting with 'q') into a hashed CSV rainbow table."""
    keys = witp.read_csv_into_dataframe(layout_path)
    criteria = (
        witp.PasswordCriteriaBuilder()
        .set_min_length(8)
        .set_max_length(12)
        .build()
    )
    hints = witp.PasswordKnownsBuilder().set_pass(np.array(["q"])).build()
    walk_stream = witp.iter_keyboard_walks(
        keys,
        criteria=criteria,
        knowns=hints,
        include_shifted=False,
        max_turns=1,
    )
    witp.hash_walks(walk_stream, output_path=output_path, algorithm=algorithm)
    print(f"[Rainbow Table] Saved {algorithm} hashes to '{output_path}'")


# =============================
# MODE 3 - Shifted Complexity
#          Password Walks
# =============================
def run_shifted_walks(layout_path: str = "keyboard_qwerty.csv") -> list[str]:
    """Generate shifted QWERTY walks (8-12 chars, starting with '!') requiring upper, lower, digit, and symbol."""
    keys = witp.read_csv_into_dataframe(layout_path)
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
    hints = witp.PasswordKnownsBuilder().set_pass(np.array(["!"])).build()
    walks = witp.generate_keyboard_walks(
        keys,
        criteria=criteria,
        knowns=hints,
        include_shifted=True,
        max_turns=1,
    )
    print(f"[Shifted Walks] Generated {len(walks)} complex walks. Sample: {walks[:5]}")
    return walks


# =============================
# MODE 4 - First-Key Shifted
#          Walks
# =============================
def run_first_shift_walks(layout_path: str = "keyboard_qwerty.csv") -> list[str]:
    """Generate walks holding Shift ONLY on the first key (e.g., '!qaz2wsx', 'Qazwsxedc') for 8-12 chars."""
    keys = witp.read_csv_into_dataframe(layout_path)
    criteria = (
        witp.PasswordCriteriaBuilder()
        .set_min_length(8)
        .set_max_length(12)
        .build()
    )
    walks = witp.generate_keyboard_walks(
        keys,
        criteria=criteria,
        include_shifted=False,
        first_shift_only=True,
        max_turns=1,
    )
    print(f"[First-Shift Walks] Generated {len(walks)} walks. Sample: {walks[:5]}")
    return walks


# =============================
# MODE 5 - Snake / Zig-Zag
#          Walks
# =============================
def run_snake_walks(layout_path: str = "keyboard_qwerty.csv") -> list[str]:
    """Generate boustrophedon row-sweeps and sawtooth zig-zag walks (8-20 chars, e.g., '1234567890poiuytrewq')."""
    keys = witp.read_csv_into_dataframe(layout_path)
    criteria = (
        witp.PasswordCriteriaBuilder()
        .set_min_length(8)
        .set_max_length(20)
        .build()
    )
    walks = list(witp.iter_snake_walks(keys, criteria=criteria))
    print(f"[Snake Walks] Generated {len(walks)} zig-zag walks. Sample: {walks[:5]}")
    return walks


# =============================
# MODE 6 - Double-Tap Repeat
#          Walks
# =============================
def run_repeat_walks(layout_path: str = "keyboard_qwerty.csv") -> list[str]:
    """Generate double-tap key walks (8-12 chars, e.g., '11223344', 'qqwweerr') with straight-line paths."""
    keys = witp.read_csv_into_dataframe(layout_path)
    criteria = (
        witp.PasswordCriteriaBuilder()
        .set_min_length(8)
        .set_max_length(12)
        .build()
    )
    walks = witp.generate_keyboard_walks(
        keys,
        criteria=criteria,
        include_shifted=False,
        repeat_tap=2,
        max_turns=0,
    )
    print(f"[Repeat Walks] Generated {len(walks)} double-tap walks. Sample: {walks[:5]}")
    return walks


# =============================
# MODE 7 - Two-Hand Mirrored
#          Walks
# =============================
def run_mirrored_walks(layout_path: str = "keyboard_qwerty.csv") -> list[str]:
    """Generate symmetric two-hand inward/outward walks (8-12 chars, e.g., 'qpwoeiruty', '1029384756')."""
    keys = witp.read_csv_into_dataframe(layout_path)
    criteria = (
        witp.PasswordCriteriaBuilder()
        .set_min_length(8)
        .set_max_length(12)
        .build()
    )
    walks = list(witp.iter_mirrored_walks(keys, criteria=criteria))
    print(f"[Mirrored Walks] Generated {len(walks)} symmetric walks. Sample: {walks[:5]}")
    return walks


# =============================
# MODE 8 - PIN Pad Walks
# =============================
def run_pin_walks(layout_path: str = "pin_1of12.csv") -> list[str]:
    """Generate 4-6 digit PIN pad walks starting on '1' and ending on '0' without revisiting keys."""
    keys = witp.read_csv_into_dataframe(layout_path)
    criteria = (
        witp.PasswordCriteriaBuilder()
        .set_min_length(4)
        .set_max_length(6)
        .build()
    )
    hints = witp.PasswordKnownsBuilder().set_pass(np.array(["1", "0"])).build()
    walks = witp.generate_keyboard_walks(
        keys, criteria, hints, allow_revisit=False
    )
    print(f"[PIN Walks] Generated {len(walks)} PIN walks. Sample: {walks[:10]}")
    return walks


# Registry of all preset workflows and descriptions exposed to cli.py
WORKFLOWS: dict[str, dict[str, Any]] = {
    "qwerty": {
        "func": run_qwerty_walks,
        "description": run_qwerty_walks.__doc__,
    },
    "rainbow": {
        "func": run_rainbow_table,
        "description": run_rainbow_table.__doc__,
    },
    "shifted": {
        "func": run_shifted_walks,
        "description": run_shifted_walks.__doc__,
    },
    "first_shift": {
        "func": run_first_shift_walks,
        "description": run_first_shift_walks.__doc__,
    },
    "snake": {
        "func": run_snake_walks,
        "description": run_snake_walks.__doc__,
    },
    "repeats": {
        "func": run_repeat_walks,
        "description": run_repeat_walks.__doc__,
    },
    "mirrored": {
        "func": run_mirrored_walks,
        "description": run_mirrored_walks.__doc__,
    },
    "pin": {
        "func": run_pin_walks,
        "description": run_pin_walks.__doc__,
    },
}


if __name__ == "__main__":
    for workflow in WORKFLOWS.values():
        workflow["func"]()


def run_policy_samples(keys, criteria, **options):
    """Return bounded synthetic policy samples using the selected revisit mode."""
    return witp.iter_policy_samples(keys, criteria, **options)
