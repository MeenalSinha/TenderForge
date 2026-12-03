# TenderForge — API Route Protection Matrix

**Verified:** 2026-12-03  
**Method:** Source inspection + `ruff check` + 125-test suite execution

Legend: ✅ Protected  |  🌐 Public (intentional)  |  ❌ Unprotected (finding)

---

## Summary

| Status | Count |
|--------|-------|
| Protected (authenticate_user or require_role) | 24 |
| Intentionally public | 1 |
| **Unprotected (finding)** | **0** |

All 8 previously unprotected modules were fixed in this audit.

---

## Route Module Matrix

### 🌐 health.py — Public (intentional)
Liveness and readiness probes must be unauthenticated for orchestration platforms.

| Method | Path | Auth | Role |
|--------|------|------|------|
| GET | `/health` | None | Public |
| GET | `/health/ready` | None | Public |
| GET | `/health/live` | None | Public |

---

### ✅ auth.py
| Method | Path | Auth | Role |
|--------|------|------|------|
| POST | `/auth/register` | None | Public |
| POST | `/auth/login` | None | Public |
| POST | `/auth/logout` | Bearer (optional) | Public |
| GET | `/auth/me` | `get_current_user_claims` | Any authenticated |
| POST | `/auth/forgot-password` | None | Public |
| POST | `/auth/reset-password` | None | Public |
| POST | `/auth/change-password` | `get_current_user_claims` | Any authenticated |

---

### ✅ analytics.py
| Method | Path | Auth | Role |
|--------|------|------|------|
| GET | `/analytics/*` | `authenticate_user` | Viewer+ |

---

### ✅ bid_decision.py
| Method | Path | Auth | Role |
|--------|------|------|------|
| POST | `/tenders/{id}/bid-decision` | `require_role` | Reviewer+ |
| GET | `/tenders/{id}/bid-decision` | `authenticate_user` | Viewer+ |

---

### ✅ bid_outcomes.py
| Method | Path | Auth | Role |
|--------|------|------|------|
| POST | `/bid-outcomes` | `authenticate_user` | Author+ |
| GET | `/bid-outcomes` | `authenticate_user` | Viewer+ |
| GET | `/bid-outcomes/{id}` | `authenticate_user` | Viewer+ |

---

### ✅ compliance.py *(fixed this audit)*
| Method | Path | Auth | Role |
|--------|------|------|------|
| POST | `/tenders/{id}/compliance/evaluate` | `require_role` | Reviewer+ |
| GET | `/tenders/{id}/compliance` | `authenticate_user` | Viewer+ |

---

### ✅ deadlines.py
| Method | Path | Auth | Role |
|--------|------|------|------|
| POST | `/tenders/{id}/deadlines` | `authenticate_user` | Author+ |
| GET | `/tenders/{id}/deadlines` | `authenticate_user` | Viewer+ |

---

### ✅ documents.py *(fixed this audit)*
| Method | Path | Auth | Role |
|--------|------|------|------|
| POST | `/documents` | `require_role` | Author+ |
| GET | `/documents` | `authenticate_user` | Viewer+ |
| GET | `/documents/{id}` | `authenticate_user` | Viewer+ |
| GET | `/documents/{id}/content` | `authenticate_user` | Viewer+ |
| GET | `/documents/{id}/status` | `authenticate_user` | Viewer+ |

---

### ✅ evidence.py *(fixed this audit)*
| Method | Path | Auth | Role |
|--------|------|------|------|
| POST | `/organizations/{id}/profile` | `require_role` | Author+ |
| GET | `/organizations/{id}/profile` | `authenticate_user` | Viewer+ |
| POST | `/organizations/{id}/evidence` | `require_role` | Author+ |
| GET | `/organizations/{id}/evidence` | `authenticate_user` | Viewer+ |
| GET | `/evidence/{id}` | `authenticate_user` | Viewer+ |

---

### ✅ financial.py
| Method | Path | Auth | Role |
|--------|------|------|------|
| POST | `/tenders/{id}/boq` | `require_role` | Author+ |
| GET | `/tenders/{id}/boq` | `authenticate_user` | Viewer+ |
| POST | `/tenders/{id}/boq/scenarios` | `require_role` | Author+ |
| GET | `/tenders/{id}/financial-summary` | `authenticate_user` | Viewer+ |

---

### ✅ invitations.py
| Method | Path | Auth | Role |
|--------|------|------|------|
| POST | `/organizations/{id}/invitations` | `require_role` | Admin |
| GET | `/organizations/{id}/invitations` | `require_role` | Admin |
| POST | `/invitations/{token}/accept` | `authenticate_user` | Any authenticated |
| DELETE | `/organizations/{id}/invitations/{inv_id}` | `require_role` | Admin |
| GET | `/invitations/{token}` | `authenticate_user` | Any authenticated |
| POST | `/invitations/token/validate` | None | Public |

---

### ✅ knowledge.py
| Method | Path | Auth | Role |
|--------|------|------|------|
| POST | `/knowledge` | `require_role` | Author+ |
| GET | `/knowledge` | `authenticate_user` | Viewer+ |
| GET | `/knowledge/{id}` | `authenticate_user` | Viewer+ |
| PUT | `/knowledge/{id}` | `require_role` | Author+ |

---

