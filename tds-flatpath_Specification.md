# tds-flatpath Specification (V1)

**Version:** 0.1.0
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

## 2. Terminology

| Term               | Meaning                                                                                                                                                                    |
| ------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Path Array**     | An ordered list of **segments** representing a path in a platform-neutral form. Example: `["src", "module", "file.py"]`. This is the **recommended canonical input form**. |
| **Segment**        | A single name component contained in the Path Array. A segment is a literal string and **MUST NOT** contain OS-specific path separator characters (e.g., `/`, `\`).        |
| **Flattened Name** | The encoded single filename string produced by this protocol. It must be reversible back to the original Path Array.                                                       |
| **Base**           | The string portion before postfix and before extension, composed by joining segment stems using `_`.                                                                       |
| **Extension**      | A trailing suffix of the form `.something`, belonging only to the final segment. The extension is preserved exactly.                                                       |
| **Postfix**        | A structured code placed after a trailing `_`, encoding: (a) underscore run counts inside segments, and (b) directory boundaries.                                          |

This specification is **agnostic** to filesystem semantics. It describes only how names map to/from a Path Array.

## 3. Input / Output Model

### Input Format

```
Path Array = [Segment1, Segment2, ..., SegmentN]
Where:
- N ≥ 1
- Each Segment is a non-empty string
- Segments MUST NOT contain any platform path separators
```

The Path Array is **OS-neutral**, meaning that conversions **to/from** OS-native paths are implementation-specific and **not defined here**.

### Output Format

A single **Flattened Name** string:

```
<base><extension>_<postfix>
```

One exception applies when there is only one segment and no underscores (see Section 6).

## 4. Base Construction

Given Path Array:

```
[ S1, S2, ..., S(N-1), S_last ]
```

Extract from `S_last`:

```
name, extension = split S_last at final '.' (if present)
```

If `N = 1`:

```
base = name + extension
```

If `N > 1`:

```
base = join(S1, S2, ..., S(N-1), name) using a single '_' character
```

Examples:

| Path Array                  | Base             |
| --------------------------- | ---------------- |
| `["README.md"]`             | `README.md`      |
| `["src","README.md"]`       | `src_README`     |
| `["src","module","a_b.py"]` | `src_module_a_b` |

Note: the extension is reattached **after decoding**, not stored inside the base.

## 5. Postfix Construction

The postfix encodes:

* **Directory boundaries** (using `-`)
* **Underscore run lengths** inside each original segment (using `n<HEX>`)

### Rules

For each segment in order (including the final `name` portion of the last segment):

1. Scan characters left-to-right.
2. For every maximal run of underscores `"_" * k` (where k ≥ 1):

   ```
   append "n" + HEX(k)
   ```

   where `HEX(k)` is uppercase hexadecimal. If a segment has no underscore runs, nothing is appended for runs in that segment.
3. After each segment **except the last**, append a single `-` to mark the directory boundary.

If the resulting postfix is empty (e.g., single segment with no runs), it defaults to omitted (see Section 6 for final output rules).

### Example Walkthrough

Path Array: `["src", "a_b", "c___d.txt"]`

- Extract `name` from last segment: "c___d" (extension ".txt" handled separately).
- Segments for postfix: `["src", "a_b", "c___d"]`.

Now process each:

1. Segment "src":
   - No underscore runs => no "n<HEX>".
   - Not the last segment => append "-".
   - Current postfix: "-"

2. Segment "a_b":
   - One run of 1 underscore (after "a", before "b") => append "n1".
   - Not the last segment => append "-".
   - Current postfix: "-n1-"

3. Segment "c___d":
   - One run of 3 underscores (after "c", before "d") => append "n3".
   - Last segment => no "-".
   - Final postfix: "-n1-n3"

| Segment   | Underscore Runs | Appended for Runs | Boundary Marker | Cumulative Postfix |
|-----------|-----------------|-------------------|-----------------|--------------------|
| "src"    | None           | (nothing)        | "-"            | "-"               |
| "a_b"    | 1 (length 1)   | "n1"             | "-"            | "-n1-"            |
| "c___d"  | 1 (length 3)   | "n3"             | (none)         | "-n1-n3"          |

This postfix, combined with the base "src_a_b_c___d", ensures unambiguous decoding back to the original segments.

### Important Notes
- Segments with no underscore runs still contribute a "-" if they are not the last (to encode the directory structure).
- Multiple runs in one segment append multiple "n<HEX>" (e.g., "a__b___c" => "n2n3").
- HEX is uppercase and minimal (e.g., length 1 => "n1", length 15 => "nF", length 16 => "n10").


### **Important Reminder (Special Case)**

The rules above describe *how* postfixes are constructed.
However, the flattened filename **does not always include the postfix**.

Specifically:

* If the Path Array contains **only one segment**, and
* that segment contains **no underscore runs**,

then the postfix is **omitted entirely**, and **no trailing `_` is added**.
Example:

```
["file.txt"] => "file.txt"
```

This exception does **not change how postfixes themselves are defined**. It only affects whether the postfix is *applied in the final output*.

(See Section 6 below for full final-output rules.)

## 6. Final Flattened Format

If `N = 1` (only one segment in path array):

| Condition           | Flattened Name                         |
| ------------------- | -------------------------------------- |
| No underscore runs  | `<name><extension>` (no postfix added) |
| Underscores present | `<name><extension>_<postfix>`          |

If `N > 1`:

```
<base><extension>_<postfix>
```

### Examples

| Path Array                     | Flattened Name            |
| ------------------------------ | ------------------------- |
| `["file.txt"]`                 | `file.txt`                |
| `["file_name.txt"]`            | `file_name.txt_n1`        |
| `["src","README.md"]`          | `src_README.md_-`         |
| `["src","module","mhello.py"]` | `src_module_mhello.py_--` |
| `["src","a_b","c_d.txt"]`      | `src_a_b_c_d.txt_-n1-n1`  |

## 7. Decoding (Unflattening)

To reverse:

1. Split flattened name into:
   `base`, `extension`, and `postfix` (the last underscore separates postfix).
2. Convert postfix into a sequence of:

   * `n<HEX>` => underscore run count,
   * `-` => segment boundary marker.
3. Reconstruct the sequence of original segments by consuming characters in `base`, inserting boundaries and underscore runs accordingly.
4. Append the `extension` to the final segment.
5. Return the reconstructed Path Array.

This process is **deterministic** and always yields the original path.

## 8. Guarantees

| Property        | Guarantee                                                                |
| --------------- | ------------------------------------------------------------------------ |
| Collision-proof | Yes, mapping is injective.                                               |
| Reversible      | Yes, decoding is lossless and deterministic.                             |
| Human-readable  | Consistently preserves recognizable stems.                               |
| Efficient       | Size grows only when ambiguity exists (not proportional to full length). |
| OS-neutral      | Encoding works independently of path separator conventions.              |


## 9. Reference Implementation and Test Suite

A complete and authoritative implementation of this specification (Format Version V1) is available:

**Reference Encoder/Decoder (official implementation)**
[https://github.com/XRReady/tds-flatpath/blob/main/src/tds_flatpath/codec.py](https://github.com/XRReady/tds-flatpath/blob/main/src/tds_flatpath/codec.py)

**Reference Test Suite (expected behaviors and edge cases)**
[https://github.com/XRReady/tds-flatpath/blob/main/tests/test_codec.py](https://github.com/XRReady/tds-flatpath/blob/main/tests/test_codec.py)

These are considered the **canonical behavioral references** for conforming implementations in any language.
When implementing in another language, tests should be replicated using the same input–output pairs demonstrated there.

## 10. Versioning

This document defines **Format Version V1**.
Any future change that alters encoding layout MUST increment the format version.

## 11. License & Citation

This protocol and implementation are provided under the **MIT License**.

If used in academic, industrial, or open-source settings, please cite:

```
Spencer, D. (2025). tds-flatpath (Version 0.1.0). Texas Data Safe.
```

Retaining attribution is requested when redistributing or adapting this specification.

---

## End of Specification (V1)

