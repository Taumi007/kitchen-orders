"""The ticket for the cellar: as text (phone) and as ESC/POS (Epson TM-T88V over the network)."""

from __future__ import annotations

import asyncio
import textwrap
from typing import Any

from homeassistant.util import dt as dt_util

from . import engine

WIDTH = 42  # characters per line on 80 mm paper, font A
DAYS = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")

INIT = b"\x1b@\x1bt\x10"  # reset, code page WPC1252 (umlauts)
CENTER, LEFT = b"\x1ba\x01", b"\x1ba\x00"
NORMAL, TALL, BIG, HUGE = b"\x1d!\x00", b"\x1d!\x01", b"\x1d!\x11", b"\x1d!\x22"
BOLD, PLAIN = b"\x1bE\x01", b"\x1bE\x00"
CUT = b"\x1dVB\x00"  # feed to the cutter and cut

ASK_OFFLINE, ASK_PAPER = b"\x10\x04\x02", b"\x10\x04\x04"  # answered at once, even when offline
ASK_DONE = b"\x1dr\x01"  # answered in sequence, i.e. after everything before it has been processed


class PrintError(Exception):
    """The ticket did not come out; the text is shown in the kitchen."""


def head(order: dict[str, Any]) -> str:
    at = dt_util.as_local(dt_util.parse_datetime(order["at"], raise_on_error=True))
    return f"{DAYS[at.weekday()]} {at.day:02d}.{at.month:02d}. {at.hour:02d}:{at.minute:02d}"


def as_text(order: dict[str, Any], copy: bool = False) -> tuple[str, str]:
    """Title and message."""
    title = f"Bon {order['no']} · {head(order)}" + (" · Kopie" if copy else "")
    out = [f"Nachlieferung zu Bon {order['ref']}"] if order["ref"] else []
    for cat, lines in engine.grouped(order):
        out.append(f"— {cat} —")
        out.extend(f"{li['n']}x {li['name']}" for li in lines)
    return title, "\n".join(out)


def as_escpos(order: dict[str, Any], copy: bool = False) -> bytes:
    """Large type: the ticket is read while walking through the store."""
    out = [INIT, CENTER, HUGE, BOLD, _line(f"BON {order['no']}"), NORMAL, PLAIN, _line(head(order))]
    if copy:
        out += [BOLD, _line("KOPIE - nochmal gedruckt"), PLAIN]
    if order["ref"]:
        out += [TALL, BOLD, _line(f"NACHLIEFERUNG zu Bon {order['ref']}"), NORMAL, PLAIN]
    out.append(LEFT)
    for cat, lines in engine.grouped(order):
        out += [NORMAL, BOLD, _line(f"\n{cat.upper()} ".ljust(WIDTH + 1, "-")), PLAIN, BIG]
        for li in lines:
            out.append(_line(_wrap(f"{li['n']}x ", li["name"], WIDTH // 2)))
    return b"".join([*out, NORMAL, CUT])


def _wrap(first: str, text: str, width: int) -> str:
    return textwrap.fill(text, width, initial_indent=first, subsequent_indent=" " * min(len(first), 4))


def _line(text: str) -> bytes:
    return text.encode("cp1252", "replace") + b"\n"


async def async_print(host: str, port: int, data: bytes) -> None:
    """Send to the printer and wait until it says that the ticket is through."""
    try:
        async with asyncio.timeout(5):
            reader, writer = await asyncio.open_connection(host, port)
    except (OSError, TimeoutError) as err:
        raise PrintError("Drucker nicht erreichbar") from err

    async def ask(command: bytes, seconds: float) -> int | None:
        writer.write(command)
        await writer.drain()
        try:
            async with asyncio.timeout(seconds):
                answer = await reader.read(1)
        except TimeoutError:
            return None
        if not answer:
            raise PrintError("Drucker hat die Verbindung getrennt")
        return answer[0]

    try:
        offline = await ask(ASK_OFFLINE, 2)
        if offline is not None:
            if offline & 0x04:
                raise PrintError("Deckel des Druckers ist offen")
            paper = await ask(ASK_PAPER, 2)
            if offline & 0x20 or (paper or 0) & 0x60:
                raise PrintError("Kein Papier im Drucker")
            if offline & 0x40:
                raise PrintError("Störung am Drucker")
        async with asyncio.timeout(10):
            writer.write(data)
            await writer.drain()
        # some interfaces never answer: then there is nothing to wait for
        if offline is not None and await ask(ASK_DONE, 15) is None:
            raise PrintError("Drucker hat den Bon nicht bestätigt")
    except (OSError, TimeoutError) as err:
        raise PrintError("Verbindung zum Drucker abgebrochen") from err
    finally:
        writer.close()
        try:
            async with asyncio.timeout(2):
                await writer.wait_closed()
        except (OSError, TimeoutError):
            pass
