#!/usr/bin/env python3

""" 
-----------------------------------------------------------------------------------------------
Walk in the Park (WitP) v1.04 - Command-Line Interface (cli.py)
-----------------------------------------------------------------------------------------------
Walk in the Park (WitP) is provided by Bernard Avenatti under the MIT License agreement.

Bernard Avenatti
https://linkedin.com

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
Change Log:
2026.12.26 - Create standalone cli.py entrypoint with argparse flags for layouts, password
             criteria, known start/end hints, traversal limits, wordlist export, and hashing.
-----------------------------------------------------------------------------------------------
"""

import argparse
import hashlib
from itertools import islice
import sys
from run import WORKFLOWS
import witp


def build_epilog() -> str:
    mode_lines = "\n".join(
        f"  {name:<10} {meta['description']}" for name, meta in WORKFLOWS.items()
    )
    return f"""preset modes (--mode):
{mode_lines}
  all        Run all preset workflows sequentially

examples:
  # 1. Run a built-in preset mode from run.py
  python cli.py --mode shifted
  python cli.py --mode all

  # 2. Custom QWERTY walks starting with '1' (length 10-18, up to 1 turn)
  python cli.py --layout keyboard_qwerty.csv --start 1 --min-len 10 --max-len 18 --max-turns 1

  # 3. Custom shifted complexity walks saved to a wordlist file
  python cli.py --shifted --start "!" --min-len 8 --max-len 12 \\
    --req-upper 1 --req-lower 1 --req-numbers 1 --req-special 1 -o shifted_walks.txt

  # 4. Stream a SHA-256 rainbow table starting from 'q'
  python cli.py --start q --min-len 8 --max-len 12 --hash sha256 -o qwerty_rainbow.csv

  # 5. 4-6 digit PIN pad walks starting with '1' and ending with '0'
  python cli.py --layout pin_1of12.csv --min-len 4 --max-len 6 --start 1 --end 0
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="cli.py",
        description="Walk in the Park (WitP) - Generate keyboard and PIN pad walk candidates.",
        epilog=build_epilog(),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--version",
        action="version",
        version="Walk in the Park (WitP) v1.04",
    )

    # Preset workflow mode (from run.py)
    preset_group = parser.add_argument_group("preset workflows (from run.py)")
    preset_group.add_argument(
        "-m", "--mode",
        choices=[*WORKFLOWS.keys(), "all"],
        default=None,
        help="Run a predefined workflow mode instead of custom flags (see descriptions below)",
    )

    # Layout input
    layout_group = parser.add_argument_group("custom layout options")
    layout_group.add_argument(
        "-l", "--layout",
        default="keyboard_qwerty.csv",
        help="Path to layout CSV (default: keyboard_qwerty.csv, or use pin_1of12.csv)",
    )

    # Password policy criteria
    criteria_group = parser.add_argument_group("custom password criteria")
    criteria_group.add_argument(
        "--min-len",
        type=int,
        default=8,
        help="Minimum walk length (default: 8)",
    )
    criteria_group.add_argument(
        "--max-len",
        type=int,
        default=12,
        help="Maximum walk length (default: 12)",
    )
    criteria_group.add_argument(
        "--req-upper",
        type=int,
        default=0,
        help="Minimum uppercase characters required (default: 0)",
    )
    criteria_group.add_argument(
        "--req-lower",
        type=int,
        default=0,
        help="Minimum lowercase characters required (default: 0)",
    )
    criteria_group.add_argument(
        "--req-numbers",
        type=int,
        default=0,
        help="Minimum numeric characters required (default: 0)",
    )
    criteria_group.add_argument(
        "--req-special",
        type=int,
        default=0,
        help="Minimum special/symbol characters required (default: 0)",
    )
    criteria_group.add_argument(
        "--omit",
        default="",
        help="String of characters to exclude from traversal (e.g. ' \"\\' ')",
    )

    # Known character hints
    hints_group = parser.add_argument_group("custom known character hints")
    hints_group.add_argument(
        "--start",
        default=None,
        help="Known starting character (e.g. '1' or 'q')",
    )
    hints_group.add_argument(
        "--end",
        default=None,
        help="Known ending character (e.g. '0' or 'z')",
    )

    # Traversal rules
    walk_group = parser.add_argument_group("custom traversal options")
    walk_group.add_argument(
        "--shifted",
        action="store_true",
        help="Include shifted key transitions (QWERTY layout only)",
    )
    walk_group.add_argument(
        "--max-turns",
        type=int,
        default=1,
        help="Max compass direction changes per walk; use -1 for unlimited (default: 1)",
    )
    walk_group.add_argument(
        "--allow-revisit",
        action="store_true",
        help="Allow stepping back onto already-visited keys",
    )

    # Output & export
    output_group = parser.add_argument_group("custom output options")
    output_group.add_argument(
        "-o", "--output",
        default=None,
        help="Write generated walks or rainbow table to a file instead of stdout preview",
    )
    output_group.add_argument(
        "--hash",
        dest="hash_algo",
        default=None,
        help="Export rainbow table (walk,digest) using a hashlib algorithm (e.g. sha256, md5)",
    )
    output_group.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Cap the maximum number of generated walks (useful for large searches)",
    )
    output_group.add_argument(
        "--preview",
        type=int,
        default=15,
        help="Number of sample walks printed to stdout when -o is not set (default: 15)",
    )

    args = parser.parse_args()

    if args.mode is None:
        if args.min_len < 1:
            parser.error("--min-len must be at least 1.")
        if args.max_len < args.min_len:
            parser.error("--max-len must be greater than or equal to --min-len.")
        if args.hash_algo and args.hash_algo not in hashlib.algorithms_available:
            parser.error(f"Unsupported hash algorithm '{args.hash_algo}'.")

    return args


def main() -> None:
    args = parse_args()

    # Run preset mode(s) from run.py if --mode was specified
    if args.mode is not None:
        if args.mode == "all":
            for workflow in WORKFLOWS.values():
                workflow["func"]()
        else:
            WORKFLOWS[args.mode]["func"]()
        return

    # Otherwise execute custom walk generation
    try:
        keys = witp.read_csv_into_dataframe(args.layout)
    except OSError:
        sys.exit(1)

    criteria_builder = (
        witp.PasswordCriteriaBuilder()
        .set_min_length(args.min_len)
        .set_max_length(args.max_len)
    )
    if args.req_upper > 0:
        criteria_builder.set_req_upper(args.req_upper)
    if args.req_lower > 0:
        criteria_builder.set_req_lower(args.req_lower)
    if args.req_numbers > 0:
        criteria_builder.set_req_numbers(args.req_numbers)
    if args.req_special > 0:
        criteria_builder.set_req_special(args.req_special)
    if args.omit:
        criteria_builder.set_omitted(list(args.omit))
    criteria = criteria_builder.build()

    knowns = None
    if args.start is not None or args.end is not None:
        knowns = witp.PasswordKnownsBuilder().set_pass([args.start, args.end]).build()

    max_turns = None if args.max_turns < 0 else args.max_turns
    walk_stream = witp.iter_keyboard_walks(
        keys,
        criteria=criteria,
        knowns=knowns,
        include_shifted=args.shifted,
        max_turns=max_turns,
        allow_revisit=args.allow_revisit,
    )

    if args.limit is not None and args.limit > 0:
        walk_stream = islice(walk_stream, args.limit)

    if args.hash_algo:
        out_file = args.output or f"rainbow_{args.hash_algo}.csv"
        witp.hash_walks(walk_stream, output_path=out_file, algorithm=args.hash_algo)
        print(f"Saved {args.hash_algo} rainbow table to '{out_file}'.")
    elif args.output:
        count = 0
        with open(args.output, "w", encoding="utf-8") as fh:
            for walk in walk_stream:
                fh.write(walk + "\n")
                count += 1
        print(f"Wrote {count} walks to '{args.output}'.")
    else:
        sample = []
        total = 0
        for walk in walk_stream:
