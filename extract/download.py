"""Download the raw source files from tax.ny.gov into data/raw/.

Run from the repo root:
    .venv/bin/python extract/download.py

This grabs the two files from the internet and saves them to disk so every
later script in the pipeline has something to read.
"""


import pathlib       # lets us build and work with file/folder paths
import urllib.request  # lets us make HTTP requests to download things from the web

# key = URL of the government document, value = the filename we save it as
SOURCES = {
    "https://www.tax.ny.gov/pdf/publications/sales/pub718.pdf": "pub718.pdf",
    (
        "https://www.tax.ny.gov/pubs_and_bulls/tg_bulletins/st/"
        "beverages_sold_by_food_stores.htm"
    ): "beverages_sold_by_food_stores.html",
}

# start from this file's location so the script works from any folder
RAW_DIR = pathlib.Path(__file__).resolve().parent.parent / "data" / "raw"

# the site refuses requests that don't look like they came from a browser
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; ny-sales-tax-pipeline/1.0)"}


def download(url: str, dest_name: str) -> pathlib.Path:
    dest_path = RAW_DIR / dest_name
    request = urllib.request.Request(url, headers=HEADERS)

    # "with" closes the connection for us, even if something goes wrong
    with urllib.request.urlopen(request) as response:
        # write the raw bytes so our copy is exactly what the state published
        dest_path.write_bytes(response.read())

    return dest_path


def main() -> None:
    # make data/raw/ if it isn't there yet
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    for url, dest_name in SOURCES.items():
        dest_path = download(url, dest_name)
        print(f"Saved {url} -> {dest_path}")


# only runs when we start this file directly, not when it's imported
if __name__ == "__main__":
    main()
