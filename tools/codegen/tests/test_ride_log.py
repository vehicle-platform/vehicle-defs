"""log/ride_log.yaml (D-154): checks, the C macros and the generated Python reader."""

import copy
import importlib
import re
import shutil
import struct
import subprocess
import sys
import zlib

import pytest

from vehicle_codegen import config, gen_ride_log
from vehicle_codegen.yaml_checks import load_yaml

BLOCK = 4096
# Written from the format description, not from the generated code: an independent second opinion.
HEADER = struct.Struct("<4sHHIIIIIB3x")


@pytest.fixture
def doc():
    return copy.deepcopy(load_yaml(config.RIDE_LOG_YAML))


@pytest.fixture(scope="module")
def reader():
    sys.path.insert(0, str(config.GEN_DIR / "python"))
    try:
        yield importlib.import_module("vehicle_defs.ride_log")
    finally:
        sys.path.pop(0)


def rec(rtype, stamp, payload):
    return struct.pack("<BBI", rtype, len(payload), stamp) + payload


def block(seq, records=b"", *, session=7, dropped=0, table=None, last=False):
    table = 0x008D0028 if table is None else table
    head = HEADER.pack(b"RLG1", 32, len(records), session, seq, 0, dropped, table, int(last))
    body = (head + records).ljust(BLOCK - 4, b"\0")
    return body + struct.pack("<I", zlib.crc32(body))


META = rec(1, 0, b"0.14.0")
DID = rec(2, 100, struct.pack("<HBf", 0xF40C, 1, 1500.0))


def test_checks_pass_on_the_real_file(doc):
    assert gen_ride_log.check_ride_log(doc) == []


MUTATIONS = {
    "magic": lambda d: d.update(magic="rlg"),
    "crc place": lambda d: d.update(crc_offset=4088),
    "record header": lambda d: d.update(record_header_bytes=7),
    "header overlap": lambda d: d["header"][2].update(offset=5),
    "header order": lambda d: d["header"].reverse(),
    "header too long": lambda d: d.update(header_bytes=28),
    "flag not one bit": lambda d: d["flags"].update(last=3),
    "duplicate code": lambda d: d["enums"]["did_state"].update(stale=1),
    "type 0": lambda d: d["records"]["did"].update(type=0),
    "duplicate type": lambda d: d["records"]["did"].update(type=1),
    "field type": lambda d: d["records"]["did"]["fields"][0].update(type="u64"),
    "unknown enum": lambda d: d["records"]["did"]["fields"][1].update(enum="nope"),
    "payload too long": lambda d: d.update(record_payload_max=8),
}


@pytest.mark.parametrize("name", MUTATIONS)
def test_checks_refuse(doc, name):
    MUTATIONS[name](doc)
    assert gen_ride_log.check_ride_log(doc)


def test_c_header_matches_the_layout(tmp_path):
    """The compiled macros against the numbers of the rt-core writer (services/log_format.h)."""
    gcc = shutil.which("gcc")
    if gcc is None:
        pytest.skip("gcc not available")
    expected = {
        "LOG_BLOCK_BYTES": 4096, "LOG_HEADER_BYTES": 32, "LOG_CRC_OFFSET": 4092,
        "LOG_PAYLOAD_MAX_USED": 4060, "LOG_OFF_MAGIC": 0, "LOG_OFF_HEADER_LEN": 4,
        "LOG_OFF_USED": 6, "LOG_OFF_SESSION": 8, "LOG_OFF_SEQ": 12, "LOG_OFF_FIRST_MS": 16,
        "LOG_OFF_DROPPED": 20, "LOG_OFF_TABLE_ID": 24, "LOG_OFF_FLAGS": 28,
        "LOG_MAGIC": 0x31474C52, "LOG_FLAG_LAST": 1, "LOG_REC_HEADER_BYTES": 6,
        "LOG_REC_PAYLOAD_MAX": 32, "LOG_REC_PADDING": 0, "LOG_REC_META": 1, "LOG_REC_DID": 2,
        "LOG_REC_DERIVED": 3, "LOG_REC_RIDE": 4, "LOG_REC_EPOCH": 5, "LOG_REC_DID_BYTES": 7,
        "LOG_REC_DERIVED_BYTES": 8, "LOG_REC_RIDE_BYTES": 9, "LOG_REC_EPOCH_BYTES": 3,
        "LOG_DID_STATE_STALE": 2, "LOG_DERIVED_STATUS_INVALID": 3,
        "LOG_DERIVED_FLAG_POLL_TOO_SLOW": 21,
    }  # fmt: skip
    src = tmp_path / "t.c"
    src.write_text(
        '#include "ride_log_format.h"\n'
        + "".join(f'_Static_assert({k} == {v}u, "{k}");\n' for k, v in expected.items())
    )
    include = config.GEN_DIR / "c" / "rt_core"
    subprocess.run([gcc, "-std=c11", "-Werror", f"-I{include}", "-fsyntax-only", src], check=True)


