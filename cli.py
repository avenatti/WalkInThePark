#!/usr/bin/env python3

""" 
-----------------------------------------------------------------------------------------------
Walk in the Park (WitP) v1.05 - Command-Line Interface (cli.py)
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
Change Log:
2026.12.26 - Expose revisit modes for bounded standard policy samples.
2026.12.26 - Create standalone cli.py entrypoint with argparse flags for layouts, password
             criteria, known start/end hints, traversal limits, wordlist export, and hashing.
-----------------------------------------------------------------------------------------------
"""

import argparse
from itertools import islice
import sys
from run import WORKFLOWS, run_policy_samples
import witp


def build_epilog() -> str:
    """Format dynamic help text listing all preset modes imported from run.WORKFLOWS."""
    mode_lines = "\n".join(
        f"  {name:<13} {meta['description']}" for name, meta in WORKFLOWS.items()
    )
    return f"""preset modes (--mode):
{mode_lines}
  all           Run all preset workflows sequentially

examples:
  # 1. Run a built-in preset mode from run.py
  python cli.py --mode snake
  python cli.py --mode all

  # 2. Custom first-key-shifted walks (e.g., '!qaz2wsx', 'Qazwsxedc')
  python cli.py --first-shift --min-len 8 --max-len 12 --max-turns 1

  # 3. Custom double-tap walks on a PIN pad (e.g., '112255', '225588')
  python cli.py --layout pin_1of12.csv --repeat-tap 2 --min-len 6 --max-len 6

  # 4. Custom snake/zig-zag or mirrored walks saved to a wordlist
  python cli.py --pattern snake --min-len 8 --max-len 16 -o snake_walks.txt
  python cli.py --pattern mirrored --min-len 8 --max-len 12 -o mirrored_walks.txt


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
        version="Walk in the Park (WitP) v1.05",
    )

    # Preset workflow mode (imported from run.py)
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
        help="Reserved; unavailable for custom synthetic datasets",
    )
    hints_group.add_argument(
        "--end",
        default=None,
        help="Reserved; unavailable for custom synthetic datasets",
    )

    # Traversal & pattern rules
    walk_group = parser.add_argument_group("custom traversal & pattern options")
    walk_group.add_argument(
        "--pattern",
        choices=["standard", "snake", "mirrored"],
        default="standard",
        help="Spatial traversal algorithm: 'standard' DFS, 'snake' zig-zag, or 'mirrored' two-hand (default: standard)",
    )
    walk_group.add_argument(
        "--shifted",
        action="store_true",
        help="Allow shifted key transitions throughout the walk (QWERTY layout only)",
    )
    walk_group.add_argument(
        "--first-shift",
        action="store_true",
        help="Hold Shift ONLY on the first character (e.g., '!qaz2wsx'), then walk unshifted",
    )
    walk_group.add_argument(
        "--repeat-tap",
        type=int,
        default=1,
        help="Repeat each physical key N times per step (e.g., 2 -> '11223344', default: 1)",
    )
    walk_group.add_argument(
        "--max-turns",
        type=int,
        default=1,
        help="Max compass direction changes per walk in standard mode; -1 for unlimited (default: 1)",
    )
    walk_group.add_argument(
        "--revisit-mode",
        choices=[mode.value for mode in witp.RevisitMode],
        default="character",
        help="Revisit semantics for bounded standard samples (default: character)",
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
        help="Reserved; unavailable for custom synthetic datasets",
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
        if args.repeat_tap < 1:
            parser.error("--repeat-tap must be at least 1.")
        if args.hash_algo is not None or args.start is not None or args.end is not None:
            parser.error("Custom synthetic datasets do not support known-character hints or hash export.")
        if args.pattern != "standard" and (args.first_shift or args.repeat_tap != 1 or args.revisit_mode != "character" or args.max_turns != 1):
            parser.error("First-shift, repeat-tap, revisit and turn controls require standard mode.")
        if args.pattern == "mirrored" and args.shifted:
            parser.error("Mirrored mode does not support --shifted.")
        if args.max_len > 32:
            parser.error("Synthetic samples are limited to 32 characters.")
        if args.limit is not None and args.limit > 1000:
            parser.error("Synthetic samples are limited to 1000 records.")

        for flag, value in (
            ("--req-upper", args.req_upper),
            ("--req-lower", args.req_lower),
            ("--req-numbers", args.req_numbers),
            ("--req-special", args.req_special),
            ("--preview", args.preview),
            ("--limit", args.limit),
        ):
            if value is not None and value < 0:
                parser.error(f"{flag} must be nonnegative.")
        if args.max_turns < -1:
            parser.error("--max-turns must be -1 or nonnegative.")
        if args.shifted and args.first_shift:
            parser.error("--shifted and --first-shift are mutually exclusive.")

    return args


def main() -> None:
    args = parse_args()

    # 1. Execute preset mode(s) from run.py if --mode was specified
    if args.mode is not None:
        if args.mode == "all":
            for workflow in WORKFLOWS.values():
                workflow["func"]()
        else:
            WORKFLOWS[args.mode]["func"]()
        return

    # 2. Load layout CSV for custom run
    try:
        keys = witp.read_csv_into_dataframe(args.layout)
    except OSError:
        sys.exit(1)

    # 3. Build PasswordCriteria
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

    # 4. Select a spatial pattern for a bounded synthetic test dataset.
    if args.pattern == "snake":
        stream = witp.iter_snake_walks(keys, criteria=criteria, include_shifted=args.shifted)
    elif args.pattern == "mirrored":
        stream = witp.iter_mirrored_walks(keys, criteria=criteria)
    else:
        stream = run_policy_samples(
            keys, criteria=criteria, include_shifted=args.shifted,
            first_shift_only=args.first_shift, repeat_tap=args.repeat_tap,
            max_turns=None if args.max_turns == -1 else args.max_turns,
            revisit_mode=args.revisit_mode,
            limit=args.limit if args.limit is not None else 1000,
        )

    # 5. Stream a bounded sample for password-policy regression testing.
    limit = args.limit if args.limit is not None else 1000
    if args.output is None:
        limit = min(limit, args.preview)
    count = 0
    if args.output is not None:
        with open(args.output, "x", encoding="utf-8") as fh:
            for walk in islice(stream, limit):
                fh.write(walk + "\n")
                count += 1
    else:
        for walk in islice(stream, limit):
            print(walk)
            count += 1
    print(f"Generated {count} synthetic samples.", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)
    except (OSError, ValueError) as err:
        print(f"Error: {err}", file=sys.stderr)
        sys.exit(1)
