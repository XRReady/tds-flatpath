# Flattened Filename Legend (tds-flatpath)

The files in this directory represent a flattened hierarchy.
**Format:** `<base><extension>_<postfix>`

## Semantics
* **Base:** The original path segments joined by underscores `_`.
* **Postfix:** A code appearing after the extension that resolves ambiguity.
    * `-` : Represents a directory boundary (a `/` in the original path).
    * `n<HEX>` : Represents a run of literal underscores in the original segment name (e.g., `n1` = `_`).

## Example
* **Flat Name:** `src_utils_data_main.py_-n1-`
* **Interpretation:**
    1.  `src` (boundary `-`) → `src/`
    2.  `utils_data` (run `n1`) → `utils_data/` (boundary `-`)
    3.  `main.py`
* **Original Path:** `src/utils_data/main.py`