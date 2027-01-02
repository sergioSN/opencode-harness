"""Small strict input and receipt helpers for offline host-side gates."""
import hashlib
import json
import re
import sys

from routine_policy import MAX_BYTES, fields, identifier, require, unique_object


def reject_constant(_):
    raise ValueError("invalid")


def read_document():
    raw = sys.stdin.buffer.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES)
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=reject_constant)


def sha(value, length=40):
    require(isinstance(value, str) and re.fullmatch(r"[a-f0-9]{" + str(length) + "}", value))


def version(document, names):
    fields(document, names)
    require(type(document["version"]) is int and document["version"] == 1)


def identifiers(values):
    require(isinstance(values, list))
    for value in values:
        identifier(value)
    require(len(values) == len(set(values)))


def receipt(domain, document):
    encoded = json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    return hashlib.sha256(domain.encode() + b"\0" + encoded).hexdigest()


def emit(value):
    print(json.dumps(value, sort_keys=True))


INVALID = (ValueError, RecursionError, OSError, TypeError, KeyError)