### ✅ market.py
| Method | Path | Auth | Role |
|--------|------|------|------|
| POST | `/market-intelligence` | `require_role` | Reviewer+ |
| GET | `/market-intelligence` | `authenticate_user` | Viewer+ |
| GET | `/market-intelligence/{id}` | `authenticate_user` | Viewer+ |
| GET | `/competitor-benchmarks` | `authenticate_user` | Viewer+ |
| POST | `/market-intelligence/{id}/refresh` | `require_role` | Reviewer+ |

---

### ✅ monitoring.py
| Method | Path | Auth | Role |
|--------|------|------|------|
| POST | `/tenders/{id}/monitor` | `require_role` | Author+ |
| GET | `/tenders/{id}/monitor` | `authenticate_user` | Viewer+ |
| GET | `/monitoring/active` | `authenticate_user` | Viewer+ |

---

### ✅ opportunities.py
| Method | Path | Auth | Role |
|--------|------|------|------|
| GET | `/opportunities` | `authenticate_user` | Viewer+ |
| POST | `/opportunities/discover` | `require_role` | Author+ |
| GET | `/opportunities/{id}` | `authenticate_user` | Viewer+ |

---

### ✅ optimizations.py
| Method | Path | Auth | Role |
|--------|------|------|------|
| POST | `/proposals/{id}/optimize` | `require_role` | Reviewer+ |
| GET | `/proposals/{id}/optimize` | `authenticate_user` | Viewer+ |

---

### ✅ organizations.py
| Method | Path | Auth | Role |
|--------|------|------|------|
| POST | `/organizations` | `authenticate_user` | Any authenticated |

---

### ✅ portfolio.py
| Method | Path | Auth | Role |
|--------|------|------|------|
| GET | `/portfolio` | `authenticate_user` | Viewer+ |
| GET | `/portfolio/learning` | `authenticate_user` | Viewer+ |

---

### ✅ procurement_sources.py
| Method | Path | Auth | Role |
|--------|------|------|------|
| GET | `/procurement-sources` | `authenticate_user` | Viewer+ |
| POST | `/procurement-sources/{id}/discover` | `require_role` | Author+ |

---

### ✅ prooflink.py *(fixed this audit)*
| Method | Path | Auth | Role |
|--------|------|------|------|
| POST | `/tenders/{id}/prooflink/match` | `require_role` | Author+ |
| GET | `/tenders/{id}/prooflink` | `authenticate_user` | Viewer+ |
| POST | `/prooflink/{id}/confirm` | `require_role` | Reviewer+ |

---

### ✅ proposals.py *(fixed this audit)*
| Method | Path | Auth | Role |
|--------|------|------|------|
| POST | `/tenders/{id}/proposals` | `require_role` | Author+ |
| GET | `/proposals/{id}` | `authenticate_user` | Viewer+ |
| POST | `/proposals/{id}/audit` | `require_role` | Reviewer+ |
| GET | `/proposals/{id}/audit` | `authenticate_user` | Viewer+ |
| POST | `/proposals/{id}/approve` | `require_role` | **Approver+** |
| POST | `/proposals/{id}/export` | `require_role` | **Approver+** |

---

### ✅ risks.py
| Method | Path | Auth | Role |
|--------|------|------|------|
| POST | `/tenders/{id}/risks` | `require_role` | Author+ |
| GET | `/tenders/{id}/risks` | `authenticate_user` | Viewer+ |
| GET | `/tenders/{id}/risks/matrix` | `authenticate_user` | Viewer+ |
| POST | `/tenders/{id}/amendments` | `require_role` | Author+ |

---

### ✅ switch.py *(fixed this audit)*
| Method | Path | Auth | Role |
|--------|------|------|------|
| GET | `/switch/status` | `authenticate_user` | Viewer+ |
| GET | `/switch/tools` | `authenticate_user` | Viewer+ |
| POST | `/switch/tools/execute` | `require_role` | Author+ |
| POST | `/switch/rooms/{id}/command` | `require_role` | Author+ |
| GET | `/switch/rooms/{id}/history` | `authenticate_user` | Viewer+ |
| GET | `/switch/agents` | `authenticate_user` | Viewer+ |

---

### ✅ tenders.py *(fixed this audit)*
| Method | Path | Auth | Role |
|--------|------|------|------|
| POST | `/tenders` | `require_role` | Author+ |
| GET | `/tenders` | `authenticate_user` | Viewer+ |
| GET | `/tenders/{id}` | `authenticate_user` | Viewer+ |
| POST | `/tenders/{id}/analyse` | `require_role` | Author+ |
| GET | `/tenders/{id}/requirements` | `authenticate_user` | Viewer+ |

---

### ✅ workflow.py *(fixed this audit)*
| Method | Path | Auth | Role |
|--------|------|------|------|
| GET | `/tenders/{id}/workflow` | `authenticate_user` | Viewer+ |
| POST | `/tenders/{id}/workflow/step` | `require_role` | Reviewer+ |

---

## Known Remaining Risk

Resource-level ownership is not uniformly asserted. `GET /documents/{id}` authenticates the caller but does not verify that the document's `workspace_id` belongs to the caller's organisation. The service layer returns `None`/404 for missing records, which provides implicit isolation, but deliberate IDOR testing against cross-tenant resource IDs has not been systematically executed. This is tracked as NEW-08 in the technical debt register.
