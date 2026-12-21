# Security guidance

This Open Research Release has no supported production deployment. Use synthetic records only. The host must authenticate requests and preserve an authoritative current head. A successful native verdict does not protect a rolled-back database. Read the [recovery model](applications/forgetproof/AUTHORITY.md) before testing.

This release includes no guaranteed response time, remediation deadline or ongoing support. You are responsible for assessing risk in your environment. See [the license](LICENSE), sections 7–9.

This repository has no issue tracker or support queue. If you suspect a vulnerability, stop using the affected artifacts. Preserve the revision, toolchain identity and smallest synthetic example locally. Use an established private channel with the operator of any affected deployment. Never post secrets, journals, real records or exploit details publicly. Reconcile uncertain effects before retrying.
