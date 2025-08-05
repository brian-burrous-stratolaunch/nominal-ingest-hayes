import sys
import pathlib
import logging
import nominal
from iads_parser.extractor import IadsExtractor

logging.basicConfig(level=logging.INFO)

def main():
    if len(sys.argv) != 3:
        print("Usage: python single_ingest.py <source_directory> <dataset_rid>")
        sys.exit(1)

    source_directory = pathlib.Path(sys.argv[1])
    dataset_rid = sys.argv[2]

    if not source_directory.exists() or not source_directory.is_dir():
        print(f"Error: Source directory '{source_directory}' does not exist or is not a directory.")
        sys.exit(1)

    client = nominal.NominalClient.from_profile("stratolaunch")

    with IadsExtractor(source_directory, client) as extractor:
        extractor.stream_to_nominal(dataset_rid)

if __name__ == "__main__":
    main()
