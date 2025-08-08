import multiprocessing
import uuid
import os
import sys
import logging
import threading
import pathlib


if __name__ == '__main__':
    multiprocessing.freeze_support()


# Simplified logging: all logs to service.log at DEBUG level
"""
NominalIngestService.py
-----------------------
Windows service for ingesting pipeline jobs from a Redis queue, copying data locally, and streaming to Nominal.
"""

logging.basicConfig(
    filename='service.log',
    level=logging.DEBUG,
    format='%(asctime)s %(levelname)s %(name)s %(message)s'
)
logging.debug("Starting NominalIngestService.py")


# Windows service imports
import win32serviceutil
import win32service
import win32event
import servicemanager


# --- CONFIGURATION ---
from typing import Optional, Any

def get_env(key: str, default: Optional[str] = None) -> str:
    return os.environ.get(key, default)

API_URL: str = get_env("NOMINAL_API_URL", "http://10.6.4.58:8001")
REDIS_URL: str = get_env("NOMINAL_REDIS_URL", "redis://10.6.4.58:6380/0")
QUEUE_NAME: str = get_env("NOMINAL_QUEUE_NAME", "pipelines_jobs")

def update_pipeline_status(pipeline_uuid: str, status_type: str, api_url: Optional[str] = None) -> None:
    """
    Update pipeline status using backend REST API.
    Args:
        pipeline_uuid (str): The pipeline UUID.
        status_type (str): The new status (e.g., 'Running', 'Done', 'Ready', 'error').
        api_url (str, optional): The base API URL. If None, uses NOMINAL_API_URL env var.
    """
    import requests
    if api_url is None:
        api_url = API_URL
    put_endpoint = f"{api_url}/api/pipelines/{pipeline_uuid}/status"
    payload = {"status_type": status_type}
    logging.getLogger("IadsExtractor.Monitor").debug(f"Updating pipeline status for {pipeline_uuid}: {payload}")
    try:
        resp = requests.put(put_endpoint, json=payload, timeout=10)
        resp.raise_for_status()
    except Exception as e:
        logging.getLogger("IadsExtractor.Monitor").error(f"Failed to update pipeline status for {pipeline_uuid}: {e}")


