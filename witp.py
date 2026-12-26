#!/usr/bin/env python3

""" 
-----------------------------------------------------------------------------------------------
Walk in the Park (WitP) v1.03 - Input a keypad press options and nearest neighbors
-----------------------------------------------------------------------------------------------
WitP is provided by Bernard Avenatti under the MIT License agreement.

Bernard Avenatti
https://www.linkedin.com/in/avenatti/

Copyright (c) 2022 Bernard Avenatti.  All rights reserved.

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
    generate_keyboard_walks
    hash_walks
    read_csv_into_dataframe
-----------------------------------------------------------------------------------------------
Change Log:
2026.12.26 - Fix np.nan function-call bugs and operator precedence in PasswordKnowns filtering;
             move criteria/knowns fields to instance attributes; add build_adjacency_map() to
             support both directional QWERTY CSVs and 'key,neighbors' PIN pad CSVs; implement
             DFS walk traversal with early complexity pruning, turn limits, streaming generator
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


class PasswordCriteria:
    """Structure to hold requirements about passwords."""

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
    """Construct password criteria object."""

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
    """Structure to hold any known characters in the password."""

    def __init__(self):
        self.password: Optional[Iterable[Optional[str]]] = None


class PasswordKnownsBuilder:
    """Construct password knowns object."""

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


def build_adjacency_map(
    keys: pd.DataFrame, include_shifted: bool = True
) -> dict[str, dict[str, str]]:
    """
    Normalize either a directional QWERTY DataFrame or a 'key,neighbors' PIN pad
    DataFrame into a unified graph: { key: { direction_label: neighbor_key } }.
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

        for d in unshifted_dirs:
            val = str(row.get(d, "")).replace("U+0020", " ")
            if val:
                adj[k][d] = val
                if include_shifted and s:
                    adj[s][d] = val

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
    max_turns: Optional[int] = 2,
    allow_revisit: bool = False,
) -> Iterator[str]:
    """
    Lazily yield keyboard or PIN pad walk candidates matching criteria and knowns.

    Args:
        keys: DataFrame loaded via read_csv_into_dataframe().
        criteria: Optional PasswordCriteria constraints.
        knowns: Optional PasswordKnowns start/end hints.
        include_shifted: Whether to include shifted key transitions (QWERTY only).
        max_turns: Max directional changes allowed per walk (None for unlimited).
        allow_revisit: Whether a walk can step back onto an already-visited key.
    """
    criteria = criteria or PasswordCriteria()
    min_len = criteria.min_length if (isinstance(criteria.min_length, int) and criteria.min_length > 0) else 4
    max_len = criteria.max_length if (isinstance(criteria.max_length, int) and criteria.max_length >= min_len) else max(min_len, 12)
    omitted = set(criteria.omitted) if criteria.omitted is not None else set()

    adj = build_adjacency_map(keys, include_shifted=include_shifted)

    start_char: Optional[str] = None
    end_char: Optional[str] = None
    if knowns is not None and knowns.password is not None:
        pw_hints = list(knowns.password)
        if len(pw_hints) >= 1 and pw_hints[0] is not None:
            start_char = str(pw_hints[0])
        if len(pw_hints) >= 2 and pw_hints[1] is not None:
            end_char = str(pw_hints[1])

    start_keys = [start_char] if start_char is not None else list(adj.keys())

    def meets_criteria(candidate: str) -> bool:
        if len(candidate) < min_len:
            return False
        if end_char is not None and candidate[-1] != end_char:
            return False
        if criteria.req_numbers and sum(c.isdigit() for c in candidate) < criteria.req_numbers:
            return False
        if criteria.req_upper and sum(c.isupper() for c in candidate) < criteria.req_upper:
            return False
        if criteria.req_lower and sum(c.islower() for c in candidate) < criteria.req_lower:
            return False
        if criteria.req_special and sum(not c.isalnum() for c in candidate) < criteria.req_special:
            return False
        return True

    def can_still_meet_criteria(path: list[str]) -> bool:
        remaining = max_len - len(path)
        if criteria.req_numbers:
            deficit = criteria.req_numbers - sum(c.isdigit() for c in path)
            if deficit > remaining:
                return False
        if criteria.req_upper:
            deficit = criteria.req_upper - sum(c.isupper() for c in path)
            if deficit > remaining:
                return False
        if criteria.req_lower:
            deficit = criteria.req_lower - sum(c.islower() for c in path)
            if deficit > remaining:
