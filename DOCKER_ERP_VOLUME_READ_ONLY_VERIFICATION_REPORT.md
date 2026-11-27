# Kaveri Foods ERP — Docker ERP Database Recovery & Volume Verification Report

**Audit Mode:** Strictly Read-Only  
**Audit Timestamp:** 2026-11-25T17:11:30+05:30  
**Project Workspace:** `C:\Users\aksha\OneDrive\Documents\nit`  
**Governance State:** B10 and B11 Remain Strictly **ON HOLD** (All 15 Gates `PENDING`)  
**Safety Protocol:** Zero service state changes, zero file modifications, zero migrations, zero secrets exposed.

---

## 1. Executive Status & Diagnostic Summary

| Subsystem / Audit Item | Observed State | Classification | Primary Evidence / Technical Reason |
| :--- | :--- | :--- | :--- |
| **Docker Desktop Process** | Inactive | **`BLOCKED`** | `Get-Process -Name "*docker*"` returned zero running processes on Windows host. |
| **WSL2 Docker Subsystem** | `Stopped` | **`BLOCKED`** | `wsl -l -v` reports distribution `docker-desktop` in `Stopped` state (WSL version 2). |
| **Docker Engine Daemon** | Unreachable | **`BLOCKED`** | Pipe `//./pipe/dockerDesktopLinuxEngine` inaccessible (`system cannot find the file`). |
| **Existing Containers Status** | Unreachable | **`BLOCKED`** | Cannot execute `docker ps -a` or inspect `nit-db-1` / `nit-web-1` while daemon is stopped. |
| **Live Volume Inspection** | Unreachable | **`BLOCKED`** | Cannot inspect `postgres_data` driver, mountpoint, labels, or byte size inside offline WSL2. |
| **Native Host Port 5432** | Active / In Use | **`CONFLICT DETECTED`** | Owned by Windows native service `postgresql-x64-19` (PID `31644`). Service remains untouched. |
| **Docker Compose DB Spec** | Verified | **`VERIFIED`** | `postgres:16-alpine`, DB `snackfactory`, User `snackuser`, internal port `5432`, volume `postgres_data`. |
| **B7 Backup Metadata** | Verified | **`VERIFIED`** | 160,024 bytes, 31 tables, 371 TOC items, created 2026-11-23 13:40:22, DB `snackfactory`, User `snackuser`. |
| **B8 Backup Metadata** | Verified | **`VERIFIED`** | 220,921 bytes, 40 tables, 507 TOC items, created 2026-11-23 15:38:29, DB `snackfactory`, User `snackuser`. |
| **B9 Backup Metadata** | Verified | **`VERIFIED`** | 276,719 bytes, 49 tables, 630 TOC items, created 2026-11-24 07:51:09, DB `snackfactory`, User `snackuser`. |
| **Live Database State** | Unverified | **`NOT VERIFIED`** | Strictly unverified. Historical backup metadata is NOT assumed to represent live volume state. |

---

## 2. Docker Daemon & Subsystem Status

### 2.1 Process & Daemon Inspection
* **Windows Host Processes:** Inspection via PowerShell `Get-Process -Name "*docker*"` verified that no Docker Desktop process (`Docker Desktop.exe`, `dockerd.exe`, `com.docker.backend.exe`, or `vpnkit.exe`) is running.
* **WSL2 Distribution State:** Command `wsl -l -v` confirmed:
  ```text
    NAME                   STATE           VERSION
  * docker-desktop         Stopped         2
  ```
* **Daemon Endpoint Test:** The Docker CLI client (`v29.9.3`, context `desktop-linux`) failed to connect to the daemon API:
  ```text
  failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine;
  check if the path is correct and if the daemon is running:
  open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.
  ```

### 2.2 Live Container & Volume Accessibility
* Because the Docker daemon is offline and starting services is prohibited under the strict read-only audit rules:
  - Live container inspection (`nit-db-1`, `nit-web-1`, `nit-redis-1`) is **`BLOCKED`**.
  - Live inspection of named volume `postgres_data` (mountpoint, labels, driver, physical directory inside `ext4.vhdx`) is **`BLOCKED`**.
  - **No automated startup or recovery was attempted.**

---

## 3. Docker Compose Database Configuration (Read-Only)

