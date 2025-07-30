import logging
logging.basicConfig(filename='service.log', level=logging.DEBUG, format='%(asctime)s %(levelname)s %(message)s')
logging.debug("Starting NominalIngestService.py")

import os
import sys
# Force working directory to the parent of the executable (PyInstaller) or script directory
if getattr(sys, 'frozen', False):
    # Running as a PyInstaller bundle
    workdir = os.path.dirname(os.path.dirname(sys.executable))
else:
    workdir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(workdir)
logging.debug(f"Working directory forced to parent: {os.getcwd()}")

import win32serviceutil
import win32service
import win32event
import servicemanager
import threading
import sys

# Import the main ingest agent logic (with graceful shutdown)
try:
    from NominalIngestAgent import monitor_redis_queue, shutdown_event
    logging.debug("Imported NominalIngestAgent")
except Exception as e:
    logging.exception("Failed to import NominalIngestAgent")
    raise

class NominalIngestService(win32serviceutil.ServiceFramework):
    _svc_name_ = "NominalIngestAgent"
    _svc_display_name_ = "Nominal Ingest Agent Service"
    _svc_description_ = "Runs the Nominal ingest agent as a Windows service."

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.stop_event = win32event.CreateEvent(None, 0, 0, None)
        self.worker_thread = None
        self.healthcheck_thread = None
        self._shutdown_requested = threading.Event()

    def health_check_loop(self):
        """
        Periodically check if the worker thread is alive. If not, log and shut down the service.
        Always log health status to service.log, even if healthy.
        """
        logging.info("Health check thread started.")
        poll_count = 0
        while not self._shutdown_requested.is_set():
            poll_count += 1
            if self.worker_thread is not None:
                alive = self.worker_thread.is_alive()
                logging.info(f"[HealthCheck] Poll {poll_count}: worker_thread alive = {alive}")
                if not alive:
                    logging.error("[HealthCheck] Worker thread has died unexpectedly. Dumping info and shutting down service.")
                    servicemanager.LogErrorMsg("NominalIngestAgent: Worker thread died. Service shutting down.")
                    shutdown_event.set()
                    win32event.SetEvent(self.stop_event)
                    self._shutdown_requested.set()
                    break
            else:
                logging.warning(f"[HealthCheck] Poll {poll_count}: worker_thread is None.")
            # Poll every 5 seconds
            self._shutdown_requested.wait(5)
        logging.info("Health check thread exiting.")

    def SvcStop(self):
        try:
            logging.info("SvcStop called")
            servicemanager.LogInfoMsg("NominalIngestAgent: Service stop requested.")
            self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
            # Signal the agent to shut down gracefully
            shutdown_event.set()
            self._shutdown_requested.set()
            win32event.SetEvent(self.stop_event)
            if self.worker_thread:
                self.worker_thread.join()  # Wait indefinitely for graceful exit
            if self.healthcheck_thread:
                self.healthcheck_thread.join(timeout=10)
            logging.info("SvcStop completed")
        except Exception as e:
            logging.exception("Exception in SvcStop")
            raise

    def SvcDoRun(self):
        try:
            logging.info("SvcDoRun entered")
            servicemanager.LogInfoMsg("NominalIngestAgent: Service starting.")
            logging.info("NominalIngestAgent: Service starting.")
            # Ensure shutdown_event is clear before starting
            shutdown_event.clear()
            self._shutdown_requested.clear()
            self.worker_thread = threading.Thread(target=monitor_redis_queue, name="NominalIngestWorker")
            self.worker_thread.start()
            logging.info("Worker thread started")
            # Start health check thread
            self.healthcheck_thread = threading.Thread(target=self.health_check_loop, name="HealthCheckThread")
            self.healthcheck_thread.start()
            # Wait for stop event
            win32event.WaitForSingleObject(self.stop_event, win32event.INFINITE)
            servicemanager.LogInfoMsg("NominalIngestAgent: Service stopped.")
            logging.info("NominalIngestAgent: Service stopped.")
        except Exception as e:
            logging.exception("Exception in SvcDoRun")
            raise

if __name__ == '__main__':
    if len(sys.argv) > 1:
        # Called by Windows shell. Handling arguments such as: install, remove, start, stop, etc.
        win32serviceutil.HandleCommandLine(NominalIngestService)
    else:
        # Called by Windows Service Control Manager (no args)
        servicemanager.Initialize()
        servicemanager.PrepareToHostSingle(NominalIngestService)
        servicemanager.StartServiceCtrlDispatcher()
