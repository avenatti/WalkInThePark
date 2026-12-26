#!/usr/bin/env python3

""" 
-----------------------------------------------------------------------------------------------
Walk in the Park (WitP) v1.05 - Input a keypad press options and nearest neighbors
-----------------------------------------------------------------------------------------------
WitP is provided by Bernard Avenatti under the MIT License agreement.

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
Classes:
    PasswordCriteria
    PasswordCriteriaBuilder
    PasswordKnowns
    PasswordKnownsBuilder

Functions:
    build_adjacency_map
    iter_keyboard_walks
    iter_snake_walks
    iter_mirrored_walks
    generate_keyboard_walks
    hash_walks
    read_csv_into_dataframe
-----------------------------------------------------------------------------------------------
Change Log:
2026.12.26 - Validate first-shift configuration and reject incompatible layouts
             and starting-character hints; preserve bounded policy sample limits.
2026.12.26 - Add bounded synthetic sample revisit modes and physical-key mapping.
2026.12.26 - Correct repeat-tap maximum length enforcement in iter_keyboard_walks();
             reject oversized candidates before yielding and enforce both length boundaries.
2026.12.26 - Add four ergonomic walk patterns with detailed inline documentation:
             1) repeat_tap parameter on iter_keyboard_walks (e.g., 11223344, qqwweerr)
             2) first_shift_only parameter on iter_keyboard_walks (e.g., !qaz2wsx, Qazwsxedc)
             3) iter_snake_walks() for boustrophedon row/column zig-zags (e.g., 1234567890poiuytrewq)
             4) iter_mirrored_walks() for symmetric two-hand inward/outward walks (e.g., qpwoeiruty)
2026.12.26 - Fix Shift-toggle turn counting so pressing/releasing Shift along the same compass
             direction does not count as a directional turn; update author contact to LinkedIn.
2026.12.26 - Fix np.nan function-call bugs and operator precedence in PasswordKnowns filtering;
             move criteria/knowns fields to instance attributes; add build_adjacency_map() to
             support both directional QWERTY CSVs and 'key,neighbors' PIN pad CSVs; implement
             DFS walk traversal with early complexity pruning, streaming generator
             (iter_keyboard_walks), and streaming hash export (hash_walks).
2022.02.02 - Work on basic combinations logic generate_keyboard_walks
2022.02.01 - Create basic function for generating qwerty keyboard walks. Define classes for input (context) objects.
2022.01.31 - Created version 1.02
-----------------------------------------------------------------------------------------------
"""

import hashlib
from typing import Iterable, Iterator, Optional
import pandas as pd
import readkeys as rp

# Default symmetric anchor pairs for two-hand mirrored QWERTY walks:
# (left_start, right_start, left_step_dir, right_step_dir)
MIRRORED_ANCHORS: list[tuple[str, str, str, str]] = [
    ("1", "0", "E", "W"),     # Number row inward: 1029384756
    ("q", "p", "E", "W"),     # Top alpha row inward: qpwoeiruty
    ("a", ";", "E", "W"),     # Home row inward: a;sldkfjgh
    ("z", "/", "E", "W"),     # Bottom row inward: z/x.c,vmbn
    ("5", "6", "W", "E"),     # Number row outward: 5647382910
    ("t", "y", "W", "E"),     # Top alpha row outward: tyrueiwoqp
    ("g", "h", "W", "E"),     # Home row outward: ghfjdksla;
    ("b", "n", "W", "E"),     # Bottom row outward: bnvcm,x.z/
]


class PasswordCriteria:
    """Structure to hold length, complexity, and exclusion requirements for candidate passwords."""

    def __init__(self):
        self.criteria = None
        self.min_length: Optional[int] = None
        self.max_length: Optional[int] = None
        self.req_numbers: Optional[int] = None
        self.req_special: Optional[int] = None
        self.req_upper: Optional[int] = None
        self.req_lower: Optional[int] = None
        self.omitted: Optional[Iterable[str]] = None


