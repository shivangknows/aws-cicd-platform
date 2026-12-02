import os
import string
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import itertools
import pikepdf
import pyzipper


# ----------------------------------------------------------------------
# Core "try one password" functions
# ----------------------------------------------------------------------
def try_zip_password(zip_path, password):
    """Returns True if `password` successfully opens/extracts the zip.
    Uses pyzipper so it transparently handles both classic ZipCrypto zips
    and AES-encrypted zips (the kind create_test_files.py now generates)."""
    try:
        with pyzipper.AESZipFile(zip_path) as zf:
            bad_member = zf.namelist()[0]
            zf.read(bad_member, pwd=password.encode("utf-8"))
            return True
    except Exception:
        return False


def try_pdf_password(pdf_path, password):
    """Returns True if `password` opens the encrypted PDF."""
    try:
        with pikepdf.open(pdf_path, password=password):
            return True
    except pikepdf.PasswordError:
        return False
    except Exception:
        return False


# ----------------------------------------------------------------------
# Password source generators
# ----------------------------------------------------------------------
def load_dictionary(wordlist_path):
    with open(wordlist_path, "r", errors="ignore") as f:
        return [line.strip() for line in f if line.strip()]


def brute_force_candidates(charset, max_length):
    """Generator that yields every combination of `charset` from length 1
    to max_length (inclusive) - this is the full brute-force keyspace."""
    for length in range(1, max_length + 1):
        for combo in itertools.product(charset, repeat=length):
            yield "".join(combo)


# ----------------------------------------------------------------------
# Multithreaded recovery engine
# ----------------------------------------------------------------------
def recover_password(file_path, file_type, candidates, num_threads, total_count=None):
    """
    Runs the recovery attack using a thread pool, processing candidates in
    fixed-size batches so that a match found in an early batch lets later
    batches be skipped entirely (early stopping).

    `candidates` is any iterable (list for dictionary, generator for brute-force).

    Returns: (found_password_or_None, elapsed_seconds, attempts_made)
    """
    check_fn = try_zip_password if file_type == "zip" else try_pdf_password

    found_password = None
    attempts_made = 0
    batch_size = max(num_threads * 20, 50)

    start_time = time.perf_counter()
    iterator = iter(candidates)

    with ThreadPoolExecutor(max_workers=num_threads) as executor:
        while found_password is None:
            batch = list(itertools.islice(iterator, batch_size))
            if not batch:
                break  # exhausted entire search space, nothing found

            future_to_pwd = {executor.submit(check_fn, file_path, pwd): pwd for pwd in batch}

            for future in as_completed(future_to_pwd):
                attempts_made += 1
                if future.result():
                    found_password = future_to_pwd[future]
                    # Cancel any not-yet-started futures in this batch
                    for f in future_to_pwd:
                        f.cancel()
                    break

    elapsed = time.perf_counter() - start_time
    return found_password, elapsed, attempts_made


# ----------------------------------------------------------------------
# CLI Menu
# ----------------------------------------------------------------------
def print_header():
    print("=" * 65)
    print("  Password Recovery Tool for Own ZIP/PDF Files  (CSL-G17)")
    print("  Cyber Security Lab (7CS4-22) - Mini Project")
    print("=" * 65)


def choose_file_type():
    print("\nSelect file type:")
    print("  1. ZIP file")
    print("  2. PDF file")
    choice = input("Enter choice (1/2): ").strip()
    return "zip" if choice == "1" else "pdf"


def choose_attack_mode():
    print("\nSelect attack mode:")
    print("  1. Dictionary Attack")
    print("  2. Brute-Force Attack")
    choice = input("Enter choice (1/2): ").strip()
    return "dictionary" if choice == "1" else "bruteforce"


def choose_threads():
    try:
        n = int(input("\nEnter number of threads to use (e.g. 1, 4, 8): ").strip())
        return max(1, n)
    except ValueError:
        return 1


