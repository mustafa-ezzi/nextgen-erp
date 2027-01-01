# NextGen ERP test users

Use these accounts on the live app:

- Frontend: https://nextgen-erp.up.railway.app
- Backend: https://miraculous-upliftment-production.up.railway.app

| Role | Email | Password | Company |
| --- | --- | --- | --- |
| Super Admin | `admin@nextgen.test` | `nextgen123` | NextGen + AL ABBAS |
| General Manager | `gm@nextgen.test` | `nextgen123` | NextGen + AL ABBAS |
| Department Manager | `dm@nextgen.test` | `nextgen123` | NextGen |
| Employee | `staff@nextgen.test` | `nextgen123` | NextGen |
| Employee | `alabbas@test.com` | `alabbas123` | AL ABBAS |

## What each login can test

- Super Admin: full access, approvals, staff, both companies
- General Manager: full module access and approvals, cannot assign Super Admin
- Department Manager: limited modules (`dashboard`, `payment_requests`, `procurement`, `inventory_ops`, `projects`)
- NextGen staff: same limited modules, only assigned / own records where the app scopes them
- AL ABBAS staff: AL ABBAS company only, dashboard

To recreate these users on the backend:

```bash
python manage.py seed_users
```

To preload QA demo suppliers, customers, warehouses, projects, stock, enquiry, HR employee, and portal login (search **QA Demo** in the app):

```bash
# Local
py -3 manage.py seed_qa_data

# Railway (from backend folder; runs on the server, not your PC)
railway ssh --environment production --service miraculous-upliftment python manage.py seed_qa_data
```

Portal test user: `qa-portal@demo.test` / `qaPortal123` (see `docs/USER_GUIDE.txt` Section A2).
