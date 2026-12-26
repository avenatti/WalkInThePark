#!/usr/bin/env python3

""" 
-----------------------------------------------------------------------------------------------
Walk in the Park (WitP) v1.03 - Demo & Usage Examples
-----------------------------------------------------------------------------------------------
Walk in the Park (WitP) is provided by Bernard Avenatti under the MIT License agreement.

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
Change Log:
2026.12.26 - Implement Examples 1-4 (QWERTY walks, streaming rainbow table generation,
             shifted complexity walks, and PIN pad walks) using updated witp v1.03 API.
2022.01.31 - Created version 1.02
-----------------------------------------------------------------------------------------------
"""

import witp


def main() -> None:
    # Load keyboard and PIN pad layouts
    qwerty_keys = witp.read_csv_into_dataframe("keyboard_qwerty.csv")
    pin_keys = witp.read_csv_into_dataframe("pin_1of12.csv")

    # =============================
    # EXAMPLE 1 - Generate Password
    #             Walks
    # =============================
    print("=== EXAMPLE 1: QWERTY Password Walks (starts with '1', len 10-18) ===")
    criteria_1 = (
        witp.PasswordCriteriaBuilder()
        .set_min_length(10)
        .set_max_length(18)
        .build()
    )
    hints_1 = witp.PasswordKnownsBuilder().set_pass(["1"]).build()

    walks_1 = witp.generate_keyboard_walks(
        qwerty_keys,
        criteria=criteria_1,
        knowns=hints_1,
        include_shifted=False,
        max_turns=1,
    )
    print(f"Generated {len(walks_1)} walks. Sample: {walks_1[:5]}\n")

    # =============================
    # EXAMPLE 2 - Create Rainbow
    #             Walks
    # =============================
    print("=== EXAMPLE 2: Streaming Rainbow Table (SHA-256) ===")
    criteria_2 = (
        witp.PasswordCriteriaBuilder()
        .set_min_length(8)
        .set_max_length(12)
        .build()
    )
    hints_2 = witp.PasswordKnownsBuilder().set_pass(["q"]).build()

    # Stream directly into hash_walks without holding everything in memory
    walk_stream = witp.iter_keyboard_walks(
        qwerty_keys,
        criteria=criteria_2,
        knowns=hints_2,
        include_shifted=False,
        max_turns=1,
    )
    witp.hash_walks(walk_stream, output_path="qwerty_rainbow.csv", algorithm="sha256")
    print("Saved rainbow table to 'qwerty_rainbow.csv'\n")

    # =============================
    # EXAMPLE 3 - Shifted Password
    #             Walks
    # =============================
    print("=== EXAMPLE 3: Shifted Complexity Walks (Upper + Lower + Number + Special) ===")
    criteria_3 = (
        witp.PasswordCriteriaBuilder()
        .set_min_length(8)
        .set_max_length(12)
        .set_req_upper(1)
        .set_req_lower(1)
        .set_req_numbers(1)
        .set_req_special(1)
        .build()
    )
    hints_3 = witp.PasswordKnownsBuilder().set_pass(["!"]).build()

    walks_3 = witp.generate_keyboard_walks(
        qwerty_keys,
        criteria=criteria_3,
        knowns=hints_3,
        include_shifted=True,
        max_turns=1,
    )
    print(f"Generated {len(walks_3)} complex shifted walks. Sample: {walks_3[:5]}\n")

    # =============================
    # EXAMPLE 4 - Generate PIN Walk
    # =============================
    print("=== EXAMPLE 4: PIN Pad Walks (4-6 digits, starts with '1', ends with '0') ===")
    criteria_4 = (
        witp.PasswordCriteriaBuilder()
        .set_min_length(4)
        .set_max_length(6)
        .build()
    )
    hints_4 = witp.PasswordKnownsBuilder().set_pass(["1", "0"]).build()

    pin_walks = witp.generate_keyboard_walks(
        pin_keys,
        criteria=criteria_4,
        knowns=hints_4,
        allow_revisit=False,
    )
    print(f"Generated {len(pin_walks)} PIN walks. Sample: {pin_walks[:10]}")


if __name__ == "__main__":
    main()
