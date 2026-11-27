# Kaveri Foods ERP — Phase B10 Pre-Backup Preflight Report

**Audit Mode:** Strictly Read-Only Preflight Inspection  
**Audit Timestamp:** 2026-11-25T17:46:15+05:30  
**Project Workspace:** `C:\Users\aksha\OneDrive\Documents\nit`  
**Target Container:** `nit-db-1` (`df53fd2b879c`)  
**Target Database:** `snackfactory`  
**Target User:** `snackuser`  
**Governance State:** B10 and B11 Remain Strictly **ON HOLD** (All 15 Gates `PENDING`)  
**Execution Status:** Preflight Only — **`pg_dump` NOT EXECUTED** (Awaiting User Authorization)

---

## 1. Executive Summary

A comprehensive, non-mutating preflight audit was conducted to verify all environmental prerequisites before creating the authoritative pre-B10 database backup.

**Key Findings:**
1. **Source Database Health:** Container `nit-db-1` is `running` and reports `healthy`. Internal connectivity to `snackfactory` under `snackuser` is 100% confirmed.
2. **Version Parity:** Both the PostgreSQL server and container `pg_dump` binary are **Version 16.16**, eliminating any risk of client/server version incompatibility.
3. **Storage Capacity:** Host drive `C:` has **~185.88 GB** (199,590,236,160 bytes) of free disk space; container `/tmp` has **948.9 GB** available. Expected backup footprint is ~300 KB – 350 KB, representing a safety margin of over 500,000x.
4. **Zero Overwrite Risk:** Target file `backups/b10_pre_implementation_backup.dump` does **NOT exist** (`Test-Path` returned `False`). Creating the backup will not overwrite any file.
5. **Historical Backup Safety:** Pre-existing backup dumps for B7, B8, and B9 remain present, unmodified, and structurally sound in `backups/`.

---

## 2. Source Database Verification

| Attribute | Verified Value | Classification | Technical Evidence |
| :--- | :--- | :--- | :--- |
| **Container ID & Name** | `df53fd2b879c` / `nit-db-1` | **`VERIFIED`** | Active Docker container |
| **Container State & Health** | `running (healthy)` | **`VERIFIED`** | Docker inspect health check passing |
| **PostgreSQL Server Version** | `PostgreSQL 16.16` | **`VERIFIED`** | `x86_64-pc-linux-musl, gcc (Alpine 15.2.0)` |
| **Target Database Name** | `snackfactory` | **`VERIFIED`** | Verified via read-only SQL transaction |
| **Target Database User** | `snackuser` | **`VERIFIED`** | Authenticated database role |
| **Persistent Volume** | `nit_postgres_data` | **`VERIFIED`** | Mountpoint `/var/lib/docker/volumes/nit_postgres_data/_data` |
| **Current Live Public Tables** | Exactly **57 tables** | **`VERIFIED`** | Matches post-B9 specification completely |
| **Core Entity Baseline** | 6 users, 5 groups, 212 perms, 29 sessions | **`VERIFIED`** | Confirmed 100% intact via read-only audit |
| **B10 Code / Schema State** | 0 finance tables, 0 GST tables, 0 migrations | **`VERIFIED`** | Clean baseline for Phase B10 |

---

## 3. Tooling & Version Compatibility

* **Server Engine Version:** `PostgreSQL 16.16`
* **Container `pg_dump` Version:** `pg_dump (PostgreSQL) 16.16`
* **Host Verification Tool (`pg_restore`):** Available via native PostgreSQL toolchain (`PostgreSQL 19.x pg_restore` can read custom-format dumps from version 16.16 without issues).
* **Compatibility Assessment:** **`VERIFIED` (100% Exact Match)**. Generating the dump directly inside `nit-db-1` using the native container `pg_dump 16.16` binary guarantees complete feature compatibility with no serialization discrepancies.

---

## 4. Storage Capacity & Available Space

| Storage Location | Total Size | Available / Free Space | Expected Backup Size | Safety Margin | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Host Destination (`backups/`)** | ~476.3 GB | **185.88 GB** (199,590,236,160 bytes) | ~300 KB – 350 KB | > 500,000x | **`ADEQUATE`** |
| **Container Temporary Staging (`/tmp`)** | 1,006.9 GB | **948.9 GB** | ~300 KB – 350 KB | > 2,000,000x | **`ADEQUATE`** |

---

## 5. Existing Backup Inventory & Overwrite Analysis

Inspection of directory `backups/` verified:

| File Name | Size (Bytes) | Size (KB) | Last Modified | Historical Scope |
| :--- | :--- | :--- | :--- | :--- |
| `backups/b7_pre_implementation_backup.dump` | **160,024** | ~156.27 KB | 2026-11-23 19:10:22 | Phase B7 baseline (31 tables, 371 TOC items) |
| `backups/b8_pre_implementation_backup.dump` | **220,921** | ~215.74 KB | 2026-11-23 21:08:29 | Phase B8 baseline (40 tables, 507 TOC items) |
| `backups/b9_pre_implementation_backup.dump` | **276,719** | ~270.23 KB | 2026-11-24 13:21:09 | Phase B9 baseline (49 tables, 630 TOC items) |

* **Target Filename:** `backups/b10_pre_implementation_backup.dump`
* **Target Existence Check:** `Test-Path "c:\Users\aksha\OneDrive\Documents\nit\backups\b10_pre_implementation_backup.dump"` returned **`False`**.
* **Overwrite Risk:** **`NONE`**. The target filename is completely unique and will not overwrite any historical dump.

---

## 6. Proposed Backup Execution Plan (Pending Approval)

When explicitly authorized, the backup will be executed using the following verified sequence:

1. **Step 1: Container-Side Dump Creation**  
   Execute custom-format binary dump within the container:
   ```bash
   docker exec nit-db-1 pg_dump -U snackuser -d snackfactory -F c -b -v -f /tmp/b10_pre_implementation_backup.dump
   ```
   *Flags explained:*  
   - `-U snackuser`: Authenticated database user.
   - `-d snackfactory`: Authoritative production database.
   - `-F c`: PostgreSQL Custom archive format (compressed, portable, inspectable via `pg_restore`).
   - `-b`: Include large objects / blobs.
   - `-v`: Verbose progress mode.
   - `-f /tmp/...`: Output directly to container staging path.

2. **Step 2: Copy to Host Destination**  
   Copy the dump file from the container to the host workspace:
   ```bash
   docker cp nit-db-1:/tmp/b10_pre_implementation_backup.dump backups/b10_pre_implementation_backup.dump
   ```

3. **Step 3: Clean Container Staging Space**  
   Remove the temporary staging copy inside the container:
   ```bash
   docker exec nit-db-1 rm -f /tmp/b10_pre_implementation_backup.dump
   ```

4. **Step 4: Post-Backup Integrity Verification (Read-Only)**  
   Verify the newly created dump file on the host without modifying the database:
   ```bash
   pg_restore -l backups/b10_pre_implementation_backup.dump
   ```
   *Expected Verification Criteria:*
   - Archive created timestamp: current timestamp.
   - dbname: `snackfactory`.
   - Table count: exactly 57 tables.
   - File size: approximately 300 KB – 350 KB.

---

## 7. Strict Preflight Hold Confirmation

* **No Dump Executed:** `pg_dump` was **NOT** executed.
* **No File Created:** No backup file has been written yet.
* **No Modifications:** No databases, containers, services, volumes, or project files were modified.
* **Phase B10/B11 Status:** Strictly **ON HOLD**. All 15 policy gates remain **`PENDING`**.

---
*Preflight complete. Ready for execution. Awaiting your explicit approval to run the backup.*