def run_single_attack(file_path, file_type, mode, threads):
    if mode == "dictionary":
        wordlist_path = input("Enter path to wordlist file [wordlist.txt]: ").strip() or "wordlist.txt"
        candidates = load_dictionary(wordlist_path)
        total = len(candidates)
        print(f"\n[*] Loaded {total} passwords from dictionary.")
    else:
        charset_choice = input(
            "Enter character set to use "
            "(1 = lowercase+digits, 2 = lowercase only) [1]: "
        ).strip() or "1"
        charset = (string.ascii_lowercase + string.digits) if charset_choice == "1" else string.ascii_lowercase
        max_len = input("Enter max password length to try (e.g. 4): ").strip()
        max_len = int(max_len) if max_len.isdigit() else 4
        candidates = brute_force_candidates(charset, max_len)
        total = sum(len(charset) ** l for l in range(1, max_len + 1))
        print(f"\n[*] Brute-force keyspace size: {total:,} combinations "
              f"(charset size={len(charset)}, max length={max_len})")

    print(f"[*] Starting {mode} attack on '{file_path}' using {threads} thread(s)...\n")

    password, elapsed, attempts = recover_password(file_path, file_type, candidates, threads, total)

    print("-" * 65)
    if password:
        print(f"[SUCCESS] Password found : '{password}'")
    else:
        print("[FAILED] Password not found in given search space.")
    print(f"Attempts made    : {attempts:,}")
    print(f"Time taken       : {elapsed:.3f} seconds")
    if elapsed > 0:
        print(f"Speed            : {attempts/elapsed:,.1f} attempts/second")
    print("-" * 65)

    return password, elapsed, attempts


def run_benchmark_comparison(file_path, file_type, mode):
    """Runs the SAME attack with different thread counts to compare performance."""
    thread_options = [1, 2, 4, 8]
    results = []

    if mode == "dictionary":
        wordlist_path = input("Enter path to wordlist file [wordlist.txt]: ").strip() or "wordlist.txt"
        base_candidates = load_dictionary(wordlist_path)
    else:
        charset = string.ascii_lowercase + string.digits
        max_len = input("Enter max password length to try (e.g. 4): ").strip()
        max_len = int(max_len) if max_len.isdigit() else 4
        base_candidates = list(brute_force_candidates(charset, max_len))

    print(f"\n[*] Running benchmark across thread counts: {thread_options}\n")

    for t in thread_options:
        candidates_copy = list(base_candidates)  # fresh iterator each run
        password, elapsed, attempts = recover_password(file_path, file_type, candidates_copy, t)
        results.append((t, password, elapsed, attempts))
        status = f"found='{password}'" if password else "not found"
        print(f"  Threads={t:<2}  Time={elapsed:7.3f}s  Attempts={attempts:<8,}  ({status})")

    print("\nBenchmark Summary Table (copy into Chapter 5 of report):")
    print(f"{'Threads':<10}{'Time (s)':<12}{'Attempts':<12}{'Attempts/sec':<15}")
    for t, password, elapsed, attempts in results:
        speed = attempts / elapsed if elapsed > 0 else 0
        print(f"{t:<10}{elapsed:<12.3f}{attempts:<12,}{speed:<15,.1f}")

    return results


def main():
    print_header()

    file_type = choose_file_type()
    file_path = input(f"\nEnter path to protected .{file_type} file: ").strip()

    if not os.path.exists(file_path):
        print(f"[ERROR] File not found: {file_path}")
        sys.exit(1)

    mode = choose_attack_mode()

    print("\nDo you want to:")
    print("  1. Run a single recovery attempt")
    print("  2. Run a benchmark comparison (1 vs 2 vs 4 vs 8 threads)")
    run_choice = input("Enter choice (1/2): ").strip()

    if run_choice == "2":
        run_benchmark_comparison(file_path, file_type, mode)
    else:
        threads = choose_threads()
        run_single_attack(file_path, file_type, mode, threads)


if __name__ == "__main__":
    main()