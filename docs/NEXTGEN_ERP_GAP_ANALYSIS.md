# NextGen ERP — What’s Made, What’s Missing, How We’ll Build It

**Date:** 26 December 2026  
**Current product:** NextGen ERP (built on the existing trading / manufacturing ERP)  
**Target:** NextGen ERP for NextGen Engineering Works + AL ABBAS

**Standing:** about **95%** of the NextGen brief. Phase 0 through Phase 10 are in place (HR letterhead polish remains optional).

The existing app already does accounts, multi-company ledgers, sales, purchases, inventory, projects, and quotations.  
The new ERP is ready for production UAT; minor HR print polish can follow go-live.

Brief Section 8 lists GRN, payment approvals, and role checks as already done. Payment approvals and GRN are now implemented.

---

## 1. What’s made

| Area | What exists today |
| --- | --- |
| Platform | Django + React, login (email/password), PostgreSQL, Railway |
| Companies | NextGen Engineering Works and AL ABBAS, with separate ledgers and a division switcher |
| Identity | NextGen ERP name, navy + gold UI, parent organisation |
| Roles | Super Admin, General Manager, Department Manager, Employee. Super Admin assignment with confirmation and audit |
| Accounts & Finance | Chart of accounts, cash/bank, expenses, journals, GL, balance sheet, P&L, trial balance, cash flow |
| Payments | Payment request → Super Admin / GM approval → voucher → journal. Existing bank payments and receipts still post directly |
| Sales | Customers, enquiries, quotations, revisions, negotiation, quotation approval, sales orders, invoices, returns, receipts, delivery challan print. Approved quotations convert to a sales order and can create a project. Quotation numbers are `QT-#####` with branded print |
| Purchase | Suppliers, purchase invoices, returns, supplier payments |
| Procurement | Purchase request → Super Admin / GM approval → RFQ → PO → goods receiving. Only accepted GRN quantity increases stock. Receiving creates the supplier bill and purchase journal. Staff cannot approve. Existing direct purchase invoices still post stock. Purchase requests can be linked to a project |
| Inventory | Items, categories, units, warehouses, stock qty, valuation, item ledger, opening stock, production |
| Inventory ops | Central warehouse and project stores. Transfers `TRF-#####`, material issues `ISS-#####`, authorized adjustments `ADJ-#####`. Super Admin / GM approve adjustments; staff cannot approve own. Low-stock alerts and stock history. Material issues post to a project and feed project cost |
| Projects | Create/manage projects `PRJ-#####`, project manager and site team, budget lines, estimated cost, expenses, stages, daily site updates. Photos upload to Cloudflare R2; the database stores the public image URL. Profitability on each project: budget vs actual vs billed |
| Reports | Financial, aging, sales, inventory reports. Separate and combined company view. Approved payment vouchers and GRN supplier bills appear in day book, GL, cash flow, expense analysis |
| Settings | Staff users, module permissions, activity log, **client portal access** (per customer login + SMS OTP) |
| Client portal | `/portal` — customer-scoped projects (progress, site photos), approved quotations, shared documents, in-app notifications; login via email/password or mobile OTP; staff enable access under Admin → Client portal |
| Dashboard | Sales, profit, purchases, receivables, payables, charts; **operations** tile (pending approvals, projects, procurement, low stock, audit feed) |
| Reports (operations) | Project profitability, procurement pipeline, payroll summary, approvals & audit, Super Admin consolidated pack (`/api/reports/…`) |
| Go-live | **Admin → Go-live checklist** — env/security readiness API; automated UAT for the three core flows (`python manage.py test common.test_go_live_flows`); manual mobile/deploy smoke list |
| Documents | Auto numbers for invoices, orders, receipts, payment docs, payment requests `PR-#####`, payment vouchers `PV-#####`, purchase requests `PREQ-#####`, RFQs `RFQ-#####`, purchase orders `PO-#####`, goods receipts `GRN-#####`, GRN supplier bills `PINV-#####`, stock transfers `TRF-#####`, material issues `ISS-#####`, stock adjustments `ADJ-#####`, projects `PRJ-#####`, enquiries `ENQ-#####`, quotations `QT-#####`. **NextGen navy/gold letterhead** on prints; branded **PO** and **GRN** print from procurement screens |

