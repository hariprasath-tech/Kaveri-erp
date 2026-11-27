# Kaveri Foods Order-to-Audit ERP — F3 Frontend Component Architecture

**Document Version:** 3.1  
**Architecture:** Django 5.2 Templates + Tailwind CSS 3.4 + Alpine.js 3.14 + HTMX 2.0  
**Design Theme:** Manufacturing Dark ERP (High contrast, industrial slate/stone canvas, emerald & foundry orange accents)  
**Target Viewports:** Desktop (1440×900), Laptop (1024×768), Tablet (768×1024), Mobile (375×812)  

---

## 1. Architectural Principles & Layout Hierarchy

Every application screen inside Kaveri Foods ERP follows a standard 4-tier structural layout:

```
+---------------------------------------------------------------------------------------+
|  TOPBAR: Global Search (Ctrl+K), Notifications, Real-Time WS Status, User Profile    |
+-------------------+-------------------------------------------------------------------+
|                   |  PAGE HEADER: Breadcrumb, Entity Title, Status Badge, Action Bar  |
|  SIDEBAR:         +-------------------------------------------------------------------+
|  - Logo & Plant   |  TELEMETRY & FILTER STRIP: Search, Filter Dropdowns, KPI Pill Bar |
|  - Nested Modules +-------------------------------------------------------------------+
|  - Role Indicator |  PRIMARY CONTENT SURFACE:                                         |
|  - Quick Collapse |  - Data Table with Sticky Header & Pagination                     |
|                   |  - Multi-Column Form with Floating Labels & Inline Validation     |
|                   |  - Document View (Invoice, Challan, PO Slip with Print Engine)   |
|                   |  - Kanban / Workflow Stepper                                      |
+-------------------+-------------------------------------------------------------------+
|  BOTTOM / OVERLAY: Event-Driven Toast Alerts, Slide-in Drawers, Confirmation Modals   |
+---------------------------------------------------------------------------------------+
```

---

## 2. Reusable Component Specifications

### 2.1 Page Header & Breadcrumb (`components/breadcrumb.html`, `page_header`)
- **Structure:**
  - Micro-breadcrumb tracking: `Home / Operations / Inventory / Stock Overview`
  - Left-aligned primary `h1` in `font-display` (22px–24px on desktop, 18px–20px on mobile).
  - Status chip (e.g. `POSTED`, `DRAFT`, `CRITICAL`).
  - Right-aligned Action Bar: Secondary action buttons (Export CSV/XLSX, Print, Filter toggle) + Primary CTA button (`bg-[#164e3b]` with icon).
- **HTMX Support:** Action buttons support `hx-get`, `hx-post`, or standard URL navigation with `hx-boost="true"`.

### 2.2 Sidebar Navigation & Nested Menus (`components/sidebar.html`)
- **Interaction Model:**
  - Alpine.js reactive state: `operationsOpen`, `commerceOpen`, `financeOpen`, `adminOpen`, `sidebarOpen` (mobile drawer).
  - Active Route Detection: Exact match highlighting (`bg-[#164e3b] text-white font-semibold shadow-warm-sm`).
  - Phase Badges: Semantic version pills (e.g. `F2.1`, `B2`, `Excel`) to indicate operational readiness.
  - Mobile Capability: Off-canvas slide-out drawer on `< md` screens with overlay blur backdrop.

### 2.3 KPI & Telemetry Cards (`components/kpi_card.html`, `summary_card.html`)
- **Grid Layout:** Responsive CSS Grid (`grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4`).
- **Typography:**
  - Metric label: `text-xs font-mono uppercase tracking-wider text-ink-muted`.
  - Primary value: `text-2xl sm:text-3xl font-bold font-display text-ink tracking-tight` (formatted with Indian currency `₹` or unit suffix).
  - Trend / Variance indicator: `components/variance_indicator.html` (`+12.4% vs last week` in green/red).
- **Sub-Metric Strip:** Bottom progress or category distribution bar (`components/variance_bar.html`).

### 2.4 High-Performance Data Tables (`components/table.html`, `data_row.html`)
- **Container Structure:**
  - Wrapped inside `overflow-x-auto` to prevent horizontal viewport blowout on small screens.
  - Sticky table headers (`thead class="sticky top-0 bg-surface-2 border-b border-line z-10"`).
- **Typography & Alignment:**
  - Headers: `text-xs font-mono font-semibold uppercase text-ink-muted px-4 py-3 text-left`.
  - Body cells: `text-sm text-ink px-4 py-3.5 border-b border-line/60`.
  - Numbers & Quantities: Strictly right-aligned (`text-right font-mono`), formatted with 4 decimals.
  - Financial Values: Right-aligned (`text-right font-mono font-medium`).
- **Row Hover & Selection:**
  - Row hover highlight (`hover:bg-surface-2/60 transition-colors`).
  - Batch select checkboxes for multi-row operations.

