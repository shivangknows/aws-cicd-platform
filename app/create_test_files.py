Helper script to create the ATTACKER'S OWN test files used in this project.
Per the Ethical Declaration of this mini project, all protected files used
for the recovery demo are created by the student on their own machine,
with known (self-chosen) passwords, purely for learning purposes.

This script creates:
    1. test_bruteforce.zip  -> protected with a SHORT password ("ab12")
    2. test_dictionary.zip  -> protected with a COMMON password ("admin123")
    3. test_document.pdf    -> protected with a COMMON password ("admin123")

Requires: pyzipper  (pure-Python, AES-capable ZIP encryption -- works identically
                     on Windows / macOS / Linux, no external `zip` binary needed)
          reportlab + pikepdf (for PDF creation & encryption)
"""

import os

import pyzipper
from reportlab.pdfgen import canvas
import pikepdf

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_files")
BRUTE_PASSWORD = "ab12"       # short password  -> recoverable by brute-force
DICT_PASSWORD = "admin123"    # common password -> recoverable by dictionary attack


def make_sample_text_file(path, content):
    with open(path, "w") as f:
        f.write(content)


def create_protected_zip(zip_name, password, member_file):
    """Creates an AES-256 encrypted zip using pyzipper. This is pure Python
    and needs no external `zip` binary, so it works the same way on Windows,
    macOS and Linux. password_recovery.py reads it back with pyzipper too."""
    zip_path = os.path.join(OUTPUT_DIR, zip_name)
    if os.path.exists(zip_path):
        os.remove(zip_path)
    with pyzipper.AESZipFile(
        zip_path,
        "w",
        compression=pyzipper.ZIP_LZMA,
        encryption=pyzipper.WZ_AES,
    ) as zf:
        zf.setpassword(password.encode("utf-8"))
        zf.write(member_file, arcname=os.path.basename(member_file))
    print(f"[+] Created {zip_name} protected with password '{password}'")


def create_protected_pdf(pdf_name, password):
    """Creates a simple PDF using reportlab, then encrypts it with pikepdf."""
    plain_path = os.path.join(OUTPUT_DIR, "_plain_temp.pdf")
    final_path = os.path.join(OUTPUT_DIR, pdf_name)

    c = canvas.Canvas(plain_path)
    c.drawString(100, 750, "Cyber Security Lab (7CS4-22) - Mini Project")
    c.drawString(100, 730, "CSL-G17: Password Recovery Tool for Own ZIP/PDF Files")
    c.drawString(100, 700, "This is a confidential test document created by the")
    c.drawString(100, 685, "student for the purpose of demonstrating password")
    c.drawString(100, 670, "recovery on self-owned encrypted files.")
    c.save()

    pdf = pikepdf.open(plain_path)
    pdf.save(
        final_path,
        encryption=pikepdf.Encryption(owner=password, user=password, R=4),
    )
    pdf.close()
    os.remove(plain_path)
    print(f"[+] Created {pdf_name} protected with password '{password}'")


if __name__ == "__main__":
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("=" * 60)
    print("  Generating self-owned protected test files for CSL-G17")
    print("=" * 60)

    secret_txt = os.path.join(OUTPUT_DIR, "secret_note.txt")
    make_sample_text_file(
        secret_txt,
        "This is a dummy confidential file created by the student for testing.\n"
        "No real/personal data is used, as per the Ethical Declaration.\n",
    )

    create_protected_zip("test_bruteforce.zip", BRUTE_PASSWORD, secret_txt)
    create_protected_zip("test_dictionary.zip", DICT_PASSWORD, secret_txt)
    create_protected_pdf("test_document.pdf", DICT_PASSWORD)

    os.remove(secret_txt)

    print("\nTest files ready (in ./test_files/):")
    print(f"  test_bruteforce.zip  (password = '{BRUTE_PASSWORD}')")
    print(f"  test_dictionary.zip  (password = '{DICT_PASSWORD}')")
    print(f"  test_document.pdf    (password = '{DICT_PASSWORD}')")
    print("\n(Passwords printed here only for student's own reference/report.)")