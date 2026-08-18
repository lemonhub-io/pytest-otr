from __future__ import annotations

import xml.sax.saxutils
from datetime import datetime, timezone
from pathlib import Path
from typing import IO

EVENTS_NS = "https://schemas.opentest4j.org/reporting/events/0.2.0"
CORE_NS = "https://schemas.opentest4j.org/reporting/core/0.2.0"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _escape(value: str) -> str:
    return xml.sax.saxutils.escape(value, entities={'"': "&quot;"})


class EventWriter:
    """Streams OTR event-based XML to a file or text stream, one event at a time."""

    def __init__(self, target: Path | IO[str]):
        if isinstance(target, Path):
            self._file = target.open("w", encoding="utf-8")
        else:
            self._file = target
        self._file.write(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<e:events xmlns="{CORE_NS}" xmlns:e="{EVENTS_NS}">\n'
        )

    def infrastructure(
        self,
        host_name: str | None = None,
        user_name: str | None = None,
        operating_system: str | None = None,
        cpu_cores: int | None = None,
    ) -> None:
        parts = []
        if host_name is not None:
            parts.append(f"<hostName>{_escape(host_name)}</hostName>")
        if user_name is not None:
            parts.append(f"<userName>{_escape(user_name)}</userName>")
        if operating_system is not None:
            parts.append(f"<operatingSystem>{_escape(operating_system)}</operatingSystem>")
        if cpu_cores is not None:
            parts.append(f"<cpuCores>{cpu_cores}</cpuCores>")
        if parts:
            self._write(f"<infrastructure>{''.join(parts)}</infrastructure>\n")

    def started(
        self,
        event_id: str,
        time: str,
        name: str,
        parent_id: str | None = None,
    ) -> None:
        attrs = f'id="{_escape(event_id)}" time="{_escape(time)}" name="{_escape(name)}"'
        if parent_id is not None:
            attrs += f' parentId="{_escape(parent_id)}"'
        self._write(f"<e:started {attrs}/>\n")

    def finished(
        self,
        event_id: str,
        time: str,
        status: str | None = None,
        reason: str | None = None,
        outputs: list[tuple[str, str]] | None = None,
    ) -> None:
        inner: list[str] = []
        if outputs:
            attachments = "".join(
                f'<output source="{_escape(source)}" time="{_escape(time)}">{_escape(text)}</output>'
                for source, text in outputs
            )
            inner.append(f"<attachments>{attachments}</attachments>")
        if status is not None:
            result = f'<result status="{_escape(status)}"'
            if reason:
                result += f"><reason>{_escape(reason)}</reason></result>"
            else:
                result += "/>"
            inner.append(result)
        if inner:
            self._write(
                f'<e:finished id="{_escape(event_id)}" time="{_escape(time)}">'
                + "".join(inner)
                + "</e:finished>\n"
            )
        else:
            self._write(f'<e:finished id="{_escape(event_id)}" time="{_escape(time)}"/>\n')

    def _write(self, text: str) -> None:
        self._file.write(text)

    def close(self) -> None:
        self._file.write("</e:events>\n")
        self._file.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self.close()