def test_names_and_table_id_follow_the_c_table(reader):
    text = (config.GEN_DIR / "c" / "rt_core" / "vehicle_cl250_derived.h").read_text()
    rows = re.findall(r"#define VEHICLE_CL250_DERIVED_(\w+) \((\d+)u\) /\* class [AB] ", text)
    assert [n.lower() for n, _ in rows] == list(reader.DERIVED_NAMES)
    assert [int(i) for _, i in rows] == list(range(len(rows)))
    dids = (config.GEN_DIR / "c" / "rt_core" / "vehicle_cl250.h").read_text()
    did_count = int(re.search(r"VEHICLE_CL250_DID_COUNT \((\d+)u\)", dids).group(1))
    assert reader.TABLE_ID == len(rows) << 16 | did_count


def test_every_record_type(reader):
    records = (
        META + DID + rec(3, 200, struct.pack("<HBBf", 1, 2, 0, 3.0))
        + rec(4, 300, struct.pack("<HBBBf", 60, 1, 3, 14, 0.0))
        + rec(5, 400, struct.pack("<HB", 9, 1))
    )  # fmt: skip
    log = reader.read_log(block(0, records, dropped=4, table=reader.TABLE_ID, last=True))
    assert [tuple(r) for r in log.records] == [
        ("meta", 0, {"text": "0.14.0"}),
        ("did", 100, {"did": 0xF40C, "state": "valid", "value": 1500.0}),
        ("derived", 200, {"index": 1, "status": "valid", "flag": "none", "value": 3.0}),
        ("ride", 300,
         {"index": 60, "closed": 1, "status": "invalid", "flag": "no_data", "value": 0.0}),
        ("epoch", 400, {"counter": 9, "open": 1}),
    ]  # fmt: skip
    assert (log.session, log.blocks, log.closed, log.dropped) == (7, 1, True, 4)
    assert log.names_known


def test_a_bad_block_costs_only_itself(reader):
    bad = bytearray(block(1, DID))
    bad[50] ^= 1
    log = reader.read_log(block(0, META) + bytes(bad) + block(2, DID, last=True))
    assert (log.blocks, log.bad_blocks, log.missing_blocks) == (3, 1, 0)
    assert [r.name for r in log.records] == ["meta", "did"]
    assert log.closed


def test_a_first_block_that_is_bad(reader):
    log = reader.read_log(b"\xff" * BLOCK + block(1, DID, last=True))
    assert (log.session, log.bad_blocks, len(log.records)) == (7, 1, 1)


def test_missing_blocks_are_counted(reader):
    log = reader.read_log(block(0, META) + block(3, DID, last=True))
    assert (log.missing_blocks, log.bad_blocks) == (2, 0)


@pytest.mark.parametrize(
    "tail",
    [bytes(BLOCK), block(2, DID, session=6), block(0, DID)],
    ids=["zero end mark", "older session", "earlier place"],
)
def test_the_data_of_an_unclosed_file_ends(reader, tail):
    log = reader.read_log(block(0, META) + block(1, DID) + tail + block(9, DID, session=6))
    assert (log.blocks, log.unused_blocks, log.closed) == (2, 2, False)
    assert len(log.records) == 2


def test_nothing_is_read_behind_the_last_block(reader):
    log = reader.read_log(block(0, META, last=True) + b"\xff" * BLOCK)
    assert (log.blocks, log.bad_blocks, log.unused_blocks, log.closed) == (1, 0, 1, True)


def test_a_cut_at_any_byte_loses_only_the_block_being_written(reader):
    data = block(0, META) + block(1, DID)
    for cut in (0, 1, 31, 4095, 4096, 4097, 8191):
        log = reader.read_log(data[:cut])
        assert (log.blocks, log.cut_bytes) == (cut // BLOCK, cut % BLOCK)


def test_unknown_and_malformed_records_are_skipped(reader):
    records = rec(99, 1, b"abc") + rec(2, 2, b"\0" * 6) + rec(1, 3, b"\xff") + DID
    log = reader.read_log(block(0, records))
    assert (log.unknown_records, log.malformed_records) == (1, 2)
    assert [r.name for r in log.records] == ["did"]


def test_a_record_that_runs_past_the_used_area(reader):
    log = reader.read_log(block(0, DID + rec(2, 2, b"\0" * 7)[:-1]))
    assert (len(log.records), log.malformed_records) == (1, 1)


def test_unknown_code_keeps_its_number(reader):
    log = reader.read_log(block(0, rec(2, 1, struct.pack("<HBf", 1, 200, 0.0))))
    assert log.records[0].values["state"] == 200


def test_other_tables_have_no_names(reader):
    assert not reader.read_log(block(0, DID, table=1)).names_known
    mixed = block(0, META, table=reader.TABLE_ID) + block(1, DID, table=1)
    assert not reader.read_log(mixed).names_known
    assert not reader.read_log(b"").names_known
