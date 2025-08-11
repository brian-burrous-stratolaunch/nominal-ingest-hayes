import sys
import pathlib
import logging
import nominal
from iads_parser.extractor import IadsExtractor

logging.basicConfig(level=logging.INFO)

def main():
    if len(sys.argv) != 8:
        print("Usage: python ingest_cmd.py <source_directory> <dataset_rid> <ingest_uuid> <asset_type> <asset_id> <dataset_type> <test_type>")
        sys.exit(1)

    source_directory = pathlib.Path(sys.argv[1])
    dataset_rid = sys.argv[2]
    ingest_uuid = sys.argv[3]
    asset_type = sys.argv[4]
    asset_id = sys.argv[5]
    dataset_type = sys.argv[6]
    test_type = sys.argv[7]

    if not source_directory.exists() or not source_directory.is_dir():
        print(f"Error: Source directory '{source_directory}' does not exist or is not a directory.")
        sys.exit(1)

    client = nominal.NominalClient.from_profile("stratolaunch")

    tags = {
        "ingest_uuid": ingest_uuid,
        "asset_type": asset_type,
        "asset_id": str(asset_id),
        "dataset_type": dataset_type,
        "test_type": test_type
    }

    with IadsExtractor(source_directory, client, tags=tags) as extractor:
        extractor.stream_to_nominal(dataset_rid)

if __name__ == "__main__":
    main()