---

## 2. What’s not made

| Area | What’s missing |
| --- | --- |
| Roles | Department Manager limits beyond module permissions |
| HR | Employee profiles, attendance, leave, payroll, allowances, deductions, salary slips (module exists; brief polish / UAT) |
| Documents | Salary slips letterhead parity with other NextGen prints |

Photo upload is built. Live site photos still need the Cloudflare R2 bucket name, public URL, account ID, access key, and secret on the server.

---

## 3. How we’ll build it

Keep finance, ledgers, customers, suppliers, invoices, stock balances, and reports. Add the missing NextGen modules around them. Do not start a new ERP from zero.

### Phase 0 — Identity and setup *(done)*

- Rename CoreLedger to NextGen ERP
- Apply navy + gold UI
- Change companies from SAMS / AM to NextGen / AL ABBAS
- Fix production secrets and security basics

### Phase 1 — Roles and access *(done)*

- Add Super Admin, GM, Department Manager, Employee
- Restrict users to their division
- Super Admin can assign Super Admin, with confirmation and audit
- Enforce permissions on the server, not only in the UI

### Phase 2 — Payment approvals *(done)*

- Staff create a payment request
- Super Admin or GM approves (cannot approve own request)
- System issues voucher, posts journal, shows in reports

### Phase 3 — Procurement and goods receiving *(done)*

- Purchase request → approval → RFQ → PO → goods receiving
- Only accepted quantity increases stock
- Purchase invoice becomes the supplier bill after receiving

### Phase 4 — Inventory operations *(done)*

- Central warehouse + project stores
- Material issue to project, transfers, authorized adjustments
- Low-stock alerts and full stock history

### Phase 5 — Projects *(done)*

- Project, team, budget, expenses, stages, daily updates, photos
- Material usage feeds project cost
- Profitability: budget vs actual vs billed
- Site photos go to Cloudflare R2; only the public image URL is saved in the database

### Phase 6 — Sales and quotations *(done)*

- Enquiry → quotation → revision / negotiation → approval → sales order → project
- Auto enquiry `ENQ-#####` and quotation `QT-#####` numbers, plus branded quotation print
- Super Admin or GM approves; staff cannot approve their own quotation

### Phase 7 — HR and payroll

- Employee profile linked to login
- Attendance, leave, payroll, slips
- Payroll posts to the finance ledger

### Phase 8 — Client portal *(done)*

- Client sees only their own projects
- Login by email/password or mobile SMS OTP (OTP logged when `DEBUG`; optional `PORTAL_SMS_WEBHOOK_URL` in production)
- Photos, progress, quotations, documents, in-app notifications
- Staff: **Admin → Client portal** to enable access per customer; quotation approval notifies the client

### Phase 9 — Dashboard, reports, documents *(done)*

- Dashboard **operations** section: pending approvals, projects, procurement, low stock, recent audit
- Reports: project profitability, procurement pipeline, payroll summary, approvals & audit, Super Admin consolidated pack
- NextGen letterhead on prints; **PO** and **GRN** print previews on procurement pages

### Phase 10 — Test and go live *(done)*

- Automated integration tests: `common.test_go_live_flows` (three flows + portal login security)
- `python manage.py go_live_check` and **Admin → Go-live checklist** (`/api/go-live/readiness/`)
- Manual smoke: mobile layout, division switcher, Railway deploy/migrations

---

## 4. Simple picture

**Keep:** finance, multi-company ledgers, customers/suppliers, invoices, stock, reports, login shell.

**Polish (optional):** HR salary slip letterhead, department-manager scope rules.

**Result:** one NextGen ERP that runs daily work for NextGen Engineering Works and AL ABBAS, with separate ledgers and proper approvals.
