# tests/test_codec.py
import os
import pytest
from tds_flatpath import TdsFlatNameCodecV1 as Codec, FlatPathMode

# ---------- Type Safety (New Architecture) ----------

def test_input_must_be_tuple():
    """The V1.1 API strictly requires tuples to prevent mutability bugs."""
    with pytest.raises(TypeError):
        Codec.flat_name(["src", "main.py"])  # type: ignore


# ---------- Round-trip tests (Suffix Mode - Default) ----------

@pytest.mark.parametrize("path", [
    ("README.md",),
    ("src", "README.md"),
    ("src", "module", "mhello.py"),
    ("src", "a_b", "c_d.txt"),
    ("src", "a", "b", "c_d.txt"),
    ("src", "a__b_a_b", "c___d.txt"),
    (".env",),                         # dotfile
    ("src", ".gitignore"),            # dotfile with parent
    ("pkg", "sub_pkg", "file"),       # no extension
    ("pkg", "sub_pkg", "file.tar.gz") # compound extension
])
def test_round_trip_suffix(path):
    flat = Codec.flat_name(path)
    restored = Codec.unflatten_to_path(flat)
    assert restored == path


# ---------- Specific flatten outputs (README parity) ----------

def test_flatten_examples_parity():
    # These should match the examples in README.md / docstrings
    assert Codec.flat_name(("README.md",)) == "README.md"
    assert Codec.flat_name(("src", "README.md")) == "src_README.md_-"
    assert Codec.flat_name(("src", "module", "mhello.py")) == "src_module_mhello.py_--"
    assert Codec.flat_name(("src", "a_b", "c_d.txt")) == "src_a_b_c_d.txt_-n1-n1"
    assert Codec.flat_name(("src", "a", "b", "c_d.txt")) == "src_a_b_c_d.txt_---n1"


# ---------- Single-segment edge cases ----------

def test_single_segment_no_underscores_has_no_postfix():
    # No underscores => no postfix when single segment
    assert Codec.flat_name(("hello.txt",)) == "hello.txt"

def test_single_segment_with_underscores_gets_postfix():
    # Underscore runs present => postfix appears even for single segment
    out = Codec.flat_name(("a__b.txt",))
    # Postfix should tag the run length (2 underscores => n2)
    assert out.startswith("a__b.txt_")
    assert "n2" in out


# ---------- RFC: Pre-Extension Mode (New Feature) ----------

def test_preext_mode_structure():
    path = ("src", "utils", "data.json")
    # Suffix (Default): src_utils_data.json_--
    # PreExt:           src_utils_data_--.json
    flat = Codec.flat_name(path, mode=FlatPathMode.PREEXT)
    assert flat == "src_utils_data_--.json"
    assert flat.endswith(".json")

def test_preext_round_trip():
    path = ("src", "a_b", "image.png")
    flat = Codec.flat_name(path, mode="preext")
    restored = Codec.unflatten_to_path(flat, mode="preext")
    assert restored == path

def test_preext_collision_guard():
    """
    If the extension contains an underscore, PREEXT mode is ambiguous
    and must raise a ValueError.
    """
    bad_ext_path = ("models", "gpt.v1_final") # ext is .v1_final
    
    # Should fail in preext mode
    with pytest.raises(ValueError, match="Extension .* contains underscores"):
        Codec.flat_name(bad_ext_path, mode="preext")
    
    # Should work in suffix mode
    flat = Codec.flat_name(bad_ext_path, mode="suffix")
    
    assert flat == "models_gpt.v1_final_-"


# ---------- Invalid inputs ----------

@pytest.mark.parametrize("bad_path", [
    tuple(),                     # empty tuple
    ("",),                       # empty string segment
    ("a", "", "b.txt"),          # empty mid segment
    (f"a{os.sep}b", "c.txt"),    # contains OS separator
])
def test_invalid_path_arrays(bad_path):
    # Note: Ensure input is tuple so we hit ValueError validation, not TypeError
    if not isinstance(bad_path, tuple):
        bad_path = tuple(bad_path)
        
    with pytest.raises(ValueError):
        Codec.flat_name(bad_path)