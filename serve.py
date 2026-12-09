#!/usr/bin/env python3
"""Start the question bank so the other machines on the network can reach it.

    python serve.py                     # every interface, port 8765
    python serve.py --host 127.0.0.1    # this computer only
    python serve.py --port 8080         # a different port
    python serve.py --reload            # development: restart when code changes

The same values can be given through the environment (``HOST``, ``PORT``,
``RELOAD``, ``OPEN_BROWSER``), which is what ``run.sh``/``run.bat`` and a service
unit use.

Uvicorn's CLI could do the serving on its own; the reason for a launcher is the
part the CLI cannot do: work out which addresses the other devices should type
(``http://127.0.0.1:8765`` is useless on a phone) and print them *before* the
server starts, in the same shape the assessment app prints them.  Seeing the
address on screen is what makes a network install usable by a teacher who is not
going to run ``ipconfig``.
"""

from __future__ import annotations

import argparse
import os
import socket
import sys
import threading
import webbrowser
from dataclasses import dataclass

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

#: Uvicorn imports the app by name so ``--reload`` can spawn a fresh worker.
APP = "server.main:app"

DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 8765

#: Hosts that mean "listen on every interface this machine has".
WILDCARD_HOSTS = ("", "0.0.0.0", "::", "[::]")
#: Hosts that only this computer can reach.
LOOPBACK_HOSTS = ("127.0.0.1", "localhost", "::1", "[::1]")

#: Prefixes that are never worth showing: loopback, and the self-assigned
#: 169.254.x.x an adapter reports when no DHCP server answered.
_HIDDEN_PREFIXES = ("127.", "169.254.", "0.")


@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    reload: bool
    open_browser: bool

    @property
    def on_every_interface(self) -> bool:
        return self.host.strip().lower() in WILDCARD_HOSTS

    @property
    def local_url(self) -> str:
        return "http://127.0.0.1:%d" % self.port


def _flag(environ, name: str, default: bool) -> bool:
    """Read a boolean environment variable the way the rest of the app does."""
    raw = environ.get(name)
    if raw is None or not str(raw).strip():
        return default
    return str(raw).strip().lower() not in {"0", "false", "no", "off"}


def resolve_settings(argv=None, environ=None) -> Settings:
    """Turn the command line and the environment into one settings object.

    Precedence is flag > environment > default, so a shell that exports ``PORT``
    keeps working while an explicit ``--port`` still wins for one run.
    """
    env = os.environ if environ is None else environ
    host_default = (env.get("HOST") or "").strip() or DEFAULT_HOST
    port_default = (env.get("PORT") or "").strip() or str(DEFAULT_PORT)

    parser = argparse.ArgumentParser(
        prog="serve.py",
        description="Serve the question bank to this computer and the local network.")
    parser.add_argument(
        "--host", default=host_default,
        help="address to listen on (default %s = every interface)" % DEFAULT_HOST)
    parser.add_argument(
        "--port", default=port_default,
        help="port to listen on (default %s)" % DEFAULT_PORT)
    parser.add_argument(
        "--reload", action="store_true", default=_flag(env, "RELOAD", False),
        help="restart the server when a source file changes (development only)")
    parser.add_argument(
        "--open", dest="open_browser", action="store_true",
        default=_flag(env, "OPEN_BROWSER", False),
        help="open the browser on this machine once the server is up")
    args = parser.parse_args(argv)

    try:
        port = int(str(args.port).strip())
    except (TypeError, ValueError):
        parser.error("--port must be a number, not %r" % (args.port,))
    if not 1 <= port <= 65535:
        parser.error("--port must be between 1 and 65535, not %d" % port)

    host = (args.host or "").strip() or DEFAULT_HOST
    return Settings(host=host, port=port, reload=bool(args.reload),
                    open_browser=bool(args.open_browser))