class PasswordCriteriaBuilder:
    """Fluent builder for constructing a PasswordCriteria configuration object."""

    def __init__(self):
        self._passwordcriteria = PasswordCriteria()

    def set_min_length(self, min_length: int):
        self._passwordcriteria.min_length = min_length
        return self

    def set_max_length(self, max_length: int):
        self._passwordcriteria.max_length = max_length
        return self

    def set_req_numbers(self, req_numbers: int):
        self._passwordcriteria.req_numbers = req_numbers
        return self

    def set_req_special(self, req_special: int):
        self._passwordcriteria.req_special = req_special
        return self

    def set_req_upper(self, req_upper: int):
        self._passwordcriteria.req_upper = req_upper
        return self

    def set_req_lower(self, req_lower: int):
        self._passwordcriteria.req_lower = req_lower
        return self

    def set_omitted(self, omitted: Iterable[str]):
        self._passwordcriteria.omitted = omitted
        return self

    def build(self) -> PasswordCriteria:
        if self._passwordcriteria is None:
            raise ValueError("PasswordCriteria is empty. Please construct properly.")
        return self._passwordcriteria


class PasswordKnowns:
    """Structure to hold any known starting and/or ending characters in the password."""

    def __init__(self):
        self.password: Optional[Iterable[Optional[str]]] = None


class PasswordKnownsBuilder:
    """Fluent builder for constructing a PasswordKnowns hint object."""

    def __init__(self):
        self._passwordknowns = PasswordKnowns()

    def set_pass(self, password: Iterable[Optional[str]]):
        """
        Supports:
            Start and stop: ['start_value', 'stop_value']
            Stop only:      [None, 'stop_value']
            Start only:     ['start_value']
        """
        self._passwordknowns.password = password
        return self

    def build(self) -> PasswordKnowns:
        if self._passwordknowns is None:
            raise ValueError("PasswordKnowns is empty. Please construct properly.")
        return self._passwordknowns


def _extract_bounds_and_hints(
    criteria: Optional[PasswordCriteria],
    knowns: Optional[PasswordKnowns],
) -> tuple[int, int, set[str], Optional[str], Optional[str]]:
    """
    Extract normalized length bounds, omitted character set, and optional start/end hints
    from PasswordCriteria and PasswordKnowns objects.
    """
    criteria = criteria or PasswordCriteria()
    min_len = (
        criteria.min_length
        if (isinstance(criteria.min_length, int) and criteria.min_length > 0)
        else 4
    )
    max_len = (
        criteria.max_length
        if (isinstance(criteria.max_length, int) and criteria.max_length >= min_len)
        else max(min_len, 12)
    )
    omitted = set(criteria.omitted) if criteria.omitted is not None else set()

    start_char: Optional[str] = None
    end_char: Optional[str] = None
    if knowns is not None and knowns.password is not None:
        pw_hints = list(knowns.password)
        if len(pw_hints) >= 1 and pw_hints[0] is not None:
            start_char = str(pw_hints[0])
        if len(pw_hints) >= 2 and pw_hints[1] is not None:
            end_char = str(pw_hints[1])

    return min_len, max_len, omitted, start_char, end_char


def _meets_criteria(
    candidate: str,
    min_len: int,
    end_char: Optional[str],
    criteria: Optional[PasswordCriteria],
) -> bool:
    """Verify whether a completed candidate walk satisfies all length, boundary, and complexity rules."""
    if len(candidate) < min_len:
        return False
    if end_char is not None and candidate[-1] != end_char:
        return False
    if criteria is None:
        return True
    if criteria.req_numbers and sum(c.isdigit() for c in candidate) < criteria.req_numbers:
        return False
    if criteria.req_upper and sum(c.isupper() for c in candidate) < criteria.req_upper:
        return False
    if criteria.req_lower and sum(c.islower() for c in candidate) < criteria.req_lower:
        return False
    if criteria.req_special and sum(not c.isalnum() for c in candidate) < criteria.req_special:
        return False
    return True


def _can_still_meet_criteria(
    current_str: str,
    max_len: int,
    criteria: Optional[PasswordCriteria],
) -> bool:
    """
    Prune dead search branches early if remaining character slots cannot possibly satisfy
    unmet uppercase, lowercase, digit, or special character minimums.
    """
    if criteria is None:
        return True
    remaining = max_len - len(current_str)
    if criteria.req_numbers:
        if (criteria.req_numbers - sum(c.isdigit() for c in current_str)) > remaining:
            return False
    if criteria.req_upper:
        if (criteria.req_upper - sum(c.isupper() for c in current_str)) > remaining:
            return False
    if criteria.req_lower:
        if (criteria.req_lower - sum(c.islower() for c in current_str)) > remaining:
            return False
    if criteria.req_special:
        if (criteria.req_special - sum(not c.isalnum() for c in current_str)) > remaining:
            return False
    return True