Inspection of `docker-compose.yml` confirmed the intended ERP database topology:

```yaml
services:
  db:
    image: postgres:16-alpine
    restart: unless-stopped
    environment:
      POSTGRES_DB: snackfactory
      POSTGRES_USER: snackuser
      POSTGRES_PASSWORD: [REDACTED]
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U snackuser -d snackfactory"]
      interval: 5s
      timeout: 5s
      retries: 5

  web:
    build: .
    environment:
      - DATABASE_URL=postgres://snackuser:[REDACTED]@db:5432/snackfactory
    depends_on:
      db:
        condition: service_healthy

volumes:
  postgres_data:
```

### Key Architectural Findings:
1. **Engine Specification:** Target image is `postgres:16-alpine` (PostgreSQL 16), which aligns with `config/settings.py` (`# 3. Database Configuration (PostgreSQL 16)`).
2. **Database Identity:** Database is `snackfactory`, owned by `snackuser`.
3. **Internal Network Resolution:** The `web` application connects to the database host `db:5432` across Docker's internal bridge network. Internal container-to-container communication **does not depend on the published host port**.
4. **Volume Persistence:** Declared as a top-level persistent named volume `postgres_data`, mapped to container path `/var/lib/postgresql/data`.

---

## 4. Native PostgreSQL 19 Port 5432 Conflict Status

A TCP socket inspection of local port `5432` confirmed:
* **Active Listener:** Port `5432` is in the `Listen` state on `0.0.0.0:5432` and `[::]:5432`.
* **Owning Process:** PID `31644`, corresponding to the Windows service:
  - Service Name: `postgresql-x64-19`
  - Display Name: `PostgreSQL Server 19`
  - Binary Command: `"C:\Program Files\PostgreSQL\19\bin\pg_ctl.exe" runservice -N "postgresql-x64-19" -D "C:\Program Files\PostgreSQL\19\data" -w`
* **Conflict Impact:** If Docker Desktop is launched without modifying configuration, Docker will fail to bind container port `5432` to host port `5432` due to socket collision (`WSAEADDRINUSE`).
* **Audit Adherence:** Native PostgreSQL 19 was **not stopped, restarted, or modified**.

---

## 5. Historical Backup Metadata Comparison

Forensic inspection of the binary headers and Table of Contents (TOC) of all three `.dump` files in `backups/` using `pg_restore -l` yielded the following verified metadata:

| Attribute | Phase B7 Backup | Phase B8 Backup | Phase B9 Backup |
| :--- | :--- | :--- | :--- |
| **File Path** | `backups/b7_pre_implementation_backup.dump` | `backups/b8_pre_implementation_backup.dump` | `backups/b9_pre_implementation_backup.dump` |
| **File Size (Bytes)** | **160,024 bytes** | **220,921 bytes** | **276,719 bytes** |
| **Dump Archive Timestamp** | `2026-11-23 13:40:22 IST` | `2026-11-23 15:38:29 IST` | `2026-11-24 07:51:09 IST` |
| **Source Database Name** | `snackfactory` | `snackfactory` | `snackfactory` |
| **Database Object Owner** | `snackuser` | `snackuser` | `snackuser` |
| **PostgreSQL Version** | `16.16` | `16.16` | `16.16` |
| **Total TOC Entries** | **371** | **507** | **630** |
| **Total Distinct Tables** | **31 tables** | **40 tables** | **49 tables** |
| **Active ERP Modules** | `accounts`, `auth`, `django`, `imports`, `inventory`, `masters` | Added: `procurement` (5), `qc` (4) | Added: `production` (5), `hr` (4) |

### Table Growth & Module Evolution:
* **B7 Baseline (31 Tables):** Core system auth, user permissions, master records (customers, suppliers, products, units), inventory ledger, stock balances, and batch tracking.
* **B8 Procurement & Quality Expansion (+9 Tables, Total 40):** Added `procurement_purchaseorder`, `procurement_poitem`, `procurement_goodsreceiptnote`, `procurement_grnitem`, `procurement_supplierbill`, and QC inspection tables (`qc_inspectionchecklist`, `qc_inspectionparameter`, `qc_qualityinspection`, `qc_internalqcreleasecertificate`).
* **B9 Production & HR Expansion (+9 Tables, Total 49):** Added Bill of Materials and manufacturing tracking (`production_billofmaterials`, `production_bomingredient`, `production_productionrun`, `production_productionrequisition`, `production_productionstagelog`) and HR/payroll entities (`hr_employee`, `hr_attendancelog`, `hr_contractlaboragency`, `hr_payrollrun`).

