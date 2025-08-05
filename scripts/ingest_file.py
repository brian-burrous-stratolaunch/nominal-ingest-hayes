import pathlib
import logging
import nominal
from iads_parser.extractor import IadsExtractor

# --------- Variables ---------
# Set these before running
SOURCE_DIRECTORY = r"C:\path\to\your\source_directory"  # e.g., r"C:\Data\IADS_Flight_01"
DATASET_RID = "ri.catalog.cerulean-staging.dataset.XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX"

logging.basicConfig(level=logging.INFO)

def main():
    source_directory = pathlib.Path(SOURCE_DIRECTORY)
    dataset_rid = DATASET_RID

    if not source_directory.exists() or not source_directory.is_dir():
        print(f"Error: Source directory '{source_directory}' does not exist or is not a directory.")
        return

    client = nominal.NominalClient.from_profile("stratolaunch")

    with IadsExtractor(source_directory, client) as extractor:
        extractor.stream_to_nominal(dataset_rid)

if __name__ == "__main__":
    main()
