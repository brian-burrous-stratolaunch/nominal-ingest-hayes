import logging
logging.basicConfig(filename='service.log', level=logging.DEBUG, format='%(asctime)s %(levelname)s %(message)s')
logging.debug("Starting NominalIngestService.py")
print("Starting NominalIngestService.py")
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
logging.debug(f"Set working directory to {os.getcwd()}")
print("Set working directory to", os.getcwd())
import win32serviceutil
logging.debug("Imported win32serviceutil")
print("Imported win32serviceutil")
import win32service
logging.debug("Imported win32service")
print("Imported win32service")
import win32event
logging.debug("Imported win32event")
print("Imported win32event")
import servicemanager
logging.debug("Imported servicemanager")
print("Imported servicemanager")
import threading
logging.debug("Imported threading")
print("Imported threading")
import time
logging.debug("Imported time")
print("Imported time")
import sys
logging.debug("Imported sys")
print("Imported sys")
# Import the main ingest agent logic (with graceful shutdown)
try:
    from NominalIngestAgent import monitor_redis_queue, shutdown_event
    logging.debug("Imported NominalIngestAgent")
    print("Imported NominalIngestAgent")
except Exception as e:
    logging.exception("Failed to import NominalIngestAgent")
    print(f"Failed to import NominalIngestAgent: {e}")
    raise

class NominalIngestService(win32serviceutil.ServiceFramework):
    _svc_name_ = "NominalIngestAgent"
    _svc_display_name_ = "Nominal Ingest Agent Service"
    _svc_description_ = "Runs the Nominal ingest agent as a Windows service."

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.stop_event = win32event.CreateEvent(None, 0, 0, None)
        self.worker_thread = None

    def SvcStop(self):
        try:
            logging.info("SvcStop called")
            servicemanager.LogInfoMsg("NominalIngestAgent: Service stop requested.")
            self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
            # Signal the agent to shut down gracefully
            shutdown_event.set()
            win32event.SetEvent(self.stop_event)
            if self.worker_thread:
                self.worker_thread.join()  # Wait indefinitely for graceful exit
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
            self.worker_thread = threading.Thread(target=monitor_redis_queue)
            self.worker_thread.start()
            logging.info("Worker thread started")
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