def build_adjacency_map(
    keys: pd.DataFrame, include_shifted: bool = True
) -> dict[str, dict[str, str]]:
    """
    Normalize either a directional QWERTY DataFrame or a 'key,neighbors' PIN pad
    DataFrame into a unified spatial graph:
        { key_char: { direction_label: neighbor_char } }

    When `include_shifted=True` on a QWERTY DataFrame, both unshifted keys (`q`) and
    shifted keys (`Q`) are indexed as nodes so walks can transition freely between
    unshifted (`NW`..`W`) and shifted (`NWs`..`Ws`) neighbors.
    """
    adj: dict[str, dict[str, str]] = {}

    # Format 1: PIN pad / compact adjacency list ('key', 'neighbors')
    if list(keys.columns) == ["key", "neighbors"]:
        for _, row in keys.iterrows():
            k = str(row["key"])
            neighbors = str(row["neighbors"])
            adj[k] = {str(idx): ch for idx, ch in enumerate(neighbors)}
        return adj

    # Format 2: Directional QWERTY keyboard CSV
    unshifted_dirs = ["NW", "NE", "E", "SE", "SW", "W"]
    shifted_dirs = ["NWs", "NEs", "Es", "SEs", "SWs", "Ws"]

    for _, row in keys.iterrows():
        k = str(row.get("key", "")).replace("U+0020", " ")
        s = str(row.get("s", "")).replace("U+0020", " ")

        if not k:
            continue

        adj.setdefault(k, {})
        if include_shifted and s:
            adj.setdefault(s, {})

        # Map unshifted compass directions (NW, NE, E, SE, SW, W)
        for d in unshifted_dirs:
            val = str(row.get(d, "")).replace("U+0020", " ")
            if val:
                adj[k][d] = val
                if include_shifted and s:
                    adj[s][d] = val

        # Map shifted compass directions (NWs, NEs, Es, SEs, SWs, Ws)
        if include_shifted:
            for d in shifted_dirs:
                val = str(row.get(d, "")).replace("U+0020", " ")
                if val:
                    adj[k][d] = val
                    if s:
                        adj[s][d] = val

    return adj


