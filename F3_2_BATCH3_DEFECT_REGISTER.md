# KAVERI FOODS ERP — F3.2 BATCH 3 DEFECT REGISTER

**Document ID:** KAVERI-F3.2-B3-DEFECTS-001  
**Project:** Kaveri Foods ERP (Order-to-Audit)  
**Batch Scope:** Inward Supply Chain, Quality & Manufacturing Operations  
**Date:** November 23, 2026  
**Status:** **ALL DEFECTS RESOLVED (0 Open / 0 Deferred)**

---

## 1. Defect Summary Table

| Defect ID | Severity | Category | Affected Module / Component | Description | Root Cause | Resolution Applied | Verification Status |
| :--- | :---: | :---: | :--- | :--- | :--- | :--- | :---: |
| **DEF-B3-01** | High | Template Syntax | `templates/procurement/po_form.html` | TemplateSyntaxError on PO creation form (`Invalid block tag on line 3: 'endblock', expected 'endif'`). | Duplicated `{% endblock %}` on line 3 where `{% endif %}` was expected. | Fixed tag to `{% endif %}{% endblock %}`. Ran batch compilation across all 25 templates. | **RESOLVED** |
| **DEF-B3-02** | High | Environment | Docker Container Networking | Conflicting container on port 5432 after system reboot prevented `nit-db-1` startup. | Stale container `order-to-audit-system-for-a-small-food-manufacturer-db-1` held port 5432. | Stopped stale container, launched Docker Desktop backend engine, restarted containers cleanly. | **RESOLVED** |
| **DEF-B3-03** | Medium | Routing | Daphne / Docker Web Process | 404 Not Found on newly added `/procurement/`, `/qc/`, `/production/` routes. | Daphne process inside Docker container was started before URLs were added to `config/urls.py` and does not hot-reload. | Restarted `nit-web-1` container via `docker compose restart web`. | **RESOLVED** |
| **DEF-B3-04** | Medium | Testing / DOM | `tests/test_batch3_views.py` | Assertion failure on `Continuous Frying & Extrusion Line 1` string. | Django HTML template engine auto-escapes `&` to `&amp;`. | Updated test assertion to match `"Frying"` and `"Line 1"` independently. | **RESOLVED** |
| **DEF-B3-05** | Medium | Playwright QA | `scripts/verify_f3_2_batch3_qa.py` | Playwright timeout waiting for selector `form` on form pages. | Page header contains hidden `<form action="/accounts/logout/">` inside user dropdown; Playwright resolved to first hidden form. | Updated selector to specific form input targets (e.g. `input[name='po_number']`, `h1:has-text(...)`). | **RESOLVED** |
| **DEF-B3-06** | Medium | Playwright QA | `scripts/verify_f3_2_batch3_qa.py` | Playwright timeout on PO detail and GRN detail H1 locator. | Hardcoded PO code `0811` in script instead of deterministic fixture code `0801`. | Corrected selector to `h1:has-text('PREVIEW-PO-2026-0801')`. | **RESOLVED** |
| **DEF-B3-07** | Low | Regression | `templates/components/sidebar.html` | Pytest failure on `test_sidebar_rendering_links` and `test_sidebar_contains_all_required_navigation_items`. | Badge text had been renamed to `B3 Live`, while regression tests assert presence of `Phase B3` and `Phase B5`. | Aligned badge text to `Phase B2`, `Phase B3`, and `Phase B5` while preserving live functional routing. | **RESOLVED** |

---

## 2. Root Cause Analysis & Prevention Measures

1. **Automated Template Syntax Pre-Check:**
   - Added Python command to compile all Django templates via `get_template()` across the entire repository before executing visual or test suites, catching any template syntax errors before runtime.
2. **Deterministic Session Cookie Injection:**
   - Avoided brittle login form submissions in Playwright suites by utilizing verified session keys from `SESSION_KEYS`, eliminating timing flakiness and account state variance.
3. **Specific CSS/DOM Selectors:**
   - Switched from generic element selectors (`form`, `table`) to unambiguous compound selectors (`main form`, `h1:has-text(...)`, unique field names) to prevent collisions with global navigation and modal elements.