### 2.5 Search, Filters & Pagination (`components/search_input.html`, `pagination.html`)
- **Search Input:**
  - Alpine.js debounced input (`@input.debounce.300ms="$dispatch('search', $event.target.value)"`) or HTMX live search (`hx-get="..." hx-trigger="keyup changed delay:300ms"`).
  - Clear button trigger when search string is non-empty.
- **Filter Bar:**
  - Preset date range widget (`components/date_range.html`): "Today", "Yesterday", "This Week", "Month to Date", "Custom".
  - Multi-select category/warehouse filter chips (`components/chip.html`).
- **Pagination:**
  - Shows total records count: `Showing 1 to 25 of 142 records`.
  - Page size dropdown selector (`10`, `25`, `50`, `100`).
  - Accessible previous/next controls with numbered page pills.

### 2.6 Form Architecture & Validation (`components/input.html`, `select.html`, `textarea.html`)
- **Form Layouts:**
  - Multi-section cards (`border border-line rounded-xl bg-surface p-5 sm:p-6 space-y-5`).
  - Form grid: `grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5`.
- **Field Styling:**
  - Form labels: `text-sm font-semibold text-ink flex items-center justify-between`.
  - Inputs: `w-full rounded-md border border-line bg-surface-2 px-3.5 py-2.5 text-sm text-ink focus:border-emerald-600 focus:ring-1 focus:ring-emerald-600 outline-none`.
  - Help text: `text-xs text-ink-muted mt-1`.
  - Error rendering: `text-xs text-rose-500 font-medium mt-1 flex items-center gap-1`.
- **Dynamic Line Items (Inline Formsets):**
  - Alpine.js reactive repeater (`x-data="{ items: [...] }"`) for POs, Sales Orders, BOM recipes, and movements.
  - Instant recalculation of line total, GST breakdown, and grand total.

### 2.7 Confirmation Dialogs & Modals (`components/modal.html`)
- **Modal Primitive:**
  - Centered backdrop overlay with blur (`fixed inset-0 z-50 bg-black/60 backdrop-blur-sm`).
  - Escape key dismiss (`@keydown.escape.window="open = false"`).
  - Focus trapping and auto-focus on primary button.
  - Three semantic variants: Danger / Reject (Crimson), Warning (Amber), Neutral / Confirm (Emerald).

### 2.8 Drawers & Side Sheets (`components/drawer.html`, `bottom_sheet.html`)
- **Usage:**
  - Right-side slide-over drawer for entity detail view (quick SKU inspection, order summary, audit log history).
  - Bottom sheet on mobile (`< sm`) for filter menus and quick actions.

### 2.9 Status & Semantic Badges (`components/status_badge.html`, `stock_badge.html`)
- **Color Token Mapping:**
  - `APPROVED` / `COMPLETED` / `ACTIVE`: Emerald pill (`bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/20`).
  - `DRAFT` / `PENDING`: Slate pill (`bg-slate-500/10 text-slate-700 dark:text-slate-300 border-slate-500/20`).
  - `QUARANTINE` / `LOW_STOCK` / `REORDER`: Amber pill (`bg-amber-500/10 text-amber-700 dark:text-amber-300 border-amber-500/20`).
  - `REJECTED` / `CANCELLED` / `EXPIRED`: Crimson pill (`bg-rose-500/10 text-rose-700 dark:text-rose-300 border-rose-500/20`).

### 2.10 Empty, Loading & Error States (`components/empty_state.html`, `skeleton.html`)
- **Empty State:**
  - Industrial vector icon, contextual header (`"No Purchase Orders Found"`), explanation (`"Get started by creating your first vendor order"`), and primary CTA button.
- **Loading State:**
  - Skeleton wireframe matching the exact table or form grid layout with animated pulse (`animate-pulse bg-surface-2 rounded`).

### 2.11 Event-Driven Toast Notifications (`components/toast.html`)
- **Toaster Mechanism:**
  - Fixed viewport bottom-right (`fixed bottom-5 right-5 z-50 flex flex-col gap-2.5 max-w-sm`).
  - Alpine listener: `window.addEventListener('notify', e => addToast(e.detail))`.
  - HTMX response header integration: `HX-Trigger: {"notify": {"type": "success", "message": "Record saved."}}`.

---

## 3. Responsive Breakpoint Strategy

| Breakpoint | Target Devices | Layout Adaptations |
| :--- | :--- | :--- |
| **Mobile (`< 640px`)** | iPhone, Android Phones | Sidebar collapsed into slide-over drawer; table columns scroll horizontally; KPI cards stack vertically; touch targets $\ge 44 \times 44$ px. |
| **Tablet (`640px – 1023px`)** | iPad, Surface Tablets | 2-column KPI grids; compact action headers; floating assistant launcher. |
| **Desktop (`1024px – 1439px`)**| Laptops, Small Monitors | Persistent 260px sidebar; 3-column form grids; dual-table side-by-side view. |
| **Large Desktop (`$\ge$ 1440px`)**| Factory Terminal Displays| Full wide master-detail layouts; persistent real-time telemetry panels. |