def iter_keyboard_walks(
    keys: pd.DataFrame,
    criteria: Optional[PasswordCriteria] = None,
    knowns: Optional[PasswordKnowns] = None,
    include_shifted: bool = True,
    first_shift_only: bool = False,
    repeat_tap: int = 1,
    max_turns: Optional[int] = 2,
    allow_revisit: bool = False,
) -> Iterator[str]:
    """
    Lazily yield keyboard or PIN pad walk candidates matching criteria and knowns.

    Args:
        keys: DataFrame loaded via read_csv_into_dataframe().
        criteria: Optional PasswordCriteria constraints.
        knowns: Optional PasswordKnowns start/end hints.
        include_shifted: Allow shifted neighbors throughout the entire walk (QWERTY only).
        first_shift_only: Hold Shift ONLY on the first character (e.g., '!qaz2wsx', 'Qazwsxedc'),
                          then walk strictly along unshifted neighbors afterward.
        repeat_tap: Number of consecutive taps per physical key (e.g., 2 -> '11223344', 'qqwweerr').
        max_turns: Max compass direction changes allowed per walk (None for unlimited).
        allow_revisit: Whether a walk can step back onto an already-visited physical key.
    """
    if repeat_tap < 1:
        raise ValueError("repeat_tap must be at least 1.")

    min_len, max_len, omitted, start_char, end_char = _extract_bounds_and_hints(criteria, knowns)

    # For first_shift_only mode, build the graph with shifted keys enabled so shifted
    # starting nodes exist, but restrict subsequent transitions to unshifted directions only.
    build_with_shift = include_shifted or first_shift_only
    adj = build_adjacency_map(keys, include_shifted=build_with_shift)

    # Identify shifted symbols/uppercase characters when first_shift_only is active
    shifted_chars: set[str] = set()
    if first_shift_only and "s" in keys.columns:
        shifted_chars = {
            str(val).replace("U+0020", " ")
            for val in keys["s"]
            if str(val).strip() != ""
        }

    if first_shift_only:
        shifted_chars = {
            str(row["s"]).replace("U+0020", " ")
            for _, row in keys.iterrows()
            if "s" in keys.columns and pd.notna(row["s"])
            and str(row["s"]).strip()
            and str(row["s"]) != str(row["key"])
        }
        if not shifted_chars:
            raise ValueError("first_shift_only requires a layout with shifted keys.")
        if start_char is not None and start_char not in shifted_chars:
            raise ValueError("first_shift_only requires a shifted starting character.")

    # Determine valid starting keys
    if start_char is not None:
        start_keys = [start_char]
    elif first_shift_only and shifted_chars:
        # Start exclusively on shifted keys (e.g. '!', '@', 'Q', 'W')
        start_keys = [k for k in adj.keys() if k in shifted_chars]
    else:
        start_keys = list(adj.keys())

    def dfs(
        current_key: str,
        visited_keys: list[str],
        last_dir: Optional[str],
        turns: int,
    ) -> Iterator[str]:
        # Expand each visited key by `repeat_tap` (e.g. ['1', '2'] with repeat_tap=2 -> '1122')
        candidate = "".join(k * repeat_tap for k in visited_keys)

        # BUG-001: Reject oversized candidates before they can be yielded.
        if len(candidate) > max_len:
            return

        if min_len <= len(candidate) <= max_len:
            if _meets_criteria(candidate, min_len, end_char, criteria):
                yield candidate

        # Stop recursing if adding another `repeat_tap` block would exceed max_len
        if len(candidate) + repeat_tap > max_len or not _can_still_meet_criteria(candidate, max_len, criteria):
            return

        for direction, next_key in adj.get(current_key, {}).items():
            if not next_key or next_key in omitted:
                continue

            # In first_shift_only mode, disallow any shifted transitions after key #1
            if first_shift_only and direction.endswith("s"):
                continue

            if not allow_revisit and next_key in visited_keys:
                continue

            is_directional = not direction.isdigit()
            # Strip trailing 's' so toggling Shift mid-line doesn't burn a directional turn
            new_turns = turns + (
                1
                if (
                    is_directional
                    and last_dir is not None
                    and direction.rstrip("s") != last_dir.rstrip("s")
                )
                else 0
            )

            if max_turns is None or new_turns <= max_turns:
                visited_keys.append(next_key)
                yield from dfs(next_key, visited_keys, direction, new_turns)
                visited_keys.pop()

    for sk in start_keys:
        if sk in adj and sk not in omitted:
            yield from dfs(sk, [sk], None, 0)


def iter_snake_walks(
    keys: pd.DataFrame,
    criteria: Optional[PasswordCriteria] = None,
    knowns: Optional[PasswordKnowns] = None,
    include_shifted: bool = False,
) -> Iterator[str]:
    """
    Generate boustrophedon (zig-zag / snake) walks across rows or columns of a QWERTY layout:
      - Horizontal snake: sweeps East/West across a row, steps vertically (SE/SW/NE/NW) to an
        adjacent row, and reverses horizontal direction (e.g., '1234567890poiuytrewq', 'qazwsxedcrfvtgb').
      - Vertical zig-zag: alternates diagonal up/down columns (e.g., 'qazwsxedc', '1qaz2wsx3edc').
    """
    if list(keys.columns) == ["key", "neighbors"]:
        raise ValueError("iter_snake_walks requires a directional layout CSV (such as keyboard_qwerty.csv).")

    min_len, max_len, omitted, start_char, end_char = _extract_bounds_and_hints(criteria, knowns)
    adj = build_adjacency_map(keys, include_shifted=include_shifted)
    start_keys = [start_char] if start_char is not None else list(adj.keys())

    # 1. Row-sweep boustrophedon snake: E -> (SE or SW) -> W -> (SE or SW) -> E ...
    def sweep_rows(
        current_key: str,
        path: list[str],
        horiz_dir: str,
        vert_step_dirs: tuple[str, ...],
    ) -> Iterator[str]:
        candidate = "".join(path)
        if len(path) >= min_len and _meets_criteria(candidate, min_len, end_char, criteria):
            yield candidate
        if len(path) >= max_len or not _can_still_meet_criteria(candidate, max_len, criteria):
            return

        neighbors = adj.get(current_key, {})

        # Priority A: Continue sweeping horizontally in `horiz_dir`
        next_horiz = neighbors.get(horiz_dir)
        if next_horiz and next_horiz not in omitted and next_horiz not in path:
            path.append(next_horiz)
            yield from sweep_rows(next_horiz, path, horiz_dir, vert_step_dirs)
            path.pop()
        else:
            # Priority B: Hit row boundary -> step vertically and flip horizontal sweep direction (E <-> W)
            flipped_horiz = "W" if horiz_dir == "E" else "E"
            for v_dir in vert_step_dirs:
                next_vert = neighbors.get(v_dir)
                if next_vert and next_vert not in omitted and next_vert not in path:
                    path.append(next_vert)
                    yield from sweep_rows(next_vert, path, flipped_horiz, vert_step_dirs)
                    path.pop()

    # 2. Sawtooth column zig-zag: alternates two diagonal directions (e.g., SE -> NE -> SE -> NE)
    def sawtooth(
        current_key: str,
        path: list[str],
        dir_a: str,
        dir_b: str,
        use_a: bool,
    ) -> Iterator[str]:
        candidate = "".join(path)
        if len(path) >= min_len and _meets_criteria(candidate, min_len, end_char, criteria):
            yield candidate
        if len(path) >= max_len or not _can_still_meet_criteria(candidate, max_len, criteria):
            return

        step_dir = dir_a if use_a else dir_b
        next_key = adj.get(current_key, {}).get(step_dir)
        if next_key and next_key not in omitted and next_key not in path:
            path.append(next_key)
            yield from sawtooth(next_key, path, dir_a, dir_b, not use_a)
            path.pop()

    sawtooth_pairs = [
        ("SE", "NE"),
        ("SW", "NW"),
        ("NE", "SE"),
        ("NW", "SW"),
    ]

    for sk in start_keys:
        if sk not in adj or sk in omitted:
            continue

        for init_h in ("E", "W"):
            for v_pair in (("SE", "SW"), ("NE", "NW")):
                yield from sweep_rows(sk, [sk], init_h, v_pair)

        for dir_a, dir_b in sawtooth_pairs:
            yield from sawtooth(sk, [sk], dir_a, dir_b, True)


