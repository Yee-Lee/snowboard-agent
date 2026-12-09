#!/usr/bin/python3
"""Control the local Snowboard management service."""

import argparse
import json
import socket
import sys
import time

SOCKET_PATH = "/run/snowboard/control.sock"
LIMIT = 4096
IO_SECONDS = 5
COMMANDS = ("start", "stop", "restart", "status")
SUCCESS = {"ACCEPTED", "STATUS", "ALREADY_ACTIVE", "ALREADY_STOPPING", "ALREADY_STOPPED"}
REJECTED = {"BUSY", "APP_FAILED_LOCKED"}


def request(command, socket_path=SOCKET_PATH):
    deadline = time.monotonic() + IO_SECONDS
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(IO_SECONDS)
        client.connect(str(socket_path))
        client.settimeout(max(0, deadline - time.monotonic()))
        client.sendall(json.dumps({"command": command}).encode() + b"\n")
        client.shutdown(socket.SHUT_WR)
        response = bytearray()
        while b"\n" not in response:
            client.settimeout(max(0, deadline - time.monotonic()))
            chunk = client.recv(LIMIT + 1 - len(response))
            if not chunk or len(response) + len(chunk) > LIMIT:
                raise ValueError("invalid response length")
            response.extend(chunk)
        return json.loads(response)


def main(argv=None, *, socket_path=SOCKET_PATH):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=COMMANDS)
    args = parser.parse_args(argv)
    try:
        result = request(args.command, socket_path)
        code = result["code"]
        if result["ok"] is True and code in SUCCESS:
            exit_code = 0
        elif result["ok"] is False and code in REJECTED:
            exit_code = 3
        else:
            raise ValueError("invalid response")
        print(json.dumps(result, ensure_ascii=False))
        return exit_code
    except (OSError, ValueError, TypeError, KeyError):
        print("sbdctl: management unavailable or protocol error", file=sys.stderr)
        return 4


if __name__ == "__main__":
    raise SystemExit(main())
