# Patch for PyInstaller multiprocessing
import multiprocessing
if __name__ == '__main__':
    multiprocessing.freeze_support()

# Ensure that working directory is correct
import os
import sys
if getattr(sys, 'frozen', False):
    workdir = os.path.dirname(os.path.dirname(sys.executable))
else:
    workdir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(workdir)

# Setup logger
import logging
logging.basicConfig(
    filename='ingest_agent.log',
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s %(message)s'
)

# Helper function to update pipeline status via backend REST API
def update_pipeline_status(pipeline_uuid, status_type, api_url=None):
    """
    Update pipeline status using backend REST API.
    Args:
        pipeline_uuid (str): The pipeline UUID.
        status_type (str): The new status (e.g., 'Running', 'Done', 'Ready', 'error').
        api_url (str, optional): The base API URL. If None, uses VITE_API_URL env var.
    """
    if api_url is None:
        import os
        api_url = os.environ.get("VITE_API_URL", "http://localhost:8000")
    endpoint = f"{api_url}/pipelines/{pipeline_uuid}/status"
    payload = {"status_type": status_type}
    try:
        resp = requests.put(endpoint, json=payload, timeout=10)
        resp.raise_for_status()
    except Exception as e:
        logging.getLogger("IadsExtractor.Monitor").error(f"Failed to update pipeline status for {pipeline_uuid}: {e}")


import time
import logging
import json
import pathlib
import nominal
from iads_parser.extractor import IadsExtractor
import redis
import requests
import threading

# Graceful shutdown event
shutdown_event = threading.Event()

def monitor_redis_queue(redis_url="redis://10.6.4.58:6380/0", queue_name="rq:queue:pipelines", poll_interval=5):
    """
    NominalIngestAgent: Automated Ingest Job Processor for Nominal (Redis Queue Version)
    -----------------------------------------------------------------
    This agent polls a Redis queue for ingest jobs and processes them automatically.
    Each job should be a JSON string with at least:
      - source_dir: (str) Path to the ingest directory
      - dataset_rid: (str) Nominal dataset RID
      - poll_interval: (int) How often to poll the queue (default 5 seconds)
    After ingest, sets pipeline status to 'Done' (if not recurring) or 'Ready' (if recurring).
    """
    logger = logging.getLogger("IadsExtractor.Monitor")
    try:
        logger.info(f"Starting Redis queue monitor on {queue_name}")
        r = redis.Redis.from_url(redis_url)
        while not shutdown_event.is_set():
            try:
                job_line = r.lpop(queue_name)
                if not job_line:
                    # Check for shutdown before sleeping
                    for _ in range(poll_interval):
                        if shutdown_event.is_set():
                            logger.info("Shutdown event set. Exiting monitor loop.")
                            return
                        time.sleep(1)
                    continue

                job_data = json.loads(job_line)
                logger.info(f"Processing new job: {job_data}")

                pipeline_uuid = job_data.get("pipeline_uuid", "")
                if not pipeline_uuid:
                    raise ValueError("Job must specify 'pipeline_uuid'.")

                # Fetch pipeline info from backend REST API
                import os
                api_url = os.environ.get("VITE_API_URL", "http://localhost:8000")
                pipeline_endpoint = f"{api_url}/pipelines/{pipeline_uuid}"
                try:
                    resp = requests.get(pipeline_endpoint, timeout=10)
                    resp.raise_for_status()
                    pipeline_info = resp.json()
                except Exception as e:
                    logger.error(f"Failed to fetch pipeline info for {pipeline_uuid}: {e}")
                    update_pipeline_status(pipeline_uuid, "error")
                    time.sleep(poll_interval)
                    continue

                source_dir = pipeline_info.get("source_dir", "")
                dataset_rid = pipeline_info.get("dataset_rid", "")
                recurring = pipeline_info.get("recurring", False)

                if not source_dir or not dataset_rid:
                    logger.error(f"Pipeline info missing required fields for {pipeline_uuid}")
                    update_pipeline_status(pipeline_uuid, "error")
                    time.sleep(poll_interval)
                    continue

                flight_dir = pathlib.Path(source_dir)
                if not flight_dir.exists():
                    logger.error(f"Source directory {source_dir} does not exist.")
                    update_pipeline_status(pipeline_uuid, "error")
                    time.sleep(poll_interval)
                    continue

                client = nominal.NominalClient.from_profile("stratolaunch")
                ds = client.get_dataset(dataset_rid)
                logger.info("Using dataset with rid: %s", ds.rid)

                def hash_pfconfig_file(subfolder: pathlib.Path):
                    """Hash the contents of pfConfig file in the subfolder."""
                    import hashlib
                    pfconfig_path = subfolder / "pfConfig"
                    if pfconfig_path.exists() and pfconfig_path.is_file():
                        with open(pfconfig_path, "rb") as f:
                            contents = f.read()
                        return hashlib.sha256(contents).hexdigest()
                    else:
                        return None

                hashes_file = flight_dir / ".ingested_hashes.json"
                import json as _json
                if recurring:
                    # Load previous hashes
                    if hashes_file.exists():
                        with open(hashes_file, "r") as f:
                            ingested_hashes = set(_json.load(f))
                    else:
                        ingested_hashes = set()
                    # Find subfolders
                    subfolders = [p for p in flight_dir.iterdir() if p.is_dir()]
                    new_hashes = set()
                    for subfolder in subfolders:
                        h = hash_pfconfig_file(subfolder)
                        if h and h not in ingested_hashes:
                            logger.info(f"Ingesting new subfolder: {subfolder}")
                            update_pipeline_status(pipeline_uuid, "Running")
                            # FOR QUEST: REPLACE WITH RELEVANT INGEST CODE
                            with IadsExtractor(subfolder, client) as extractor:
                                extractor.stream_to_nominal(ds.rid)
                            new_hashes.add(h)
                    # Update hashes file
                    all_hashes = list(ingested_hashes | new_hashes)
                    with open(hashes_file, "w") as f:
                        _json.dump(all_hashes, f)
                    update_pipeline_status(pipeline_uuid, "Ready")
                else:
                    update_pipeline_status(pipeline_uuid, "Running")
                    with IadsExtractor(flight_dir, client) as extractor:
                        extractor.stream_to_nominal(ds.rid)
                    update_pipeline_status(pipeline_uuid, "Done")
            except Exception as e:
                logger.error(f"Failed to process job: {job_line}\nError: {e}")
                # Update pipeline status to error
                pipeline_uuid = None
                try:
                    job_data = json.loads(job_line) if job_line else None
                    if job_data:
                        pipeline_uuid = job_data.get("pipeline_uuid", None)
                    if pipeline_uuid:
                        update_pipeline_status(pipeline_uuid, "error")
                except Exception as status_err:
                    logger.error(f"Failed to update pipeline status to error: {status_err}")
            # Check for shutdown before sleeping
            for _ in range(poll_interval):
                if shutdown_event.is_set():
                    logger.info("Shutdown event set. Exiting monitor loop.")
                    return
                time.sleep(1)
    except Exception as top_level_exc:
        logger.exception(f"Uncaught exception in monitor_redis_queue: {top_level_exc}")