def iter_mirrored_walks(
    keys: pd.DataFrame,
    criteria: Optional[PasswordCriteria] = None,
    knowns: Optional[PasswordKnowns] = None,
    anchors: Optional[list[tuple[str, str, str, str]]] = None,
) -> Iterator[str]:
    """
    Generate two-hand mirrored walks where left and right hands move symmetrically
    inward or outward across the keyboard simultaneously:
      - Inward examples:  '1029384756', 'qpwoeiruty', 'a;sldkfjgh'
      - Outward examples: '5647382910', 'tyrueiwoqp', 'ghfjdksla;'
    """
    if list(keys.columns) == ["key", "neighbors"]:
        raise ValueError("iter_mirrored_walks requires a directional layout CSV (such as keyboard_qwerty.csv).")

    min_len, max_len, omitted, start_char, end_char = _extract_bounds_and_hints(criteria, knowns)
    adj = build_adjacency_map(keys, include_shifted=False)
    anchor_list = anchors if anchors is not None else MIRRORED_ANCHORS

    for left_start, right_start, left_dir, right_dir in anchor_list:
        if left_start not in adj or right_start not in adj:
            continue
        if left_start in omitted or right_start in omitted:
            continue
        if start_char is not None and left_start != start_char:
            continue

        l_curr: Optional[str] = left_start
        r_curr: Optional[str] = right_start
        path: list[str] = [left_start, right_start]

        while len(path) <= max_len:
            candidate = "".join(path)
            if len(candidate) >= min_len and _meets_criteria(candidate, min_len, end_char, criteria):
                yield candidate

            l_next = adj.get(l_curr, {}).get(left_dir) if l_curr else None
            if not l_next or l_next in omitted or l_next in path:
                break
            path.append(l_next)
            l_curr = l_next

            if len(path) <= max_len:
                cand_odd = "".join(path)
                if len(cand_odd) >= min_len and _meets_criteria(cand_odd, min_len, end_char, criteria):
                    yield cand_odd

            r_next = adj.get(r_curr, {}).get(right_dir) if r_curr else None
            if not r_next or r_next in omitted or r_next in path:
                break
            path.append(r_next)
            r_curr = r_next


