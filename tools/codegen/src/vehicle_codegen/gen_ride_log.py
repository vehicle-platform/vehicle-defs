"""Ride log layout (`log/ride_log.yaml`, D-154): checks, the C macros and the Python reader.

rt-core writes the files, vehicle-server reads them; both use the generated code, so neither
keeps a copy of the layout. The C output is macros only (rt-core serialises byte by byte).
"""

from __future__ import annotations

import re
from typing import Any

from .c_e2e_templates import BANNER as C_BANNER
from .derived import rt_core_signals

SOURCE = "log/ride_log.yaml"
# type -> (bytes, struct format character)
TYPES = {"u8": (1, "B"), "u16": (2, "H"), "u32": (4, "I"), "f32": (4, "f")}
_HEADER_FIELDS = (
    "magic", "header_len", "used", "session", "seq", "first_ms", "dropped", "table_id", "flags",
)  # fmt: skip
_NAME = re.compile(r"[a-z][a-z0-9_]*")
_RECORD_HEADER_BYTES = 6  # type u8, length u8, time stamp u32: fixed in the reader


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_code(value: Any) -> bool:
    return _is_int(value) and 0 <= value <= 0xFF


def payload_bytes(record: dict[str, Any]) -> int:
    return sum(TYPES[f["type"]][0] for f in record["fields"])


def _check_sizes(doc: dict[str, Any], errors: list[str]) -> None:
    magic = doc.get("magic")
    if not isinstance(magic, str) or not re.fullmatch(r"[A-Z0-9]{4}", magic):
        errors.append("ride log: magic must be 4 upper-case letters or digits")
    sizes = ("block_bytes", "crc_offset", "header_bytes", "record_payload_max")
    if not all(_is_int(doc.get(k)) and doc[k] > 0 for k in sizes):
        errors.append(f"ride log: {', '.join(sizes)} must be positive integers")
        return
    if doc["crc_offset"] != doc["block_bytes"] - 4:
        errors.append("ride log: crc_offset must be the last 4 bytes of the block")
    if doc.get("record_header_bytes") != _RECORD_HEADER_BYTES:
        errors.append(f"ride log: record_header_bytes must be {_RECORD_HEADER_BYTES}")
    if not doc["record_payload_max"] <= 0xFF:
        errors.append("ride log: record_payload_max must fit the u8 length")
    if doc["header_bytes"] + _RECORD_HEADER_BYTES + doc["record_payload_max"] > doc["crc_offset"]:
        errors.append("ride log: the longest record must fit an empty block")


def _check_header(doc: dict[str, Any], errors: list[str]) -> None:
    fields = doc.get("header") or []
    if tuple(f.get("name") for f in fields) != _HEADER_FIELDS:
        errors.append(f"ride log: header fields must be {', '.join(_HEADER_FIELDS)}")
    end = 0
    for f in fields:
        if f.get("type") not in TYPES or not _is_int(f.get("offset")):
            errors.append(f"ride log: header {f.get('name')!r}: bad type or offset")
            return
        if f["offset"] != end:
            errors.append(f"ride log: header {f['name']!r}: offset {f['offset']}, expected {end}")
        end = f["offset"] + TYPES[f["type"]][0]
    if _is_int(doc.get("header_bytes")) and end > doc["header_bytes"]:
        errors.append(f"ride log: header fields end at {end}, behind header_bytes")
    flags = doc.get("flags")
    if not isinstance(flags, dict) or "last" not in flags:
        errors.append("ride log: flags must have `last`")
    elif any(not _is_code(v) or v == 0 or v & (v - 1) for v in flags.values()):
        errors.append("ride log: each flag must be a single bit of a u8")


def _check_enums(doc: dict[str, Any], errors: list[str]) -> None:
    for name, codes in (doc.get("enums") or {}).items():
        values = list(codes.values())
        if not all(_NAME.fullmatch(str(k)) for k in (name, *codes)):
            errors.append(f"ride log: enum {name}: names must be lower_snake")
        if not all(_is_code(v) for v in values) or len(set(values)) != len(values):
            errors.append(f"ride log: enum {name}: codes must be unique integers 0..255")


def _check_records(doc: dict[str, Any], errors: list[str]) -> None:
    records = doc.get("records")
    if not isinstance(records, dict) or not records:
        errors.append("ride log: no records")
        return
    types = [r.get("type") for r in records.values()]
    if not all(_is_code(t) and t != 0 for t in types) or len(set(types)) != len(types):
        errors.append("ride log: record types must be unique integers 1..255 (0 is padding)")
    for name, record in records.items():
        where = f"ride log: record {name!r}"
        if not _NAME.fullmatch(str(name)):
            errors.append(f"{where}: name must be lower_snake")
        if record.get("text"):
            if "fields" in record:
                errors.append(f"{where}: text and fields exclude each other")
            continue
        fields = record.get("fields") or []
        names = [str(f.get("name")) for f in fields]
        if not fields or len(set(names)) != len(names) or not all(map(_NAME.fullmatch, names)):
            errors.append(f"{where}: needs fields with unique lower_snake names")
        if any(f.get("type") not in TYPES for f in fields):
            errors.append(f"{where}: unknown field type")
        elif _is_int(doc.get("record_payload_max")):
            if payload_bytes({"fields": fields}) > doc["record_payload_max"]:
                errors.append(f"{where}: payload is longer than record_payload_max")
        for f in fields:
            if "enum" in f and f["enum"] not in (doc.get("enums") or {}):
                errors.append(f"{where}: {f['name']}: unknown enum {f['enum']!r}")