def lan_addresses() -> list[str]:
    """Best-effort list of the IPv4 addresses another device could use.

    Two sources, because either alone can be empty: a UDP socket that is
    connected but never sends (which makes the OS pick the interface it would
    route through, i.e. the real LAN card rather than a VPN or a virtual
    adapter), and the addresses the hostname resolves to.
    """
    found: list[str] = []
    seen: set[str] = set()

    def remember(value: str | None) -> None:
        if not value or value in seen:
            return
        if value.startswith(_HIDDEN_PREFIXES):
            return
        seen.add(value)
        found.append(value)

    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # No packet is sent; connect() only asks the routing table for a source
        # address, which works offline as long as a default route exists.
        probe.connect(("8.8.8.8", 80))
        remember(probe.getsockname()[0])
    except OSError:
        pass
    finally:
        probe.close()

    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            remember(info[4][0])
    except OSError:
        pass
    return found


def port_in_use(host: str, port: int) -> bool:
    """True when the address we are about to use cannot be bound.

    The probe binds exactly the way uvicorn will (no ``SO_REUSEADDR``), so it
    never rejects a start that would have worked: Windows lets a wildcard bind
    sit alongside a loopback-only listener, and the probe reproduces that
    instead of being stricter than the server.  On POSIX a wildcard bind over a
    specific one does fail, and the probe reports it.
    """
    bind_host = "0.0.0.0" if host.strip().lower() in WILDCARD_HOSTS else host
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        probe.bind((bind_host, port))
    except OSError:
        return True
    finally:
        probe.close()
    return False


def _login_required(environ=None) -> bool:
    env = os.environ if environ is None else environ
    return _flag(env, "QB_REQUIRE_LOGIN", True)


def banner(settings: Settings, addresses, login_required: bool = True) -> str:
    """The block printed at start-up: where to point each kind of browser."""
    lines = [
        "AP Physics C: Mechanics question bank",
        "",
        "  This computer     %s" % settings.local_url,
    ]
    if settings.on_every_interface:
        if addresses:
            for index, ip in enumerate(addresses):
                label = "  Other devices     " if index == 0 else " " * 20
                lines.append("%shttp://%s:%d" % (label, ip, settings.port))
            lines.append(" " * 20 + "(same Wi-Fi or network cable; share that address)")
        else:
            lines.append("  Other devices     no network address found -- is the "
                         "machine offline?")
    else:
        lines.append("  Other devices     off (listening on %s only)" % settings.host)

    lines.append("")
    if login_required:
        lines.append("  Sign-in is required; admins manage teacher accounts under Users.")
    else:
        lines.append("  WARNING: QB_REQUIRE_LOGIN=0 -- everyone on this network can edit "
                     "the bank.")
    lines.append("  Keep this window open; Ctrl+C stops the server.")
    return "\n".join(lines)


def main(argv=None) -> int:
    settings = resolve_settings(argv)

    # Imported before the banner so a missing dependency fails as a one-line
    # instruction, not as a traceback after the operator has been told the
    # server is ready.
    try:
        import uvicorn
    except ImportError:
        print("uvicorn is not installed for this Python.\n"
              "Run: %s -m pip install -r requirements.txt" % sys.executable,
              file=sys.stderr)
        return 1

    if port_in_use(settings.host, settings.port):
        print("Port %d is already in use on %s." % (settings.port, settings.host),
              file=sys.stderr)
        print("The app may already be running -- try %s, or start with --port %d."
              % (settings.local_url, settings.port + 1), file=sys.stderr)
        return 1

    addresses = lan_addresses() if settings.on_every_interface else []
    print(banner(settings, addresses, login_required=_login_required()))
    if settings.on_every_interface and not addresses:
        print("If another device cannot connect, allow Python through the firewall "
              "for private networks.")
    print(flush=True)

    if settings.open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(settings.local_url)).start()
    try:
        uvicorn.run(
            APP, host=settings.host, port=settings.port,
            reload=settings.reload, reload_dirs=[BASE_DIR] if settings.reload else None,
            log_level="info")
    except KeyboardInterrupt:
        print("\nStopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
