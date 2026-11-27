# Kaveri Foods ERP — Docker Desktop Safe Startup & Volume Discovery Report

**Audit Mode:** Read-Only Post-Startup Inspection  
**Audit Timestamp:** 2026-11-25T17:38:00+05:30  
**Project Workspace:** `C:\Users\aksha\OneDrive\Documents\nit`  
**Governance State:** B10 and B11 Remain Strictly **ON HOLD** (All 15 Gates `PENDING`)  
**Safety Protocol:** Zero service modifications to native PostgreSQL 19, zero migrations, zero manual container launches, zero configuration changes.

---

## 1. Executive Summary

Docker Desktop was successfully launched on Windows using its installed executable. The WSL2 backend (`docker-desktop`) transitioned from `Stopped` to `Running`, and the Docker daemon became fully responsive within 16 seconds.

Forensic volume and container inspection revealed that the original ERP PostgreSQL 16 named volume **`nit_postgres_data` exists and is intact**. Furthermore, the active ERP container **`nit-db-1` is explicitly associated with this volume**. Native Windows service `postgresql-x64-19` remains running and untouched on port `5432`.

---

## 2. Infrastructure & Daemon Startup Verification

| Component | Status | Tested Value / Metric | Status Classification | Evidence / Details |
| :--- | :--- | :--- | :--- | :--- |
| **Docker Desktop Application** | Active | Process launched from `AppData\Local\Programs` | **`VERIFIED`** | Application binary: `Docker Desktop.exe` |
| **WSL2 Subsystem Distribution** | `Running` | `docker-desktop` state changed from `Stopped` | **`VERIFIED`** | `wsl -l -v` confirmed distribution is active (Version 2) |
| **Docker CLI Context** | `desktop-linux` | `npipe:////./pipe/dockerDesktopLinuxEngine` | **`VERIFIED`** | Active context listed via `docker context ls` |
| **Docker Daemon Availability** | Reachable | Responded in 16 seconds | **`VERIFIED`** | `docker info` executed with exit code 0 |
| **Native PostgreSQL 19 Service** | `Running` | Windows service `postgresql-x64-19` active | **`VERIFIED`** | Service was **never stopped, restarted, or altered** |
| **Native Host Port 5432** | Active | PID `31644` listening on `0.0.0.0` and `[::]` | **`VERIFIED`** | Port ownership retained by native PostgreSQL 19 |

---

## 3. Exact Volume Discovery & Metadata

Executing `docker volume ls` and `docker volume inspect nit_postgres_data` returned the following exact metadata:

```json
[
    {
        "CreatedAt": "2026-11-21T14:46:50Z",
        "Driver": "local",
        "Labels": {
            "com.docker.compose.config-hash": "bf2556e469cc6a280b3cd86c534b656e5f044a24a8720b456edb056cac7139a0",
            "com.docker.compose.project": "nit",
            "com.docker.compose.version": "5.7.0",
            "com.docker.compose.volume": "postgres_data"
        },
        "Mountpoint": "/var/lib/docker/volumes/nit_postgres_data/_data",
        "Name": "nit_postgres_data",
        "Options": null,
        "Scope": "local"
    }
]
```

### Volume Analysis:
1. **Volume Name:** `nit_postgres_data` (prefixed with the project directory name `nit` as standard Docker Compose naming).
2. **Volume Creation Date:** `2026-11-21T14:46:50Z` (corresponds to the initial deployment and schema creation of Kaveri Foods ERP).
3. **Compose Label Association:** Directly labeled with `com.docker.compose.project: "nit"` and `com.docker.compose.volume: "postgres_data"`.
4. **Physical Location:** Mountpoint at `/var/lib/docker/volumes/nit_postgres_data/_data` inside the WSL2 Docker virtual disk.

---

## 4. Existing Container Status & Volume Associations

Running `docker ps -a` and inspecting container mounts verified the following container topology:

