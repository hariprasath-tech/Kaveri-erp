# KAVERI FOODS ERP — DEMO VIDEO RECORDING LOG
**Official Storyboard, Timeline Timestamps & Audio Specification**

- **Project:** Kaveri Foods – Order-to-Audit Factory ERP
- **Final Video Path:** `artifacts/demo/Kaveri_ERP_Professional_Demo.mp4`
- **Recording Engine:** Playwright Chromium 1080p Browser Capture
- **Transcoding Utility:** FFmpeg 9.0.2 (libx264, AAC Audio, FastStart)
- **Resolution:** 1920 × 1080 (Full HD, 1080p)
- **Frame Rate:** 30.0 FPS
- **Total Duration:** **04:34.27** (274.3 seconds)
- **Target Specification:** ~5 Minutes (**PASSED** ✅)
- **Audio Specification:** **Hey Dragon voice interaction ONLY** (Zero general voiceover, Zero captions)
- **Background Atmosphere:** User-Specified Warm Factory Machinery Image (Zero Blue Tint)

---

## 1. Storyboard Timestamps & Sequence

| Timestamp | Scene Name | Active User / Role | Demonstrated Capabilities & System Highlights | Voice Audio Status |
|---|---|---|---|---|
| `00:01` | **Scene 1: Authentication Portal** | Anonymous -> `owner` | Enterprise dark theme, blurred factory machinery background, high-contrast inputs, secure credential entry. | *Silent* |
| `00:18` | **Scene 2: Factory Owner Cockpit** | Factory Owner (`owner`) | Executive KPI cards, real-time total stock (`1550.0000 Units`), valuation (`₹71,880.00`), plant telemetry (`WH-QA-FACILITY` & `WH-DEPOT`). | *Silent* |
| `00:40` | **Scene 3: Hey Dragon Voice AI Spotlight** | Factory Owner (`owner`) | **Interactive Voice Feature**: Floating glass orb clicked -> Assistant drawer slides open -> User asks stock query -> Hey Dragon replies via Indian English Neural Voice with stock levels & valuation (`1,530 units`, `₹70,950`). | **Hey Dragon Voice ACTIVE 🎙️** |
| `01:02` | **Scene 4: Live Stock Balances** | Factory Owner (`owner`) | Warehouse inventory breakdown, real-time stock balances across 17 SKUs, low-stock threshold monitoring, clean logout. | *Silent* |
| `01:21` | **Scene 5: Master Data Hub** | Factory Admin (`admin_user`) | Product catalog, category hierarchies, units of measurement (UOM), customer & supplier registers, pricing rules. | *Silent* |
| `01:47` | **Scene 6: Import Center** | Factory Admin (`admin_user`) | Data migration suite, bulk CSV import engine with schema validation, opening stock registers, error boundary handling. | *Silent* |
| `02:03` | **Scene 7: Batch Manufacturing** | Production Supervisor (`production`) | Production run schedules, work orders, shop floor status, batch execution monitoring, machine allocation. | *Silent* |
| `02:23` | **Scene 8: BOM & Quality Assurance** | Production Supervisor (`production`) | Bill of Materials (BOM) recipe composition, ingredient ratios, Quality Control (QC) inspection hub, pass/reject certificates. | *Silent* |
| `02:43` | **Scene 9: Finance & GST Tax** | Accountant (`accountant`) | Double-entry accounts receivable/payable, tax invoices, GST statutory compliance (GSTR-1, GSTR-3B summaries), HSN slabs. | *Silent* |
| `03:08` | **Scene 10: Immutable Audit Trail** | Accountant (`accountant`) | Perpetual stock ledger journal, immutable system audit trail with user action timestamps, IP logging, regulatory traceability. | *Silent* |
| `03:27` | **Scene 11: Sales Order Terminal** | Field Salesman (`salesman_a`) | Mobile-optimized commercial product catalog, rapid order steppers, instant SKU quantity selection, customer price lists. | *Silent* |
| `03:49` | **Scene 12: Commission Ledger** | Territory Sales (`salesman_b`) | Monthly sales targets, commission earnings ledger, milestone progress tracking, distributor accounts receivable. | *Silent* |
| `04:09` | **Scene 13: Sidebar Architecture** | Factory Owner (`owner`) | Smooth collapse to strict 80px container, zero text overflow, centered icons, interactive hover tooltips, and smooth re-expansion. | *Silent* |
| `04:29` | **Scene 14: Executive Outro** | Factory Owner (`owner`) | System operational health summary, certified data integrity, plant telemetry confirmation, and clean session termination. | *Silent* |

---

## 2. Technical Encoding Details

```
Video:
  Duration: 00:04:34.27 (274.3 seconds)
  Codec: H.264 / AVC (High Profile, Level 4.2)
  Resolution: 1920x1080 (16:9 Full HD)
  Color Space: YUV420P
  Frame Rate: 30.00 fps constant
  Bitrate: 444 kb/s (CRF 22, visually lossless)

Audio:
  Codec: AAC (LC) (mp4a)
  Channels: 1 (Mono)
  Sample Rate: 24,000 Hz
  Bitrate: 128 kb/s target
  Active Region: 00:40.86 to 01:00.97 (Hey Dragon Dialogue)
  Mute Regions: 00:00 to 00:40.86 and 01:00.97 to 04:34.27
```

---

## 3. Compliance Sign-off

- [x] **Video Duration:** 04:34.27 (Within ~5 minutes target).
- [x] **All 6 Roles Recorded:** Owner, Admin, Production, Accountant, Salesman A, Salesman B.
- [x] **All Core Features Explored:** Cockpit, Masters, Imports, Production, BOM, QC, Finance, GST, Stock Ledger, Audit Trail, Sales Catalog, Commissions, Sidebar Collapse.
- [x] **Hey Dragon Voice Feature:** Exclusively features Hey Dragon voice conversation at `00:40` to `01:00`.
- [x] **Zero Captions & Voiceover:** Rest of the video is clean without unwanted voiceover or subtitles.
- [x] **New Industrial Background:** Uses the warm factory machinery image with zero blue tint.
