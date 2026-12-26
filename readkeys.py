#!/usr/bin/env python3

""" 
-----------------------------------------------------------------------------------------------
Read Pin Pad (rp) v1.03 - Input a keypad press options and nearest neighbors
-----------------------------------------------------------------------------------------------
Read Pin Pad is provided by Bernard Avenatti under the MIT License agreement.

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
    FileType
    PythonType

Functions:
    read_keys
-----------------------------------------------------------------------------------------------
Change Log:
2026.12.26 - Enhancing code performance and usability
2022.02.03 - Enforce string dtypes, disable NaN coercion, normalize U+0020, and use IntEnum
2022.01.31 - Created version 1.02
-----------------------------------------------------------------------------------------------
"""

from enum import IntEnum
import pandas as pd


class FileType(IntEnum):
    """Enum to describe expected input file type."""
    CSV = 1


class PythonType(IntEnum):
    """Enum to describe expected output Python data type."""
    DATAFRAME = 1


def read_keys(input_type: int, output_type: int, file_path: str) -> pd.DataFrame:
    """
    Read a keypad or keyboard layout file into the requested Python data structure.

    Args:
        input_type (int): The input file format. Use FileType class.
        output_type (int): The output data type. Use PythonType class.
        file_path (str): Target input file path.
    
    Returns:
        pd.DataFrame: Parsed layout table with all keys preserved as strings.
    """
    if input_type != FileType.CSV or output_type != PythonType.DATAFRAME:
        raise ValueError(
            f"Unsupported conversion: input_type={input_type}, output_type={output_type}"
        )

    try:
        df = pd.read_csv(
            file_path,
            dtype=str,
            keep_default_na=False,
        )
        # Normalize literal Unicode space representations (e.g., 'U+0020') to an actual space
        df = df.replace("U+0020", " ")
        return df
    except OSError as err:
        print(f"OS error reading '{file_path}': {err}")
        raise
    except pd.errors.ParserError as err:
        print(f"CSV parsing error in '{file_path}': {err}")
        raise
    except Exception as err:
        print(f"Unexpected error reading '{file_path}': {err!r}")
        raise
