import win32serviceutil
import win32service
import win32event
import servicemanager
import threading
import time
import sys

# Import the main ingest agent logic (with graceful shutdown)
from NominalIngestAgent import monitor_redis_queue, shutdown_event

class NominalIngestService(win32serviceutil.ServiceFramework):
    _svc_name_ = "NominalIngestAgent"
    _svc_display_name_ = "Nominal Ingest Agent Service"
    _svc_description_ = "Runs the Nominal ingest agent as a Windows service."

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.stop_event = win32event.CreateEvent(None, 0, 0, None)
        self.worker_thread = None

    def SvcStop(self):
        servicemanager.LogInfoMsg("NominalIngestAgent: Service stop requested.")
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        # Signal the agent to shut down gracefully
        shutdown_event.set()
        win32event.SetEvent(self.stop_event)
        if self.worker_thread:
            self.worker_thread.join()  # Wait indefinitely for graceful exit

    def SvcDoRun(self):
        servicemanager.LogInfoMsg("NominalIngestAgent: Service starting.")
        # Ensure shutdown_event is clear before starting
        shutdown_event.clear()
        self.worker_thread = threading.Thread(target=monitor_redis_queue)
        self.worker_thread.start()
        # Wait for stop event
        win32event.WaitForSingleObject(self.stop_event, win32event.INFINITE)
        servicemanager.LogInfoMsg("NominalIngestAgent: Service stopped.")

if __name__ == '__main__':
    win32serviceutil.HandleCommandLine(NominalIngestService)