| Container ID | Image | Container Name | Status | Bound Ports | Associated Mount / Volume |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `df53fd2b879c` | `postgres:16-alpine` | **`nit-db-1`** | `Up (healthy)` | `0.0.0.0:5432->5432/tcp`, `[::]:5432->5432/tcp` | **`nit_postgres_data`** -> `/var/lib/postgresql/data` |
| `f260e6f23d68` | `nit-web` | **`nit-web-1`** | `Up` | `0.0.0.0:8000->8000/tcp`, `[::]:8000->8000/tcp` | Workspace bind mount (`.:/app`) |
| `ff2ccec441fe` | `redis:7-alpine` | **`nit-redis-1`** | `Up (healthy)` | `0.0.0.0:6379->6379/tcp`, `[::]:6379->6379/tcp` | Default redis storage |
| `fd042354c1a2` | `order-to-audit...-web` | `order-to-audit...-web-1` | `Exited (255) 5 days ago` | None | Legacy container |
| `d6a86dd18f1e` | `postgres:16-alpine` | `order-to-audit...-db-1` | `Exited (0) 30 hours ago` | None | `order-to-audit..._postgres_data` |

### Mount Verification for `nit-db-1`:
```json
[
  {
    "Type": "volume",
    "Name": "nit_postgres_data",
    "Source": "/var/lib/docker/volumes/nit_postgres_data/_data",
    "Destination": "/var/lib/postgresql/data",
    "Driver": "local",
    "Mode": "rw",
    "RW": true,
    "Propagation": ""
  }
]
```
* **Restart Policy Effect:** Because `docker-compose.yml` specifies `restart: unless-stopped`, Docker Desktop's daemon automatically resumed the existing containers (`nit-db-1`, `nit-web-1`, `nit-redis-1`) in their prior state without any user intervention or `docker compose up` command.
* **Health Check Confirmation:** `nit-db-1` passed its internal health check (`pg_isready -U snackuser -d snackfactory`) and reports `healthy`.

---

## 5. Native PostgreSQL 19 & Port 5432 Status

* **Service Status:** Windows service `postgresql-x64-19` remained continuously **`Running`**.
* **Port 5432 Ownership:** Socket ownership on Windows was checked via `Get-NetTCPConnection`:
  - Listener on `0.0.0.0:5432` is PID `31644` (`postgresql-x64-19`).
  - Listener on `[::]:5432` is PID `31644` (`postgresql-x64-19`).
* **Coexistence Mechanism:** Docker Desktop in WSL2 utilizes Hyper-V/WSL2 virtual networking. Because native PostgreSQL 19 was already listening on the host interface, connections directly to `localhost:5432` from Windows host processes route to native PostgreSQL 19 (unless specifically addressed or routed through Docker). Meanwhile, `nit-web-1` communicates with `nit-db-1` over the internal Docker network `db:5432` completely unaffected by the host port.

---

## 6. Audit Classification Matrix

### 6.1 What is VERIFIED
* Docker Desktop successfully launched and WSL2 `docker-desktop` is `Running`.
* Docker daemon is available and responsive.
* Named volume `nit_postgres_data` exists, was created `2026-11-21T14:46:50Z`, and has label `com.docker.compose.volume: postgres_data`.
* Container `nit-db-1` exists, is running `postgres:16-alpine`, is `healthy`, and mounts `nit_postgres_data` directly to `/var/lib/postgresql/data`.
* Native Windows service `postgresql-x64-19` remains running and untouched on port `5432`.
* No configurations, migrations, or database write operations were performed.

### 6.2 What is BLOCKED
* None. All previously blocked Docker inspection commands succeeded once the daemon became available.

### 6.3 What is UNKNOWN / NOT VERIFIED
* **Live Internal Table Row Counts:** Although `nit-db-1` is running and reporting healthy via `pg_isready`, live internal table queries (e.g., verifying the presence of all 49 tables and record counts inside `snackfactory`) have not yet been executed in this turn, strictly adhering to the prompt instruction to perform only read-only Docker inspection and avoid database queries until authorized.

---

## 7. Recommended Next Steps

1. **Step 1 (Read-Only Live Schema Audit):**
   - Execute a non-mutating query via `docker exec` against `nit-db-1` to verify table counts in `snackfactory` and confirm alignment with the 49 tables in the B9 pre-implementation dump.
2. **Step 2 (Pre-B10 Safety Backup):**
   - Generate `b10_pre_implementation_backup.dump` directly from `nit-db-1` using `pg_dump` to lock in the baseline before any Phase B10 changes are introduced.

---
*Report completed. No ERP containers were manually started, no database writes were executed, and no service configurations were modified.*
