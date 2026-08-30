import os
from pypdf import PdfWriter

SOURCE_DIR = "rep-bios"
OUTPUT_DIR = "manuals"


def merge_pdfs(source_dir, output_file):
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    pdf_files = sorted(
        f for f in os.listdir(source_dir) if f.lower().endswith(".pdf")
    )

    if not pdf_files:
        print(f"No PDF files found in {source_dir}")
        return

    writer = PdfWriter()
    added = 0
    for filename in pdf_files:
        path = os.path.join(source_dir, filename)
        try:
            writer.append(path)
        except Exception as e:
            print(f"Skipping {filename}: not a valid PDF ({e})")
            continue
        added += 1
        print(f"Added {filename}")

    with open(output_file, "wb") as f:
        writer.write(f)

    print(f"\nMerged {added} PDFs into {output_file}")


def merge_all_years(source_dir, output_dir):
    year_dirs = sorted(
        d for d in os.listdir(source_dir)
        if os.path.isdir(os.path.join(source_dir, d))
    )

    if not year_dirs:
        print(f"No year subdirectories found in {source_dir}")
        return

    for year in year_dirs:
        year_dir = os.path.join(source_dir, year)
        output_file = os.path.join(output_dir, f"merged_rep_bios_{year}.pdf")
        print(f"\n=== {year} ===")
        merge_pdfs(year_dir, output_file)


if __name__ == "__main__":
    merge_all_years(SOURCE_DIR, OUTPUT_DIR)
