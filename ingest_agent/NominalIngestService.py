import multiprocessing
import uuid
if __name__ == '__main__':
    multiprocessing.freeze_support()

import os
import sys
import logging
import threading
import pathlib


# Simplified logging: all logs to service.log at DEBUG level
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

# Helper function to update pipeline status via backend REST API
def update_pipeline_status(pipeline_uuid, status_type, api_url=None):
    """
    Update pipeline status using backend REST API.
    Args:
        pipeline_uuid (str): The pipeline UUID.
        status_type (str): The new status (e.g., 'Running', 'Done', 'Ready', 'error').
        api_url (str, optional): The base API URL. If None, uses VITE_API_URL env var.
    """
    import requests
    if api_url is None:
        api_url = os.environ.get("VITE_API_URL", "http://10.6.4.58:8001")
    put_endpoint = f"{api_url}/api/pipelines/{pipeline_uuid}/status"
    payload = {"status_type": status_type}
    logging.getLogger("IadsExtractor.Monitor").debug(f"Updating pipeline status for {pipeline_uuid}: {payload}")
    try:
        resp = requests.put(put_endpoint, json=payload, timeout=10)
        resp.raise_for_status()
    except Exception as e:
        logging.getLogger("IadsExtractor.Monitor").error(f"Failed to update pipeline status for {pipeline_uuid}: {e}")

