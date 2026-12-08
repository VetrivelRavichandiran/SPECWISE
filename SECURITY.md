# Security Policy

## 🔒 Supported Versions

| Version | Supported |
|---------|-----------|
| 1.0.0 (current) | ✅ |

## 🛡️ Reporting a Vulnerability

We take the security of SPECWISE seriously. If you discover a security vulnerability, please follow these steps:

### Private Disclosure

1. **Do NOT** open a public issue for security vulnerabilities
2. **Email** the maintainer directly at: `vetrivelrp2005@gmail.com`
3. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if you have one)

### What to Expect

- **Acknowledgment:** Within 48 hours
- **Status update:** Within 5 business days
- **Resolution:** We will work to fix critical issues as soon as possible

## ✅ Security Practices

SPECWISE implements the following security measures:

- **Password hashing** with bcrypt
- **JWT authentication** with configurable token expiry
- **User-level data isolation** — users can only access their own data
- **File type and size validation** on uploads
- **Input validation** with Pydantic v2
- **CORS configuration** to restrict cross-origin requests
- **No secrets exposed** to the frontend
- **Parameterized queries** via SQLAlchemy ORM
- **Environment variable management** for sensitive configuration

## 🚫 Responsible Disclosure

- Give us reasonable time to fix the issue before public disclosure
- Do not access or modify data that does not belong to you
- Do not disrupt the service
- Keep communications confidential until the issue is resolved

---

Thank you for helping keep SPECWISE and its users safe! 🛡️