class NominalIngestService(win32serviceutil.ServiceFramework):
    """
    Windows service for monitoring a Redis queue and ingesting pipeline jobs into Nominal.
    """

    def _get_pipeline_info(self, pipeline_uuid: str, logger: logging.Logger) -> Optional[dict]:
        """
        Fetch pipeline info from the backend REST API. Retries on transient errors.
        """
        import requests
        import time
        api_url = API_URL
        pipeline_endpoint = f"{api_url}/api/pipelines/{pipeline_uuid}"
        max_retries = 3
        for attempt in range(1, max_retries + 1):
            try:
                resp = requests.get(pipeline_endpoint, timeout=10)
                resp.raise_for_status()
                return resp.json()
            except Exception as e:
                logger.warning(f"Attempt {attempt}: Failed to fetch pipeline info for {pipeline_uuid}: {e}")
                if attempt == max_retries:
                    logger.exception(f"Failed to fetch pipeline info for {pipeline_uuid} after {max_retries} attempts")
                    update_pipeline_status(pipeline_uuid, "error")
                    return None
                time.sleep(2 * attempt)
        import requests
        api_url = API_URL
        pipeline_endpoint = f"{api_url}/api/pipelines/{pipeline_uuid}"
        try:
            resp = requests.get(pipeline_endpoint, timeout=10)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logger.exception(f"Failed to fetch pipeline info for {pipeline_uuid}")
            update_pipeline_status(pipeline_uuid, "error")
            return None

    def _copy_to_local(self, source_dir: str, logger: logging.Logger) -> Optional[pathlib.Path]:
        """
        Copy the source directory to a local temp directory for fast access. Retries on transient errors.
        Returns (local_flight_dir, tmpdir) or None on failure.
        """
        import shutil
        import sys
        import tempfile
        flight_dir = pathlib.Path(source_dir)
        if not flight_dir.exists():
            logger.error(f"Source directory {source_dir} does not exist.")
            return None
        if getattr(sys, 'frozen', False):
            code_dir = pathlib.Path(sys.executable).parent
        else:
            code_dir = pathlib.Path(__file__).parent
        parent_dir = code_dir.parent
        import time
        max_retries = 3
        for attempt in range(1, max_retries + 1):
            try:
                tmpdir = tempfile.TemporaryDirectory(dir=parent_dir)
                local_flight_dir = pathlib.Path(tmpdir.name) / flight_dir.name
                shutil.copytree(flight_dir, local_flight_dir)
                logger.info(f"Copied {flight_dir} to {local_flight_dir}")
                return local_flight_dir, tmpdir
            except Exception as e:
                logger.warning(f"Attempt {attempt}: Failed to copy {flight_dir} to local temp dir: {e}")
                if attempt == max_retries:
                    logger.exception(f"Failed to copy {flight_dir} to local temp dir after {max_retries} attempts")
                    return None
                time.sleep(2 * attempt)

    def _ingest_pipeline(self, pipeline_info: dict, local_flight_dir: pathlib.Path, logger: logging.Logger) -> None:
        """
        Ingest the pipeline data into Nominal, handling recurring and one-time jobs.
        Updates pipeline status and logs errors as needed.
        """
        import nominal
        from nominal_ingest.iads_parser.extractor import IadsExtractor
        import uuid
        import json as _json

        def hash_pfconfig_file(subfolder: pathlib.Path) -> Optional[str]:
            import hashlib
            pfconfig_path = subfolder / "pfConfig"
            if pfconfig_path.exists() and pfconfig_path.is_file():
                with open(pfconfig_path, "rb") as f:
                    contents = f.read()
                return hashlib.sha256(contents).hexdigest()
            else:
                return None

        pipeline_uuid = pipeline_info.get("pipeline_uuid")
        dataset_rid = pipeline_info.get("dataset_rid", "")
        recurring = pipeline_info.get("recurring", False)
        ingest_uuid = pipeline_info.get("ingest_uuid", str(uuid.uuid4()))
        asset_type = pipeline_info.get("asset_type", "")
        asset_id = pipeline_info.get("asset_id", 1)
        dataset_type = pipeline_info.get("dataset_type", "")
        test_type = pipeline_info.get("test_type", "")

        try:
            client = nominal.NominalClient.from_profile("stratolaunch")
            ds = client.get_dataset(dataset_rid)
            logger.info("Using dataset with rid: %s", ds.rid)
        except Exception as e:
            logger.exception("Failed to initialize Nominal client or dataset")
            update_pipeline_status(pipeline_uuid, "error")
            return

        hashes_file = local_flight_dir / ".ingested_hashes.json"
        try:
            if recurring:
                # Load previous hashes
                if hashes_file.exists():
                    with open(hashes_file, "r") as f:
                        ingested_hashes = set(_json.load(f))
                else:
                    ingested_hashes = set()
                # Find subfolders
                subfolders = [p for p in local_flight_dir.iterdir() if p.is_dir()]
                new_hashes = set()
                for subfolder in subfolders:
                    h = hash_pfconfig_file(subfolder)
                    if h and h not in ingested_hashes:
                        logger.info(f"Ingesting new subfolder: {subfolder}")
                        update_pipeline_status(pipeline_uuid, "running")
                        try:
                            with IadsExtractor(subfolder, client, tags={
                                "asset_type": asset_type, 
                                "asset_id": str(asset_id), 
                                "dataset_type": dataset_type, 
                                "ingest_uuid": ingest_uuid, 
                                "test_type": test_type
                            }) as extractor:
                                extractor.stream_to_nominal(ds.rid)
                        except Exception as e:
                            logger.exception(f"Failed to ingest subfolder {subfolder}")
                            update_pipeline_status(pipeline_uuid, "error")
                            continue
                        new_hashes.add(h)
                # Update hashes file
                all_hashes = list(ingested_hashes | new_hashes)
                with open(hashes_file, "w") as f:
                    _json.dump(all_hashes, f)
                update_pipeline_status(pipeline_uuid, "ready")
            else:
                update_pipeline_status(pipeline_uuid, "running")
                try:
                    with IadsExtractor(local_flight_dir, client, tags={
                        "asset_type": asset_type,
                        "asset_id": str(asset_id),
                        "dataset_type": dataset_type,
                        "ingest_uuid": ingest_uuid,
                        "test_type": test_type
                    }) as extractor:
                        extractor.stream_to_nominal(ds.rid)
                except Exception as e:
                    logger.exception(f"Failed to ingest directory {local_flight_dir}")
                    update_pipeline_status(pipeline_uuid, "error")
                    return
                update_pipeline_status(pipeline_uuid, "done")
        except Exception as e:
            logger.exception("Error during ingest or hash update")
            update_pipeline_status(pipeline_uuid, "error")
            return
        

    _svc_name_ = "NominalIngestAgent"
    _svc_display_name_ = "Nominal Ingest Agent Service"
    _svc_description_ = "Runs the Nominal ingest agent as a Windows service."

    def __init__(self, args: Any):
        """
        Initialize the Windows service and its shutdown events.
        """
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.stop_event = win32event.CreateEvent(None, 0, 0, None)
        self._shutdown_requested = threading.Event()
        self.shutdown_event = threading.Event()

    def SvcStop(self) -> None:
        """
        Handle service stop event and signal shutdown.
        """
        try:
            logging.info("SvcStop called")
            servicemanager.LogInfoMsg("NominalIngestAgent: Service stop requested.")
            self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
            # Signal the agent to shut down gracefully
            self.shutdown_event.set()
            self._shutdown_requested.set()
            win32event.SetEvent(self.stop_event)
            logging.info("SvcStop completed")
        except Exception as e:
            logging.exception("Exception in SvcStop")
            raise

    def SvcDoRun(self) -> None:
        """
        Main entry point for the Windows service.
        """
        try:
            logging.info("SvcDoRun entered")
            servicemanager.LogInfoMsg("NominalIngestAgent: Service starting.")
            # Log to Windows Event Log as in the template
            servicemanager.LogMsg(servicemanager.EVENTLOG_INFORMATION_TYPE,
                                  servicemanager.PYS_SERVICE_STARTED,
                                  (self._svc_name_,''))
            logging.info("NominalIngestAgent: Service starting.")
            # Ensure shutdown_event is clear before starting
            self.shutdown_event.clear()
            self._shutdown_requested.clear()

            # Report service as running before starting the main loop
            logging.info("NominalIngestAgent: Reported service status as running.")
            self.ReportServiceStatus(win32service.SERVICE_RUNNING)

            # Run the ingest agent loop directly (blocking)
            logging.info("NominalIngestAgent: Entering main loop.")
            self.monitor_redis_queue()

            servicemanager.LogInfoMsg("NominalIngestAgent: Service stopped.")
            logging.info("NominalIngestAgent: Service stopped.")
        except Exception as e:
            logging.exception("Exception in SvcDoRun")
            raise

    def monitor_redis_queue(
        self,
        redis_url: Optional[str] = None,
        queue_name: Optional[str] = None,
        poll_interval: int = 5
    ) -> None:
        """
        Main ingest loop: monitors Redis queue, processes jobs, and handles shutdown.
        Retries Redis connection on transient failures.
        """
        import redis
        logger = logging.getLogger("IadsExtractor.Monitor")
        redis_url = redis_url or REDIS_URL
        queue_name = queue_name or QUEUE_NAME

        try:
            logger.info(f"Starting Redis queue monitor on {queue_name}")

            # Create a Redis connection
            try:
                import redis
                r = redis.Redis.from_url(redis_url)
            except Exception as e:
                logger.exception(f"Failed to connect to Redis at {redis_url}")
                return
            
            while True:
                # Wait for shutdown event
                rc = win32event.WaitForSingleObject(self.stop_event, 1000)
                if rc == win32event.WAIT_OBJECT_0 or self.shutdown_event.is_set():
                    logger.info("Shutdown event set. Exiting monitor loop.")
                    return
                try:
                    # Pop job from Redis queue
                    try:
                        job_line = r.lpop(queue_name)
                    except Exception as e:
                        logger.exception(f"Failed to lpop from Redis queue {queue_name}")
                        continue
                    if not job_line:
                        continue
                    if isinstance(job_line, bytes):
                        job_line = job_line.decode('utf-8')
                    pipeline_uuid = job_line.strip()

                    logger.info(f"Processing new job: pipeline_uuid={pipeline_uuid}")

                    if not pipeline_uuid:
                        logger.error("Job must specify 'pipeline_uuid'.")
                        continue

                    # Get pipeline information
                    pipeline_info = self._get_pipeline_info(pipeline_uuid, logger)
                    if not pipeline_info:
                        continue

                    # Copy data files to local directory
                    local_result = self._copy_to_local(pipeline_info.get("source_directory", ""), logger)
                    if not local_result:
                        update_pipeline_status(pipeline_uuid, "error")
                        continue
                    local_flight_dir, tmpdir = local_result

                    # Ingest the pipeline
                    try:
                        self._ingest_pipeline(pipeline_info, local_flight_dir, logger)
                    finally:
                        tmpdir.cleanup()

                except Exception as e:
                    logger.exception("Failed to process job loop")
        except Exception as top_level_exc:
            logger.exception(f"Uncaught exception in monitor_redis_queue: {top_level_exc}")

if __name__ == '__main__':
    if len(sys.argv) == 1:
        servicemanager.Initialize()
        servicemanager.PrepareToHostSingle(NominalIngestService)
        servicemanager.StartServiceCtrlDispatcher()
    else:
        win32serviceutil.HandleCommandLine(NominalIngestService)