class NominalIngestService(win32serviceutil.ServiceFramework):
    _svc_name_ = "NominalIngestAgent"
    _svc_display_name_ = "Nominal Ingest Agent Service"
    _svc_description_ = "Runs the Nominal ingest agent as a Windows service."

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.stop_event = win32event.CreateEvent(None, 0, 0, None)
        self._shutdown_requested = threading.Event()
        self.shutdown_event = threading.Event()

    def SvcStop(self):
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

    def SvcDoRun(self):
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

    def monitor_redis_queue(self, redis_url="redis://10.6.4.58:6380/0", queue_name="pipelines_jobs", poll_interval=5):
        """
        Instance method version of the ingest agent queue monitor, using win32event.WaitForSingleObject for responsive shutdown.
        """
        import requests
        import redis
        import nominal
        from nominal_ingest.iads_parser.extractor import IadsExtractor
        logger = logging.getLogger("IadsExtractor.Monitor")
        try:
            logger.info(f"Starting Redis queue monitor on {queue_name}")
            r = redis.Redis.from_url(redis_url)
            while True:
                # Wait up to 1 second for stop_event, check shutdown_event as well
                rc = win32event.WaitForSingleObject(self.stop_event, 1000)
                if rc == win32event.WAIT_OBJECT_0 or self.shutdown_event.is_set():
                    logger.info("Shutdown event set. Exiting monitor loop.")
                    return
                try:
                    job_line = r.lpop(queue_name)
                    if not job_line:
                        continue

                    # Always expect a raw UUID (bytes or str), never JSON
                    if isinstance(job_line, bytes):
                        job_line = job_line.decode('utf-8')
                    pipeline_uuid = job_line.strip()
                    logger.info(f"Processing new job: pipeline_uuid={pipeline_uuid}")
                    if not pipeline_uuid:
                        raise ValueError("Job must specify 'pipeline_uuid'.")

                    # Fetch pipeline info from backend REST API
                    api_url = os.environ.get("VITE_API_URL", "http://10.6.4.58:8001")
                    pipeline_endpoint = f"{api_url}/api/pipelines/{pipeline_uuid}"
                    try:
                        resp = requests.get(pipeline_endpoint, timeout=10)
                        resp.raise_for_status()
                        pipeline_info = resp.json()
                    except Exception as e:
                        logger.error(f"Failed to fetch pipeline info for {pipeline_uuid}: {e}")
                        update_pipeline_status(pipeline_uuid, "error")
                        continue

                    logger.info(f"Pipeline info: {pipeline_info}")

                    source_dir = pipeline_info.get("source_directory", "")
                    dataset_rid = pipeline_info.get("dataset_rid", "")
                    recurring = pipeline_info.get("recurring", False)
                    ingest_uuid = pipeline_info.get("ingest_uuid", str(uuid.uuid4()))
                    asset_type = pipeline_info.get("asset_type", "")
                    asset_id = pipeline_info.get("asset_id", 1)
                    dataset_type = pipeline_info.get("dataset_type", "")
                    test_type = pipeline_info.get("test_type", "")

                    if not source_dir or not dataset_rid:
                        logger.error(f"Pipeline info missing required fields for {pipeline_uuid}")
                        update_pipeline_status(pipeline_uuid, "error")
                        continue


                    import shutil
                    flight_dir = pathlib.Path(source_dir)
                    if not flight_dir.exists():
                        logger.error(f"Source directory {source_dir} does not exist.")
                        update_pipeline_status(pipeline_uuid, "error")
                        continue

                    # Determine the parent of the code directory (works for script and PyInstaller)
                    import sys
                    if getattr(sys, 'frozen', False):
                        code_dir = pathlib.Path(sys.executable).parent
                    else:
                        code_dir = pathlib.Path(__file__).parent
                    parent_dir = code_dir.parent

                    # Use tempfile in the parent of the code directory
                    import tempfile
                    with tempfile.TemporaryDirectory(dir=parent_dir) as tmpdir:
                        local_flight_dir = pathlib.Path(tmpdir) / flight_dir.name
                        shutil.copytree(flight_dir, local_flight_dir)
                        logger.info(f"Copied {flight_dir} to {local_flight_dir}")

                        client = nominal.NominalClient.from_profile("stratolaunch")
                        ds = client.get_dataset(dataset_rid)
                        logger.info("Using dataset with rid: %s", ds.rid)

                        def hash_pfconfig_file(subfolder: pathlib.Path):
                            import hashlib
                            pfconfig_path = subfolder / "pfConfig"
                            if pfconfig_path.exists() and pfconfig_path.is_file():
                                with open(pfconfig_path, "rb") as f:
                                    contents = f.read()
                                return hashlib.sha256(contents).hexdigest()
                            else:
                                return None

                        hashes_file = local_flight_dir / ".ingested_hashes.json"
                        import json as _json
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
                                    with IadsExtractor(subfolder, client, tags={
                                        "asset_type": asset_type, 
                                        "asset_id": str(asset_id), 
                                        "dataset_type": dataset_type, 
                                        "ingest_uuid": ingest_uuid, 
                                        "test_type": test_type
                                    }) as extractor:
                                        extractor.stream_to_nominal(ds.rid)
                                    new_hashes.add(h)
                            # Update hashes file
                            all_hashes = list(ingested_hashes | new_hashes)
                            with open(hashes_file, "w") as f:
                                _json.dump(all_hashes, f)
                            update_pipeline_status(pipeline_uuid, "ready")
                        else:
                            update_pipeline_status(pipeline_uuid, "running")
                            with IadsExtractor(local_flight_dir, client, tags={
                                "asset_type": asset_type,
                                "asset_id": str(asset_id),
                                "dataset_type": dataset_type,
                                "ingest_uuid": ingest_uuid,
                                "test_type": test_type
                            }) as extractor:
                                extractor.stream_to_nominal(ds.rid)
                            update_pipeline_status(pipeline_uuid, "done")
                except Exception as e:
                    logger.error(f"Failed to process job: {job_line}\nError: {e}")
                    # Update pipeline status to error
                    pipeline_uuid = None
                    try:
                        # job_line is always a UUID string
                        if isinstance(job_line, bytes):
                            job_line = job_line.decode('utf-8')
                        pipeline_uuid = job_line.strip() if job_line else None
                        logger.info(f"Job info: pipeline_uuid={pipeline_uuid}")
                        if pipeline_uuid:
                            update_pipeline_status(pipeline_uuid, "error")
                    except Exception as status_err:
                        logger.error(f"Failed to update pipeline status to error: {status_err}")
        except Exception as top_level_exc:
            logger.exception(f"Uncaught exception in monitor_redis_queue: {top_level_exc}")

if __name__ == '__main__':
    if len(sys.argv) == 1:
        servicemanager.Initialize()
        servicemanager.PrepareToHostSingle(NominalIngestService)
        servicemanager.StartServiceCtrlDispatcher()
    else:
        win32serviceutil.HandleCommandLine(NominalIngestService)
