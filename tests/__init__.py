"""Test package for All-in-One Assistant Pro."""

import os

#: No test ever downloads a model: the streaming one is 28 MB, and a test that
#: fetched it would be slow, would need a network, and would leave a thread
#: behind in the window tests.
os.environ.setdefault("AIO_NO_MODEL_DOWNLOAD", "1")
