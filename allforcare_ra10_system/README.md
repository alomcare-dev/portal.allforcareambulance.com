# Allfor Care RA10 Ambulance Management System

Runnable MVP for patient records, transport bookings, RA10 triage, dashboards and audit logging.

## Start with Docker
1. Install Docker Desktop.
2. Change all default passwords and secrets in `docker-compose.yml`.
3. Run: `docker compose up --build`
4. Open the web app at `http://localhost:5173`.
5. API documentation is at `http://localhost:8000/docs`.

Default development login:
- Email: `admin@allforcare.local`
- Password: `ChangeMe123!`

## Modules included
- JWT login and role field
- Patient master record and search
- Clinical and mobility information
- Consent and safeguarding flags
- Transport bookings
- RA10 triage and 999 escalation records
- Patient timeline
- Executive dashboard
- Audit logs
- PostgreSQL production database and SQLite local fallback

## Important before live patient use
This is a development MVP, not a certified clinical record system. Complete a DPIA, penetration test, clinical safety case, access-control review, backup/restore test, retention schedule, incident response plan, and supplier-hosting assessment. Add MFA, encryption key management, document malware scanning, immutable audit storage, record version history, automatic logout, disaster recovery and production monitoring.
