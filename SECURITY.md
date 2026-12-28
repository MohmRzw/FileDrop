# Reporting a security concern

Contact [the maintainer privately](https://t.me/mohmrzw) with the version, expected behavior, observations and sanitized logs. Omit passwords, cookies, live links, IP addresses, QR codes, OTP seeds and uploaded content. Do not use public issues for confidential details.

## Operator checklist

- Use the latest stable release. New installations starting with 1.0.14 require separate passwords. Existing sites keep their mode. Review Admin → Settings → Upload access and enable TOTP.
- Keep port 80 available for ACME and expose only the selected HTTPS port and required administration services. Check Docker firewall rules and the renewal timer. Retain the single Gunicorn worker for local session state.
- Use unique credentials. Stop recording before revealing generated values. Protect SQLite, TLS keys, snapshots and restore folders. Store encrypted off-host copies and test restores separately.
- A download link grants access unless an additional file password is set. The counter advances when the response begins. Revoking upload access does not revoke existing links.
- Files are treated as downloads. There is no antivirus scan or built-in encryption at rest. The extension filter is a convenience. Monitor traffic, disk and backup growth. Use rate limits at your trusted edge when allowing public access.
- The application container is limited to one CPU, 768 MiB RAM, 128 tasks and 64 MiB tmpfs in version 1.0.15. Validate against your host and workload before deployment.
- Re-running the installer on an existing deployment can open its management menu. It is not an automatic upgrade.
