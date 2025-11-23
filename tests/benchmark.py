import platform
import os
import psutil
import time
import random
import string
import hashlib
from typing import List, Tuple

# Assumes tds-flatpath 1.1.0 is installed 
from tds_flatpath import TdsFlatNameCodecV1

# Flatten functions - inputs are now Tuples
def tds_flatten(path_array: Tuple[str, ...]) -> str:
    return TdsFlatNameCodecV1.flat_name(path_array)  # With validation

def tds_flatten_no_validate(path_array: Tuple[str, ...]) -> str:
    return TdsFlatNameCodecV1.flat_name(path_array, validate=False)  # Skip validation

def sha256_flatten(path_array: Tuple[str, ...]) -> str:
    joined = '/'.join(path_array)
    hash_val = hashlib.sha256(joined.encode()).hexdigest()
    if '.' in path_array[-1]:
        ext = path_array[-1].split('.')[-1]
        return f"{hash_val}.{ext}"
    return hash_val

def length_prefixed_flatten(path_array: Tuple[str, ...]) -> str:
    parts = []
    for seg in path_array:
        parts.append(f"{len(seg)}:{seg}")
    return '_'.join(parts)

# Samples (Updated to Tuples)
samples = [
    ("README.md",),
    ("src", "README.md"),
    ("src", "module", "mhello.py"),
    ("src", "a_b", "c_d.txt"),
    ("src", "a", "b", "c_d.txt"),
    ("src", "a__b_a_b", "c___d.txt"),
    ("very", "deep", "path", "with", "many", "levels", "file.txt"),
    ("file_with_many___underscores____.ext",),
    ("a" * 100 + ".txt",),
    ("dir1", "dir2", "dir3", "dir4", "dir5", "file.py"),
    ("__________a___________________b.txt",),
]

def run_length_benchmark():
    print("### Length Benchmark")
    print("| Sample | Path Example (truncated) | tds-flatpath Len | SHA256 Len | Length-Prefixed Len |")
    print("|--------|--------------------------|------------------|------------|---------------------|")
    
    lengths_tds = []
    lengths_sha = []
    lengths_lp = []
    
    for i, path in enumerate(samples, 1):
        path_str = '/'.join(path)[:30] + '...' if len('/'.join(path)) > 30 else '/'.join(path)
        flat_tds = tds_flatten(path)
        flat_sha = sha256_flatten(path)
        flat_lp = length_prefixed_flatten(path)
        
        len_tds = len(flat_tds)
        len_sha = len(flat_sha)
        len_lp = len(flat_lp)
        
        print(f"| {i} | {path_str} | {len_tds} | {len_sha} | {len_lp} |")
        
        lengths_tds.append(len_tds)
        lengths_sha.append(len_sha)
        lengths_lp.append(len_lp)
    
    avg_tds = sum(lengths_tds) / len(lengths_tds)
    avg_sha = sum(lengths_sha) / len(lengths_sha)
    avg_lp = sum(lengths_lp) / len(lengths_lp)
    
    print(f"\n**Averages**: tds-flatpath: {avg_tds:.1f}, SHA256: {avg_sha:.1f}, Length-Prefixed: {avg_lp:.1f}")
    print()

def generate_random_path(depth: int = None) -> Tuple[str, ...]:
    if depth is None:
        depth = random.randint(1, 5)
    path = []
    for _ in range(depth):
        seg_len = random.randint(5, 30)
        seg = ''.join(random.choice(string.ascii_letters + '_' * random.randint(0, 5)) for _ in range(seg_len))
        if _ == depth - 1 and random.random() > 0.5:
            seg += '.' + random.choice(['txt', 'py', 'md', 'jpg'])
        path.append(seg)
    return tuple(path)

def run_time_benchmark(num_paths: int = 10000):
    print(f"### Time Benchmark ({num_paths:,} Random Paths)")
    
    # tds with validation
    start = time.time()
    for _ in range(num_paths):
        path = generate_random_path()
        _ = tds_flatten(path)
    time_tds = time.time() - start
    
    # tds no validation
    start = time.time()
    for _ in range(num_paths):
        path = generate_random_path()
        _ = tds_flatten_no_validate(path)
    time_tds_no_val = time.time() - start
    
    # SHA256
    start = time.time()
    for _ in range(num_paths):
        path = generate_random_path()
        _ = sha256_flatten(path)
    time_sha = time.time() - start
    
    # Length-Prefixed
    start = time.time()
    for _ in range(num_paths):
        path = generate_random_path()
        _ = length_prefixed_flatten(path)
    time_lp = time.time() - start
    
    print(f"- tds-flatpath (with validation): {time_tds:.4f} seconds")
    print(f"- tds-flatpath (no validation): {time_tds_no_val:.4f} seconds")
    print(f"- SHA256: {time_sha:.4f} seconds")
    print(f"- Length-Prefixed: {time_lp:.4f} seconds")
    print()

# Run everything
def print_system_info():
    print("=== System Information ===")
    print(f"Platform: {platform.system()} {platform.release()} ({platform.version()})")
    print(f"Machine: {platform.machine()}")
    print(f"Processor: {platform.processor()}")
    try:
        print(f"CPU Cores: {os.cpu_count()}")
    except: pass
    print(f"Python: {platform.python_version()}")
    
    try:
        cpu_freq = psutil.cpu_freq()
        if cpu_freq:
            print(f"CPU Frequency: {cpu_freq.current/1000:.2f} GHz (max {cpu_freq.max/1000:.2f} GHz)")
        mem = psutil.virtual_memory()
        print(f"RAM: {mem.total/1e9:.2f} GB")
    except Exception as e:
        print(f"(psutil info unavailable: {e})")
    print()

if __name__ == "__main__":
    print_system_info()
    run_length_benchmark()
    run_time_benchmark()