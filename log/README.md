# log/: ride log layout (D-154, PROVISIONAL)

`ride_log.yaml` is the single source for the binary session files (`.rlg`) that rt-core writes to its microSD card.

| Consumer | Uses | Generated file |
|---|---|---|
| vehicle-rt-core (writer) | sizes, offsets, record types and codes as macros | `gen/c/rt_core/ride_log_format.h` |
| vehicle-server (reader) | `read_log()`, `TABLE_ID`, `DERIVED_NAMES` | `gen/python/vehicle_defs/ride_log.py` |

## Reading a file

- Blocks are independent: a block with a bad CRC is skipped and the next one is read. A power cut loses at most the block being written.
- The file size says nothing about the data: files are preallocated, so a file that was never closed keeps its full size, with old blocks possibly behind the data. The data ends behind a block with the `last` flag, or at the first block that starts with zeros, belongs to another session, or has a sequence below its place in the file.
- `derived` and `ride` records name a signal by its position in the generated table, so they can only be named with the defs version the firmware was built with. The `meta` record has the firmware version; the `table_id` in every block is a cheap check. A reader that sees a different `table_id` must not name the signals. The check compares counts only: two defs versions with equal counts and a different order pass it.
- Time stamps are milliseconds since the rt-core boot, not UTC.

## Changing the layout

1. A new record type: add it with an unused `type`; old readers skip it.
2. Any other change to a header field or an existing payload: a new `magic`.
3. `make check`, `make gen`, a `CHANGELOG.md` entry, then a release tag.