def generate_keyboard_walks(
    keys: pd.DataFrame,
    criteria: Optional[PasswordCriteria] = None,
    knowns: Optional[PasswordKnowns] = None,
    include_shifted: bool = True,
    first_shift_only: bool = False,
    repeat_tap: int = 1,
    max_turns: Optional[int] = 2,
    allow_revisit: bool = False,
    output_file: Optional[str] = None,
) -> list[str]:
    """
    Generate keyboard or PIN pad walks as a list (and optionally write them to a file).
    """
    results: list[str] = []
    stream = iter_keyboard_walks(
        keys,
        criteria=criteria,
        knowns=knowns,
        include_shifted=include_shifted,
        first_shift_only=first_shift_only,
        repeat_tap=repeat_tap,
        max_turns=max_turns,
        allow_revisit=allow_revisit,
    )

    if output_file:
        with open(output_file, "w", encoding="utf-8") as fh:
            for walk in stream:
                fh.write(walk + "\n")
                results.append(walk)
    else:
        results = list(stream)
    return results


def hash_walks(
    walks: Iterable[str],
    output_path: str = "walk_rainbow.csv",
    algorithm: str = "sha256",
) -> None:
    """
    Stream walk candidates and write plaintext,hash pairs to disk without holding all hashes in RAM.
    """
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(f"walk,{algorithm}\n")
        for walk in walks:
            digest = hashlib.new(algorithm, walk.encode("utf-8")).hexdigest()
            fh.write(f"{walk},{digest}\n")


def export_hashcat_rules(
    walks: Iterable[str],
    output_path: str = "witp_walks.rule",
    mode: str = "append",
) -> int:
    """
    Stream walk candidates and write Hashcat rule lines (.rule) to disk.

    Args:
        walks: Iterable of walk strings (e.g., from iter_keyboard_walks).
        output_path: Destination .rule file path.
        mode: 'append' ($X), 'prepend' (^X in reverse order), or 'both'.

    Returns:
        int: Total number of Hashcat rule lines written.
    """
    if mode not in {"append", "prepend", "both"}:
        raise ValueError("mode must be 'append', 'prepend', or 'both'.")

    def _safe_rule(tokens: list[str]) -> str:
        line = " ".join(tokens)
        if line.startswith("#"):
            return ": " + line
        return line

    count = 0
    with open(output_path, "w", encoding="utf-8") as fh:
        for walk in walks:
            if not walk:
                continue
            if mode in {"append", "both"}:
                fh.write(_safe_rule([f"${ch}" for ch in walk]) + "\n")
                count += 1
            if mode in {"prepend", "both"}:
                fh.write(_safe_rule([f"^{ch}" for ch in reversed(walk)]) + "\n")
                count += 1
    return count


def read_csv_into_dataframe(filepath: str) -> pd.DataFrame:
    """
    Read CSV input representing an input device (keyboard or pinpad) into a DataFrame.
    """
    return rp.read_keys(rp.FileType.CSV, rp.PythonType.DATAFRAME, filepath)


# ENH-001: bounded synthetic policy-test interface.
from enum import Enum
from itertools import islice


class RevisitMode(str, Enum):
    PHYSICAL = "physical"
    CHARACTER = "character"
    UNRESTRICTED = "unrestricted"


def iter_policy_samples(keys, criteria, *, revisit_mode=RevisitMode.CHARACTER,
                        include_shifted=False, first_shift_only=False,
                        repeat_tap=1, max_turns=1, limit=1000):
    """Filter a bounded synthetic sample; repeat taps count as one visit.

    At most 1000 source records are examined. No known-character hints or hashes.
    Physical filtering may return fewer records than requested.
    """
    mode = RevisitMode(revisit_mode)
    if not 0 <= limit <= 1000:
        raise ValueError("limit must be between 0 and 1000")
    if not 1 <= criteria.min_length <= criteria.max_length <= 32:
        raise ValueError("sample lengths must be between 1 and 32")
    if repeat_tap < 1:
        raise ValueError("repeat_tap must be positive")
    identities = {}
    for _, row in keys.iterrows():
        key = str(row['key']).replace('U+0020', ' ')
        shifted = str(row.get('s', '')).replace('U+0020', ' ')
        identities[key] = key
        if shifted:
            identities[shifted] = key
    source = iter_keyboard_walks(keys, criteria=criteria,
        include_shifted=include_shifted, first_shift_only=first_shift_only,
        repeat_tap=repeat_tap, max_turns=max_turns,
        allow_revisit=mode is RevisitMode.UNRESTRICTED)
    for sample in islice(source, limit):
        if mode is RevisitMode.PHYSICAL:
            visits = [identities.get(c, c) for c in sample[::repeat_tap]]
            if len(visits) != len(set(visits)):
                continue
        yield sample
