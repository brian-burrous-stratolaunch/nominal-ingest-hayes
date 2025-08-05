import datetime
import logging
import pathlib
import threading
from abc import ABC, abstractmethod

import pythoncom
import win32com.client

from iads_parser.timestamp_utils import irig_from_timestamp

logger = logging.getLogger(__name__)


class ThreadLocalSingletonBase(ABC):
    """Abstract base class for thread-local singletons.
    Subclasses will each get their own thread-local instances.
    """

    def __new__(cls, *args, **kwargs):
        """Initialize class to only create thread-local storage and keep one global instance"""
        # Create thread-local storage attribute if it doesn't exist for this class
        if not hasattr(cls, "_thread_local"):
            logger.debug("Creating thread local storage for class %s", cls)
            cls._thread_local = threading.local()

        # Get or create instance for current thread
        if not hasattr(cls._thread_local, "instance"):
            logger.debug("Creating instance for %s (thread=%s)", cls, threading.current_thread().ident)
            cls._thread_local.instance = super(ThreadLocalSingletonBase, cls).__new__(cls)
            cls._thread_local.init_called = False

        return cls._thread_local.instance

    def __init__(self, *args, **kwargs):
        """Initializer to initialize exactly one object per thread"""
        # Only initialize once per thread
        if not self.__class__._thread_local.init_called:
            logger.debug("Initializing instance for %s (thread=%s)", type(self), threading.current_thread().ident)
            self._initialize(*args, **kwargs)
            self.__class__._thread_local.init_called = True

    @abstractmethod
    def _initialize(self, *args, **kwargs):
        """Abstract method that subclasses must implement to initialize their instances.
        This is called only once per thread.
        """
        pass


class IadsreadWrapper(ThreadLocalSingletonBase):
    def _initialize(self) -> None:
        logger.debug("initializing iadsread (thread=%s)", threading.current_thread().ident)
        pythoncom.CoInitialize()
        self._iads_client = win32com.client.Dispatch("IadsDataInterfaces.iadsread")

    def iadsread(self, *args, **kwargs):
        return self._iads_client.iadsread(*args, **kwargs)


def iadsread(
    source_path: pathlib.Path,
    *,
    irig_start: datetime.datetime| None = None,
    irig_end: datetime.datetime| None = None,
    num_seconds: float | None = None,
    parameters: list[str] | None = None,
    query: bool = False,
    archive_info: bool = False,
    decimation_factor: int = 1,
    output_sample_rate: float | None = None,
    exception_on_no_data: bool = False,
):
    """Thread/process safe way of importing and executing iadsread() such that each unique thread has
    its very own dispatch client to the underlying windows COM object
    """  # noqa: D402
    assert source_path.exists()
    assert None in (irig_end, num_seconds)

    # Default keyword arguments for iadsread
    kwargs = {
        "DecimationFactor": str(decimation_factor),
        "ReturnDataAtSameSR": int(True),
        "ReturnTimeVector": int(True),
        "TimeFormat": int(False),
        "ExceptionOnNoData": int(exception_on_no_data),
    }

    start: str | float = ""
    if isinstance(irig_start, datetime.datetime):
        start = irig_from_timestamp(irig_start)

    end: str | float = ""
    if isinstance(irig_end, datetime.datetime):
        end = irig_from_timestamp(irig_end)
    elif num_seconds is not None:
        end = num_seconds

    if (start or end) and output_sample_rate is None:
        raise ValueError("If start, duration, or end parameters are provided, sample rate must be provided")
    elif output_sample_rate is not None:
        kwargs["OutputSampleRate"] = output_sample_rate

    if parameters is None:
        parameters = []
    param_str = ",".join(parameters)

    if query:
        param_str = f"? {param_str}"

    args: list[str | float] = [str(source_path)]
    if not archive_info:
        args.extend(
            [
                start,
                end,
                param_str,
                ",".join([f"{key},{value}" for key, value in kwargs.items()]),
            ]
        )

    # Get thread-local client to iadsread
    wrapper = IadsreadWrapper()

    logger.debug("Calling iadsread(%s)", ",".join([str(a) for a in args]))
    return wrapper.iadsread(*args)
