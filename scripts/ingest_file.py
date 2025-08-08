import pathlib
import logging
import nominal
from iads_parser.extractor import IadsExtractor


# --------- Variables ---------
# Set these before running
SOURCE_DIRECTORY = r"C:\path\to\your\source_directory"  # e.g., r"C:\Data\IADS_Flight_01"
DATASET_RID = "ri.catalog.cerulean-staging.dataset.XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX"
INGEST_UUID = "your-ingest-uuid"  # e.g., str(uuid.uuid4())
ASSET_TYPE = "your-asset-type"    # e.g., "flight"
ASSET_ID = 1                      # e.g., 123
DATASET_TYPE = "your-dataset-type"# e.g., "telemetry"
TEST_TYPE = "your-test-type"      # e.g., "static"

logging.basicConfig(level=logging.INFO)

def main():
    source_directory = pathlib.Path(SOURCE_DIRECTORY)
    dataset_rid = DATASET_RID

    if not source_directory.exists() or not source_directory.is_dir():
        print(f"Error: Source directory '{source_directory}' does not exist or is not a directory.")
        return

    client = nominal.NominalClient.from_profile("stratolaunch")

    tags = {
        "ingest_uuid": INGEST_UUID,
        "asset_type": ASSET_TYPE,
        "asset_id": str(ASSET_ID),
        "dataset_type": DATASET_TYPE,
        "test_type": TEST_TYPE
    }

    with IadsExtractor(source_directory, client, tags=tags) as extractor:
        extractor.stream_to_nominal(dataset_rid)

if __name__ == "__main__":
    main()
