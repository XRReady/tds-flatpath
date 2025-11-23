# tds-flatpath Specification (V1.1)

**Version:** 1.1.0
**Status:** Stable
**License:** MIT (see License & Citation section)
**Author:** Dale Spencer / Texas Data Safe (tds)

## 1. Purpose

`tds-flatpath` defines a deterministic, collision-proof, and human-readable encoding for converting a **hierarchical path** into a **single flat filename string**. This is useful when storing structured file-like content in systems that do not preserve directory hierarchies, such as:

* Object stores (S3 / MinIO / Azure Blobs / GCS)
* Zip/Tar members
* Cache keys and build artifacts
* Immutable content-addressed stores
* Temporary workspace flattening

The protocol provides:

* Exact **reversibility** (no information lost)
* **Collision-proof** mapping (not statistical like hashes)
* Names that remain **human-recognizable**
* Growth proportional only to **actual ambiguity**, not worst-case length
* **(New in V1.1)** Optional support for preserving file extensions at the end of the filename.

## 2. Terminology

| Term | Meaning |
| :--- | :--- |
| **Path Tuple** | An ordered, immutable sequence of **segments** representing a path in a platform-neutral form. Example: `("src", "module", "file.py")`. |
| **Segment** | A single name component contained in the Path Tuple. A segment is a literal string and **MUST NOT** contain OS-specific path separator characters (e.g., `/`, `\`). |
| **Flattened Name** | The encoded single filename string produced by this protocol. It must be reversible back to the original Path Tuple. |
| **Base** | The string portion composed by joining segment stems using `_`. |
| **Extension** | A trailing suffix of the form `.something`, belonging only to the final segment. |
| **Postfix** | A structured code encoding: (a) underscore run counts inside segments, and (b) directory boundaries. |
| **Mode** | The layout strategy used for the final string: **Suffix** (Default) or **Pre-Extension**. |

This specification is **agnostic** to filesystem semantics. It describes only how names map to/from a Path Tuple.

## 3. Input Model & Reference Data Structure

### 3.1. The Logical Path Tuple
The input to the encoder is a **Path Tuple**: an ordered sequence of segments representing a hierarchical path.

```

Path Tuple = (Segment1, Segment2, ..., SegmentN)

````

### 3.2. Reference Implementation (Immutable Keys)
Implementations are **strongly recommended** to represent the Path Tuple using an **immutable sequence type** (such as a Python `tuple`).

**Why Immutability?**
Systems using `tds-flatpath` typically treat the Path Tuple as a **primary key** or an index in a state database (e.g., a Mirror Map). In many languages, mutable structures (like Lists) cannot be hashed or used as dictionary keys. Using an immutable type ensures the path is hashable and safe for state tracking.

**Python Reference Example:**

```python
# ✅ Recommended: Tuple (Immutable, Hashable)
# Can be used as a dictionary key: { ("src", "main.py"): "metadata" }
path = ("src", "module", "main.py")

# ❌ Discouraged: List (Mutable, Unhashable)
path = ["src", "module", "main.py"]
````

## 4\. Base Construction

The **Base** is the foundation of the flattened filename. It is constructed by joining the "directory" segments with the "filename" stem.

### Algorithm

Given a Path Tuple of $N$ segments: $(S_1, S_2, ..., S_N)$

1.  **Split the Final Segment:**
    Separate the last segment $S_N$ into a `name` (stem) and an `extension`. The extension is defined strictly as the substring starting from the **last dot** `.` in the segment.

      * Example: `"data.json"` $\rightarrow$ `name="data"`, `ext=".json"`
      * Example: `"archive.tar.gz"` $\rightarrow$ `name="archive.tar"`, `ext=".gz"`

2.  **Construct the Base:**
    Join all directory segments ($S_1$ through $S_{N-1}$) and the final `name` using a single underscore `_` separator.

    $$Base = S_1 + "\_" + S_2 + ... + "\_" + S_{N-1} + "\_" + name$$

    *Note: The extension is NOT included in the base; it is appended later depending on the chosen Mode.*

### Examples

| Input Path Tuple (Python Syntax) | Component Logic | Resulting Base |
| :--- | :--- | :--- |
| `("README.md",)` | Name: `README` | `README` |
| `("src", "utils.py")` | Join: `src` + `_` + `utils` | `src_utils` |
| `("app", "v1", "main.py")` | Join: `app` + `_` + `v1` + `_` + `main` | `app_v1_main` |
| `("tests", "unit", "test_db.py")` | Join: `tests` + `_` + `unit` + `_` + `test_db` | `tests_unit_test_db` |

### 4.1. Implementation Note: Pluggable Extensions

While the specification defines extensions using the **last-dot rule** for strict interoperability, implementations **MAY** provide a pluggable strategy for defining extensions (e.g., a configuration list including `.tar.gz`, `.d.ts`, or `.user.js` etc).

  * **Constraint:** If a custom extension strategy is used, the Encoder and Decoder MUST share the same configuration.
  * **Capability Query (Feature Enumeration):** Implementations offering this capability **MUST** provide a mechanism to query whether a specific extension string is currently treated as atomic.
      * *Recommended Pattern:* `is_atomic_extension(extension_string: str) -> bool`
      * *Usage:* A consumer should be able to call `codec.is_atomic_extension(".tar.gz")` and receive `true` or `false`, ensuring the environment is configured correctly before processing data.

## 5\. Postfix Construction

The postfix encodes:

  * **Directory boundaries** (using `-`)
  * **Underscore run lengths** inside each original segment (using `n<HEX>`)

### Rules

For each segment in order (including the final `name` portion of the last segment):

1.  Scan characters left-to-right.

2.  For every maximal run of underscores `"_" * k` (where k ≥ 1):

    ```
    append "n" + HEX(k)
    ```

    where `HEX(k)` is uppercase hexadecimal. If a segment has no underscore runs, nothing is appended for runs in that segment.

3.  After each segment **except the last**, append a single `-` to mark the directory boundary.

If the resulting postfix is empty (e.g., single segment with no runs), it defaults to omitted (see Section 6 for final output rules).

### Example Walkthrough

Path Tuple: `("src", "a_b", "c___d.txt")`

  - Extract `name` from last segment: "c\_\_\_d" (extension ".txt" handled separately).
  - Segments for postfix: `("src", "a_b", "c___d")`.

| Segment   | Underscore Runs | Appended for Runs | Boundary Marker | Cumulative Postfix |
|-----------|-----------------|-------------------|-----------------|--------------------|
| "src"    | None           | (nothing)        | "-"            | "-"               |
| "a\_b"    | 1 (length 1)   | "n1"             | "-"            | "-n1-"            |
| "c\_\_\_d"  | 1 (length 3)   | "n3"             | (none)         | "-n1-n3"          |

## 6\. Final Flattened Format (Modes)

The specification defines two modes for constructing the final string.

### Mode A: Suffix (Default)

This mode unconditionally preserves reversibility by appending the postfix *after* the extension. It corresponds to V1.0 behavior.

**Layout:**

```
<base><extension>_<postfix>
```

*Exception:* If `N = 1` and postfix is empty (no underscores in the segment), the `_<postfix>` is omitted entirely.

**Examples:**
| Path Tuple | Flattened Name (Suffix Mode) |
| :--- | :--- |
| `("file.txt",)` | `file.txt` |
| `("src", "main.py")` | `src_main.py_-` |
| `("src", "module", "main.py")` | `src_module_main.py_--` |
| `("model.v1_pb",)` | `model.v1_pb_n1` |
| `("data", "archive.tar.gz")` | `data_archive.tar.gz_-` |

### Mode B: Pre-Extension (Opt-In)

This mode preserves the file extension at the end of the filename to support downstream tools (icons, editors).

**Constraint:** This mode MUST NOT be used if the `extension` contains an underscore `_`. If an underscore is present in the extension, the encoder MUST reject the input or fall back to Suffix Mode.

**Capability Query (Feature Enumeration):** Implementations **MUST** allow users to verify support for this mode prior to usage.

  * *Recommended Pattern:* `supports_mode(mode_name: str) -> bool`
  * *Usage:* `if codec.supports_mode("preext"): ...`

**Layout:**

```
<base>_<postfix><extension>
```

*Exception:* If `N = 1` and postfix is empty, the `_<postfix>` is omitted entirely.

**Examples:**
| Path Tuple | Flattened Name (Pre-Extension Mode) |
| :--- | :--- |
| `("src", "main.py")` | `src_main_-.py` |
| `("src", "module", "main.py")` | `src_module_main_--.py` |
| `("data", "archive.tar.gz")` | `data_archive.tar_-.gz` |

## 7\. Decoding (Unflattening)

To reverse, the decoder must know the **Mode** used or adhere to a strict convention.

### Decoding Suffix Mode

1.  Locate the **last** underscore in the filename.
2.  Text after the underscore is the `postfix`.
3.  Text before is the `<base><extension>`.
4.  Decode postfix to reconstruct segment boundaries and underscore runs.

### Decoding Pre-Extension Mode

1.  Split the `extension` (everything from the last `.` onwards).
2.  In the remaining stem, locate the **last** underscore.
3.  Text after that underscore is the `postfix`.
4.  Text before is the `<base>`.
5.  Decode postfix and reattach extension to the final segment.

## 8\. Guarantees

| Property | Guarantee |
| :--- | :--- |
| Collision-proof | Yes, mapping is injective. |
| Reversible | Yes, decoding is lossless and deterministic. |
| Human-readable | Consistently preserves recognizable stems. |
| **Extension Preservation** | **New in V1.1**: Available via Pre-Extension Mode (conditional on extension content). |

## 9\. Reference Implementation

A complete and authoritative implementation of this specification (Format Version V1.1) is available:

**Reference Encoder/Decoder**
[https://github.com/XRReady/tds-flatpath/blob/main/src/tds\_flatpath/codec.py](https://github.com/XRReady/tds-flatpath/blob/main/src/tds_flatpath/codec.py)

## 10\. Versioning

This document defines **Format Version V1.1**.
V1.1 is a superset of V1.0. The Suffix Mode is identical to V1.0.

## 11\. License & Citation

This protocol and implementation are provided under the **MIT License**.

If used in academic, industrial, or open-source settings, please cite:

```
Spencer, D. (2025). tds-flatpath (Version 1.1.0). Texas Data Safe.
```

Retaining attribution is requested when redistributing or adapting this specification.

---

## End of Specification (V1.1)

