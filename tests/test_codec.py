# tests/test_codec.py
import os
import pytest

from tds_flatpath import TdsFlatNameCodecV1 as Codec


# ---------- Round-trip tests (core guarantee) ----------

@pytest.mark.parametrize("path", [
    ["README.md"],
    ["src", "README.md"],
    ["src", "module", "mhello.py"],
    ["src", "a_b", "c_d.txt"],
    ["src", "a", "b", "c_d.txt"],
    ["src", "a__b_a_b", "c___d.txt"],
    [".env"],                         # dotfile
    ["src", ".gitignore"],            # dotfile with parent
    ["pkg", "sub_pkg", "file"],       # no extension
    ["pkg", "sub_pkg", "file.tar.gz"] # compound extension (treated as .gz by splitext)
])
def test_round_trip(path):
    flat = Codec.flat_name(path)
    restored = Codec.unflatten_to_path(flat)
    assert restored == path


# ---------- Specific flatten outputs (README parity) ----------

def test_flatten_examples_parity():
    # These should match the examples in README.md / docstrings
    assert Codec.flat_name(["README.md"]) == "README.md"
    assert Codec.flat_name(["src", "README.md"]) == "src_README.md_-"
    assert Codec.flat_name(["src", "module", "mhello.py"]) == "src_module_mhello.py_--"
    assert Codec.flat_name(["src", "a_b", "c_d.txt"]) == "src_a_b_c_d.txt_-n1-n1"
    assert Codec.flat_name(["src", "a", "b", "c_d.txt"]) == "src_a_b_c_d.txt_---n1"
    assert Codec.flat_name(["src", "a__b_a_b", "c___d.txt"]) == "src_a__b_a_b_c___d.txt_-n2n1n1-n3"


# ---------- Single-segment edge cases ----------

def test_single_segment_no_underscores_has_no_postfix():
    # No underscores => no postfix when single segment
    assert Codec.flat_name(["hello.txt"]) == "hello.txt"

def test_single_segment_with_underscores_gets_postfix():
    # Underscore runs present => postfix appears even for single segment
    out = Codec.flat_name(["a__b.txt"])
    # Postfix should tag the run length (2 underscores => n2)
    assert out.startswith("a__b.txt_")
    base, ext, postfix = Codec.split_base_ext_postfix(out)
    assert base == "a__b"
    assert ext == ".txt"
    assert "n2" in postfix


# ---------- Dotfiles and extensions ----------

@pytest.mark.parametrize("filename, expected", [
    (".env", ".env"),                         # single segment, no underscores => no postfix
    (".gitignore", ".gitignore"),
    (".profile", ".profile"),
])
def test_dotfiles(filename, expected):
    assert Codec.flat_name([filename]) == expected


# ---------- Invalid inputs ----------

@pytest.mark.parametrize("bad_path", [
    [],                          # empty list
    [""],                        # empty string segment
    ["a", "", "b.txt"],          # empty mid segment
    [f"a{os.sep}b", "c.txt"],    # contains OS separator
])
def test_invalid_path_arrays(bad_path):
    with pytest.raises(ValueError):
        Codec.flat_name(bad_path)


# ---------- Helper methods sanity ----------

def test_split_helpers_and_postfix_counts():
    s = Codec.flat_name(["src", "a_b", "c_d.txt"])  # -> "src_a_b_c_d.txt_-n1-n1"
    base, ext, postfix = Codec.split_base_ext_postfix(s)
    assert base == "src_a_b_c_d"
    assert ext == ".txt"
    counts = Codec.postfix_to_counts(postfix)
    # Expected structure: dir boundary after 'src' (0), then one underscore run in 'a_b' (1),
    # dir boundary (0), then one underscore run in 'c_d' (1).
    # Using the current encoding, we should at least see two '1's and separators represented.
    assert isinstance(counts, list)
    assert all(isinstance(x, int) for x in counts)
    assert 1 in counts
    # directory separators encoded as 0 must appear at least once for multi-segment paths
    assert 0 in counts


# ---------- Malformed (tampered) string should error ----------

def test_unflatten_rejects_wrong_postfix():
    good = Codec.flat_name(["src", "a_b", "c_d.txt"])  # "src_a_b_c_d.txt_-n1-n1"
    # Tamper: replace 'n1' (for one underscore) with 'n2' to desync counts vs base
    bad = good.replace("n1-n1", "n2-n1")
    with pytest.raises(ValueError):
        Codec.unflatten_to_path(bad)


# ---------- Smoke test: BENEFITS attribute exists & is informative ----------

def test_benefits_attr_exists():
    assert hasattr(Codec, "BENEFITS")
    assert "reversible" in Codec.BENEFITS.lower()
