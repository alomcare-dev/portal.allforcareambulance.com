# Allfor Care RA10 — moved

**This repository is no longer the working copy.**

Active development happens in the organisation repository:

> **`allforcareambulance/allforcareambulance`**

That repo holds the same system with the source unpacked, plus fixes that are
not reflected here. Please branch from there, not from this repo.

## Why there are two

Both repositories were seeded with the same two zip archives, uploaded on
2026-07-20. They are byte-identical — the `(1)` and `(3)` in the filenames are
browser download suffixes, not version numbers. Keeping the system in an
org-owned repository puts it under the organisation's access controls rather
than a personal account, which is the right home for a system intended to hold
patient data.

## What this repo still contains

The unpacked source and the original archives are retained here for history.
The contents are equivalent to the canonical repo as of commit `ca24523`, but
this copy will not receive further changes.

## Before any live patient use

The system is a development MVP, not a certified clinical record system. The
requirements are set out in `allforcare_ra10_system/README.md` — DPIA,
penetration test, clinical safety case, access-control review, backup/restore
test, retention schedule, incident response plan, MFA and encryption key
management among them. The seeded administrator password is a documented
default and must be changed.
