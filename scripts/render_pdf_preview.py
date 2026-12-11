"""Render the first page of a browser-printed report for Playwright."""
import sys

import pymupdf

if __name__ == "__main__":
    source, destination = sys.argv[1:]
    with pymupdf.open(source) as report:
        if not report or "Patient pre-screen report" not in report[0].get_text():
            raise ValueError("The first page does not contain the patient report")
        report[0].get_pixmap(matrix=pymupdf.Matrix(1.7, 1.7), alpha=False).save(destination)
