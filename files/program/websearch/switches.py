"""The switches 'No internet' and 'Private search'."""

import os

import config
from websearch.tor_network import tor_ready, tor_start

OFFLINE, TOR_ON = (os.path.join(config.HERE, f) for f in ("no internet.on", "private search.on"))


def off():
    return os.path.exists(OFFLINE)  # the "No internet" switch of the page


def tor():
    return os.path.exists(
        TOR_ON
    )  # the "Private search" switch: everything goes through the Tor network, so no site learns who asks


def gate():
    if off():
        raise PermissionError("The No internet switch is on.")
    if tor() and not tor_ready():
        tor_start()
        if not tor_ready():
            raise ConnectionError("Private search is on, but Tor is not connected. Nothing was sent.")
