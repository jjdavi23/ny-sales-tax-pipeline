"""Download the raw source files from tax.ny.gov into data/raw/.

Run from the repo root:
    .venv/bin/python extract/download.py

this grabs the two files from the internet
and saves them to disk so every later script in the pipeline has something
to read.
"""


import pathlib       # lets us build and work with file/folder paths
import urllib.request  # lets us make HTTP requests to download things from the web

# Source is dictionary that is a lookup table of key -> value pairs.
#  KEY = (URL) of the gov document
# VALUE = the filename we want to save it as on our own computer.
#
SOURCES = {
    "https://www.tax.ny.gov/pdf/publications/sales/pub718.pdf": "pub718.pdf",
    (
        "https://www.tax.ny.gov/pubs_and_bulls/tg_bulletins/st/"
        "beverages_sold_by_food_stores.htm"
    ): "beverages_sold_by_food_stores.html",
}

# Figure out, on disk, where "data/raw/" lives — this is the folder the rest
# of our pipeline expects raw (unmodified) source files to live in.
# __file__ is "the path to this very script." We go up two folders from it
# (.parent.parent — once out of extract/, once more to the repo root) and
# then into data/raw. Computing this from __file__, instead of typing a fixed
# path, means the script still works no matter which folder you run it from.
RAW_DIR = pathlib.Path(__file__).resolve().parent.parent / "data" / "raw"

# When a request doesn't look like it's coming from a real web browser, the
# tax.ny.gov server refuses to respond. HEADERS is extra information we send
# along with our request to make it look like an ordinary browser visit, so
# the server actually sends us the file back instead of rejecting us.
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; ny-sales-tax-pipeline/1.0)"}


# "def" defines a function: a named, reusable block of steps. This one
# downloads a single file — we call it once per source in SOURCES below.
# The "-> pathlib.Path" at the end just documents that this function hands
# back a file path when it's done.
def download(url: str, dest_name: str) -> pathlib.Path:
    # Combine the raw-data folder with this file's target name to get the
    # exact spot on disk where the download will be saved, e.g.
    # ".../data/raw/pub718.pdf".
    dest_path = RAW_DIR / dest_name

    # Package up the URL we want and the browser-like headers into a single
    # "request" object, ready to be sent.
    request = urllib.request.Request(url, headers=HEADERS)

    # Actually send the request over the internet and wait for the server's
    # reply ("response"). "with ... as response:" opens a connection and
    # guarantees it gets closed again automatically once we're done with it,
    # even if something goes wrong — we don't have to remember to close it
    # ourselves.
    with urllib.request.urlopen(request) as response:
        # response.read() pulls down the entire file as raw bytes (the exact
        # 1s and 0s of the PDF or HTML file — not yet interpreted as text).
        # write_bytes() then saves those bytes to our destination path on
        # disk, creating the file. After this line, the file genuinely
        # exists on your computer.
        dest_path.write_bytes(response.read())

    # Hand back the path we just saved to, so whoever called this function
    # knows exactly where to find the result.
    return dest_path


# This function is the "conductor": it doesn't download anything itself, it
# just drives the overall process by calling download() for every source we
# listed above. Keeping this separate from download() means download() stays
# focused on "get one file" and main() stays focused on "get all the files."
def main() -> None:
    # Make sure the data/raw/ folder actually exists before we try to save
    # anything into it. parents=True creates any missing parent folders too
    # (e.g. "data/" if it didn't exist); exist_ok=True means "don't complain
    # or crash if the folder is already there."
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    # .items() walks through every (url, dest_name) pair in our SOURCES
    # dictionary, one at a time. For each pair, we download that one file
    # and then print a confirmation line so we can see, in the terminal,
    # exactly what got saved and where.
    for url, dest_name in SOURCES.items():
        dest_path = download(url, dest_name)
        print(f"Saved {url} -> {dest_path}")


# This is a Python idiom that means: "only run main() if this file was
# executed directly (e.g. `python extract/download.py`), not if some other
# script merely imports this file to reuse its functions." It's what
# actually kicks off the download when you run the script.
if __name__ == "__main__":
    main()
