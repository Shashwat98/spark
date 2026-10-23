# Backup and restore

Spark exports everything to `EXPORT_DIR` (set in `.env`, outside the repo; e.g. `C:/Users/singh/spark-export`):

- **every night**, at the first chance after 03:00 laptop time while the API is running (if the laptop was asleep at 3, it runs when it wakes);
- **on demand**, from Settings → Your data → **Export everything** (`POST /api/export`).

Decisions: D-031, D-056.

## What's in the folder

| Path | What it is |
| --- | --- |
| `db/spark-YYYY-MM-DD-HHMM.dump` | Full database backup (`pg_dump`, custom format). The newest 30 are kept. **This is what you restore from.** |
| `metrics/<Area> - <Tracker> - <Metric>.csv` | One per metric: date, time (laptop time), value, unit, UTC timestamp, id. Durations are in minutes |
| `quick-logs.csv`, `tasks.csv`, `task-completions.csv` | Quick logs, all tasks, and every completion |
| `trackers.json` | Areas → trackers → metrics, archived ones included |
| `brain/<title>.md`, `tasks/<title>.md` | One Markdown file per note, idea, link and task, with YAML front matter |
| `attachments/<sha256>.pdf` | A copy of every PDF in `DATA_DIR/attachments` (P2-09). Only new files are copied, and none is removed |
| `export.json` | What the last export wrote (Settings shows it) |

The readable files are rebuilt on every export, so something you deleted in the app disappears from them. Anything else you keep in the folder is left alone, so you can make it a private git repo (`git init` inside it) to keep history.

The CSVs are UTF-8 with a BOM, so Excel opens them with the right characters. Text that Excel would run as a formula (starting with `=`, `+`, `-` or `@`) gets a leading `'`; the Markdown and the database keep the original.

## Making a backup by hand

Normally you don't need to: press **Export everything** in Settings. Without the app, in PowerShell with Docker running:

```powershell
docker exec spark-db pg_dump -U spark -d spark -Fc -f /tmp/spark.dump
docker cp spark-db:/tmp/spark.dump C:\Users\singh\spark-export\db\spark-manual.dump
docker exec spark-db rm /tmp/spark.dump
```

Don't redirect `pg_dump` output with `>` in Windows PowerShell: it re-encodes the bytes and corrupts the dump.

## Restoring

Restore into a **new, empty** database, check it, then point the app at it. Your current database stays untouched until you choose to switch.

```powershell
just db                                                     # Postgres running
docker cp C:\Users\singh\spark-export\db\spark-2026-10-23-0300.dump spark-db:/tmp/restore.dump
docker exec spark-db createdb -U spark spark_restored
docker exec spark-db pg_restore -U spark -d spark_restored --exit-on-error /tmp/restore.dump
docker exec spark-db rm /tmp/restore.dump
```

Check it, e.g. `docker exec spark-db psql -U spark -d spark_restored -c "select count(*) from events"`.

To use it, set the database name in `DATABASE_URL` in `.env` to `spark_restored` and restart the API (`just dev`). The phone keeps syncing as before: the dump keeps every row's `server_seq` and the sequence, so pull cursors carry on.

**On a new laptop** (empty Docker volume): `just db` already creates an empty `spark` database, so skip `createdb` and run the `docker cp` and `pg_restore` steps with `-d spark`. Don't run `just migrate` first; the dump already contains the schema and its migration version.

This exact path (dump → fresh database → identical rows, `server_seq` and migration head) is checked by `backend/tests/test_export.py::test_the_dump_restores_into_a_fresh_database`, which runs whenever the `spark-db` container is up.
