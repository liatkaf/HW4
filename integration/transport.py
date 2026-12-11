"""Bounded, request-correlated one-shot exchange for locally configured agents."""

from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryFile
from time import monotonic
from typing import Any


class TransportError(RuntimeError):
    """A child process failed without exposing its private stderr or stdout."""


def strict_json(text: str) -> Any:
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON property")
            result[key] = value
        return result

    def reject_constant(_):
        raise ValueError("non-finite JSON number")

    return json.loads(text, object_pairs_hook=unique_pairs, parse_constant=reject_constant)


@dataclass(frozen=True)
class OneShot:
    """The operator supplies argv and cwd. Request fields never become command arguments."""

    argv: tuple[str, ...]
    cwd: Path
    timeout: float = 120
    max_bytes: int = 1_000_000

    def __post_init__(self):
        if not self.argv or any(not isinstance(arg, str) or not arg or "\0" in arg for arg in self.argv):
            raise ValueError("a trusted executable argv is required")
        if Path(self.argv[0]).suffix.lower() in {".bat", ".cmd", ".ps1", ".sh"}:
            raise ValueError("use a native executable or a trusted program with argv")
        if not 0 < self.timeout <= 3600 or self.max_bytes < 1:
            raise ValueError("invalid transport limit")

    def request(self, request: dict, log: list[dict] | None = None) -> dict:
        request_id = request.get("request_id")
        if not is_request_id(request_id):
            raise ValueError("invalid request_id")
        payload = (json.dumps(request, allow_nan=False, ensure_ascii=False) + "\n").encode("utf-8")
        if len(payload) > self.max_bytes:
            raise TransportError("request_too_large")
        start = monotonic()
        outcome = "execution_error"
        try:
            with TemporaryFile() as stdout:
                completed = subprocess.run(
                    self.argv, cwd=self.cwd, input=payload, stdout=stdout, stderr=subprocess.DEVNULL,
                    timeout=self.timeout, shell=False, check=False,
                )
                if completed.returncode != 0:
                    raise TransportError("nonzero_exit")
                stdout.seek(0)
                data = stdout.read(self.max_bytes + 1)
            if len(data) > self.max_bytes:
                raise TransportError("response_too_large")
            reply = strict_json(data.decode("utf-8"))
            if not isinstance(reply, dict) or reply.get("request_id") != request_id:
                raise TransportError("correlation_mismatch")
            outcome = "received"
            return reply
        except subprocess.TimeoutExpired as exc:
            outcome = "timeout"
            raise TransportError(outcome) from exc
        except (OSError, ValueError) as exc:
            outcome = "invalid_response_or_exec_failure"
            raise TransportError(outcome) from exc
        except TransportError as exc:
            outcome = str(exc)
            raise
        finally:
            if log is not None:
                log.append({
                    "request_id": request_id, "status": outcome,
                    "elapsed_ms": round((monotonic() - start) * 1000),
                })


def is_request_id(value: object) -> bool:
    return (isinstance(value, str) and 0 < len(value) <= 80
            and value.isascii() and all(c.isalnum() or c in "._-" for c in value))