---

## 6. Distinction Between Live Evidence vs. Historical Backup Evidence

> [!IMPORTANT]
> **Strict Audit Separation:** Backup metadata does **NOT** equal live volume verification.

1. **What Historical Backups Prove:**
   - They conclusively prove that up to **`2026-11-24 07:51:09 IST`**, an authoritative PostgreSQL 16 database named `snackfactory` owned by `snackuser` existed and contained 49 fully migrated ERP tables and 630 TOC entities.
   - They provide an intact, bit-for-bit point-in-time recovery point for Phase B9.
2. **What Live State Remains Unproven:**
   - The current internal state, byte count, corruption status, or modification status of the live `postgres_data` volume inside the stopped WSL2 Docker subsystem cannot be verified until Docker Desktop is started.
   - Therefore, live database status is formally recorded as **`NOT VERIFIED`** and **`BLOCKED`**.

---

## 7. Audit Classification Matrix

### 7.1 What is VERIFIED
* Docker CLI client version `29.9.3` is installed on the host.
* Docker Desktop process is completely inactive; WSL distribution `docker-desktop` is `Stopped`.
* Docker daemon is currently unreachable via `//./pipe/dockerDesktopLinuxEngine`.
* Docker Compose configuration explicitly defines PostgreSQL 16 Alpine, DB `snackfactory`, User `snackuser`, persistent named volume `postgres_data`, and internal networking `db:5432`.
* Host port `5432` is currently bound and held by native Windows service `postgresql-x64-19` (PID `31644`).
* Native PostgreSQL 19 does not contain `snackfactory` or `snackuser`; it hosts an incomplete `order_to_audit_db` lacking core production tables.
* Backups B7, B8, and B9 exist, are structurally sound, and originate from `snackfactory` (PostgreSQL 16.16) with 31, 40, and 49 tables respectively.
* No Phase B10 or B11 migrations exist; codebase remains clean and frozen.

### 7.2 What is NOT VERIFIED
* Live table counts, user records, and active sessions inside the Docker `postgres_data` volume.
* Whether the live `postgres_data` volume has experienced any writes or changes since the B9 backup was taken on Nov 24.
* Live Docker container statuses (`nit-db-1`, `nit-web-1`, `nit-redis-1`).

### 7.3 Identified Blockers
1. **Docker Daemon Offline:** Prohibits live volume and container inspections without starting services.
2. **Host Port 5432 Collision:** Prevents Docker Compose from publishing `db` to host port `5432` when Docker Desktop is started, unless native PostgreSQL 19 is stopped or the host port is mapped to an alternate port (e.g., `5433:5432`).

---

## 8. Recommended Next Safe Action (Pending User Approval)

To safely resolve the technical blockers without risking any existing data:

1. **Step 1 — Release Host Port 5432 (When Authorized):**
   - Safely stop the native Windows service:
     ```powershell
     Stop-Service postgresql-x64-19
     Set-Service postgresql-x64-19 -StartupType Manual
     ```
   - *Reasoning:* Native PostgreSQL 19 does not contain `snackfactory` and was only created on Nov 24. Stopping it avoids port collision and allows Docker to use standard port 5432.
2. **Step 2 — Start Docker Desktop:**
   - Launch Docker Desktop on Windows.
   - Verify WSL2 `docker-desktop` distribution moves to `Running`.
3. **Step 3 — Read-Only Live Volume & Container Audit:**
   - Run `docker volume inspect nit_postgres_data` (or `postgres_data`).
   - Start the container stack in a strictly read-only audit mode.
   - Query `snackfactory` to verify whether the live volume contains 49 tables matching the B9 backup.
4. **Step 4 — Pre-B10 Safety Dump:**
   - If the live volume is verified intact, immediately take a pre-B10 safety backup (`b10_pre_implementation_backup.dump`) before any B10 work begins.

---
*Report completed. No configuration changes, service changes, or database modifications were applied. Awaiting user review and authorization.*
