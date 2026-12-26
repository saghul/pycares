#!/usr/bin/env python3
"""Script to test that a forked child destroys the channels it closes."""

import os
import socket
import sys
import time

import pycares


def num_threads():
    return len(os.listdir("/proc/self/task"))


# A server that never answers, so the query is still pending at the fork
server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
server.bind(("127.0.0.1", 0))

# Starts the shutdown thread in the parent
inherited = pycares.Channel(servers=[f"127.0.0.1:{server.getsockname()[1]}"])
inherited.query("example.com", pycares.QUERY_TYPE_A, callback=lambda *args: None)

pid = os.fork()
if pid == 0:
    inherited.close()
    pycares.Channel().close()  # starts the shutdown thread in the child
    time.sleep(0.5)
    before = num_threads()
    for _ in range(10):
        pycares.Channel().close()
    deadline = time.monotonic() + 10
    while num_threads() > before and time.monotonic() < deadline:
        time.sleep(0.05)
    leaked = num_threads() - before
    print(f"{leaked} threads leaked", flush=True)
    os._exit(1 if leaked > 0 else 0)

_, status = os.waitpid(pid, 0)
sys.exit(os.waitstatus_to_exitcode(status))
