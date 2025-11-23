# run_tests.py
import sys
import os
import pytest

def main():
    """
    Bootstraps the test environment and runs pytest.
    """
    # Get the directory containing this script (the repo root)
    root_dir = os.path.abspath(os.path.dirname(__file__))
    
    # 1. Add 'src' to sys.path so we can import 'tds_flatpath'
    src_dir = os.path.join(root_dir, "src")
    if os.path.isdir(src_dir):
        sys.path.insert(0, src_dir)
        print(f"[INFO] Added {src_dir} to PYTHONPATH")

    # 2. Add root_dir to sys.path so we can import 'core', 'model', 'tds_patharray'
    # (This is necessary because core.py is currently sitting in the root, not a package)
    if root_dir not in sys.path:
        sys.path.insert(0, root_dir)
        print(f"[INFO] Added {root_dir} to PYTHONPATH")

    print("-" * 40)
    print("Running tests via pytest...")
    print("-" * 40)

    # 3. Run pytest on the 'tests' directory
    # Arguments:
    #  -v: verbose
    #  tests/: target directory
    exit_code = pytest.main(["-v", "tests"])
    
    sys.exit(exit_code)

if __name__ == "__main__":
    main()