def check_ride_log(doc: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    _check_sizes(doc, errors)
    _check_header(doc, errors)
    _check_enums(doc, errors)
    _check_records(doc, errors)
    return errors


def generate_c(doc: dict[str, Any]) -> dict[str, str]:
    """gen/c/rt_core/ride_log_format.h; the macro names are those of rt-core's former header."""
    magic = int.from_bytes(doc["magic"].encode("ascii"), "little")
    offsets = {f["name"]: f["offset"] for f in doc["header"]}
    h = [C_BANNER.format(source=SOURCE), "#ifndef RIDE_LOG_FORMAT_H", "#define RIDE_LOG_FORMAT_H"]
    h += ["", "/* Layout of the rt-core ride log (D-154); rules: vehicle-defs log/README.md. All"]
    h += [" * integers little-endian, floats binary32, offsets and sizes in bytes. */", ""]
    h.append(f"#define LOG_BLOCK_BYTES ({doc['block_bytes']}u)")
    h.append(f"#define LOG_HEADER_BYTES ({doc['header_bytes']}u)")
    h.append(f"#define LOG_CRC_OFFSET ({doc['crc_offset']}u)")
    h.append("#define LOG_PAYLOAD_MAX_USED (LOG_CRC_OFFSET - LOG_HEADER_BYTES)")
    h.append(f'#define LOG_MAGIC (0x{magic:08X}u) /* "{doc["magic"]}" in file order */')
    h.append("")
    h += [f"#define LOG_OFF_{name.upper()} ({off}u)" for name, off in offsets.items()]
    h += [f"#define LOG_FLAG_{name.upper()} (0x{bit:02X}u)" for name, bit in doc["flags"].items()]
    h += ["", f"#define LOG_REC_HEADER_BYTES ({doc['record_header_bytes']}u)"]
    h.append(f"#define LOG_REC_PAYLOAD_MAX ({doc['record_payload_max']}u)")
    h += ["", "/* Record types and the bytes of their payloads. */", "#define LOG_REC_PADDING (0u)"]
    for name, record in doc["records"].items():
        h.append(f"#define LOG_REC_{name.upper()} ({record['type']}u)")
        if not record.get("text"):
            layout = ", ".join(f"{f['name']} {f['type']}" for f in record["fields"])
            size = payload_bytes(record)
            h.append(f"#define LOG_REC_{name.upper()}_BYTES ({size}u) /* {layout} */")
    for name, codes in doc["enums"].items():
        h += ["", f"/* {name} */"]
        h += [f"#define LOG_{name.upper()}_{k.upper()} ({v}u)" for k, v in codes.items()]
    h += ["", "#endif /* RIDE_LOG_FORMAT_H */", ""]
    return {"ride_log_format.h": "\n".join(h)}


_PY_TEMPLATE = '''"""GENERATED by vehicle-defs tools/codegen from {source}. DO NOT EDIT.

Reader of the rt-core ride log (D-154, rules in log/README.md). Pure, standard library only.
"""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass, field
from typing import Any, NamedTuple

MAGIC = {magic!r}
BLOCK_BYTES = {block_bytes}
HEADER_BYTES = {header_bytes}
CRC_OFFSET = {crc_offset}
RECORD_HEADER_BYTES = {record_header_bytes}
FLAG_LAST = {flag_last}

# The table id of a firmware built with this defs version (derived count << 16 | DID count).
TABLE_ID = 0x{table_id:08X}

{enums}

# type -> (name, payload struct or None for text, ((field, enum or None), ...))
RECORDS: dict[int, tuple[str, struct.Struct | None, tuple[Any, ...]]] = {{
{records}
}}

# The `index` of the derived and ride records -> signal; valid only if the file has TABLE_ID.
DERIVED_NAMES = (
{derived_names}
)

_HEADER = struct.Struct("{header_format}")
_RECORD_HEADER = struct.Struct("<BBI")
_CRC = struct.Struct("<I")


class Record(NamedTuple):
    """One record. `time_ms` is the rt-core timebase (u32, wraps). An enum field holds its name,
    or its number if this defs version does not know the code; a text record has one `text`."""

    name: str
    time_ms: int
    values: dict[str, Any]


@dataclass
class RideLog:
    session: int | None = None  # None: the file has no valid block
    table_id: int | None = None  # of the first valid block
    table_ids_agree: bool = True  # all blocks have the same table id
    blocks: int = 0  # up to the end of the data, bad ones included
    bad_blocks: int = 0  # wrong magic, header or CRC: skipped
    missing_blocks: int = 0  # sequence numbers that never reached the file
    unused_blocks: int = 0  # whole blocks behind the end of the data
    cut_bytes: int = 0  # bytes behind the last whole block
    closed: bool = False  # the last block has the `last` flag
    dropped: int = 0  # records dropped since boot, from the last valid block
    unknown_records: int = 0  # a type this defs version does not know: skipped
    malformed_records: int = 0  # a wrong length or text that is not ASCII: skipped
    records: list[Record] = field(default_factory=list)

    @property
    def names_known(self) -> bool:
        """Whether DERIVED_NAMES may be used for the indices of this file."""
        return self.table_ids_agree and self.table_id == TABLE_ID


def _decode(rtype: int, stamp: int, payload: bytes) -> Record | None:
    """None: malformed."""
    name, layout, fields = RECORDS[rtype]
    if layout is None:
        if not payload.isascii():
            return None
        return Record(name, stamp, {{"text": payload.decode("ascii")}})
    if len(payload) != layout.size:
        return None
    values = {{
        key: value if codes is None else codes.get(value, value)
        for (key, codes), value in zip(fields, layout.unpack(payload), strict=True)
    }}
    return Record(name, stamp, values)


def _read_records(log: RideLog, area: bytes) -> None:
    pos = 0
    while pos < len(area) and area[pos] != 0:
        if pos + RECORD_HEADER_BYTES > len(area):
            log.malformed_records += 1
            return
        rtype, length, stamp = _RECORD_HEADER.unpack_from(area, pos)
        end = pos + RECORD_HEADER_BYTES + length
        if end > len(area):
            log.malformed_records += 1
            return
        if rtype not in RECORDS:
            log.unknown_records += 1
        else:
            record = _decode(rtype, stamp, area[pos + RECORD_HEADER_BYTES : end])
            if record is None:
                log.malformed_records += 1
            else:
                log.records.append(record)
        pos = end


def read_log(data: bytes) -> RideLog:
    """Decode one session file. Never raises on damaged data: what is lost is counted."""
    log = RideLog(cut_bytes=len(data) % BLOCK_BYTES)
    whole = len(data) // BLOCK_BYTES
    next_seq = 0
    for i in range(whole):
        block = data[i * BLOCK_BYTES : (i + 1) * BLOCK_BYTES]
        magic, header_len, used, session, seq, _first, dropped, table_id, flags = (
            _HEADER.unpack_from(block)
        )
        if magic == bytes(4):
            break
        valid = (
            magic == MAGIC
            and header_len == HEADER_BYTES
            and used <= CRC_OFFSET - HEADER_BYTES
            and zlib.crc32(block[:CRC_OFFSET]) == _CRC.unpack_from(block, CRC_OFFSET)[0]
        )
        if valid and log.session is None:
            log.session, log.table_id = session, table_id
        if valid and (session != log.session or seq < i):
            break
        log.blocks = i + 1
        if not valid:
            log.bad_blocks += 1
            next_seq += 1  # the bad block holds the place of one sequence number
            continue
        log.missing_blocks += max(0, seq - next_seq)
        next_seq = seq + 1
        log.table_ids_agree = log.table_ids_agree and table_id == log.table_id
        log.dropped = dropped
        log.closed = bool(flags & FLAG_LAST)
        _read_records(log, block[HEADER_BYTES : HEADER_BYTES + used])
        if log.closed:
            break
    log.unused_blocks = whole - log.blocks
    return log
'''


def _enum_name(name: str) -> str:
    return f"{name.upper()}_NAMES"


def generate_python(
    doc: dict[str, Any], derived_doc: dict[str, Any], vehicle: dict[str, Any]
) -> str:
    names = rt_core_signals(derived_doc)
    records = []
    for name, record in doc["records"].items():
        if record.get("text"):
            records.append(f'    {record["type"]}: ("{name}", None, ()),')
            continue
        fmt = "<" + "".join(TYPES[f["type"]][1] for f in record["fields"])
        fields = ", ".join(
            f'("{f["name"]}", {_enum_name(f["enum"]) if "enum" in f else None})'
            for f in record["fields"]
        )
        records.append(f'    {record["type"]}: ("{name}", struct.Struct("{fmt}"), ({fields},)),')
    enums = [
        f"{_enum_name(name)} = {{" + ", ".join(f'{v}: "{k}"' for k, v in codes.items()) + "}"
        for name, codes in doc["enums"].items()
    ]
    header = "<4s" + "".join(TYPES[f["type"]][1] for f in doc["header"][1:])
    return _PY_TEMPLATE.format(
        source=SOURCE,
        magic=doc["magic"].encode("ascii"),
        block_bytes=doc["block_bytes"],
        header_bytes=doc["header_bytes"],
        crc_offset=doc["crc_offset"],
        record_header_bytes=doc["record_header_bytes"],
        flag_last=doc["flags"]["last"],
        table_id=len(names) << 16 | len(vehicle["dids"]),
        enums="\n".join(enums),
        records="\n".join(records),
        derived_names="\n".join(f'    "{n}",' for n in names),
        header_format=header,
    )
