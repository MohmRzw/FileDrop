# FileDrop
Persian self-hosted temporary file sharing · 1.0.1

[راهنمای فارسی](README-fa.md) · [Security](SECURITY.md) · [Creator](https://github.com/MohmRzw)

![Upload](screens/upload1366.png)
![Dashboard with sample data](screens/dash1366.png)

## Preview
Use Python 3.12. Install dependencies with `python -m pip install -r requirements.txt` and run `python demo.py`. Open http://127.0.0.1:5179/admin with Preview-2026! on a trusted local machine only. Demo data is temporary. Never expose this server.

## Installation
After publishing this tree to MohmRzw/FileDrop main, review install.sh before running as root.

```bash
curl -fsSL https://raw.githubusercontent.com/MohmRzw/FileDrop/v1.0.1/install.sh | sudo bash
```

Requires systemd Linux, Docker Engine, bash, Python 3, curl, tar, ss and flock. No distributions have yet been validated end to end. Public IPv4 or DNS pointing to this server and free reachable TCP 80 are required for issuance and renewal. Choose a free HTTPS port. Docker publishes this port on all interfaces. No existing reverse proxy is modified. Use sudo filedrop for management. Option 9 takes an offline data snapshot including credentials and uploads, not certificates. Option 10 restores it. Keep separate protected off-host copies.

## Architecture
Single Gunicorn worker with threads, Flask and SQLite on a persistent local volume. Do not run multiple replicas. TLS terminates in Gunicorn. Systemd checks Certbot every six hours. Check journalctl -u filedrop-renew.service for failures. Restart interrupts transfers and logs users out.

## Testing
Install Playwright and Chrome on Windows or Chromium via Playwright on Linux. Run python test_flow.py. With demo.py running, preview_test.py captures desktop and mobile screens in Chrome. Only run against the local demo.

This preview lacks resumable uploads, per-user accounts, automated upgrades and rollback. Do not enable anonymous uploads on an internet-facing instance without independent traffic and storage controls.

## License

FileDrop is source-available under the [FileDrop Community License v1.0](LICENSE).
Personal noncommercial hosting, customization, GitHub forks and pull requests are permitted. Keep creator credits and notices. Independent redistribution, renamed releases, sales and commercial hosting require [prior written permission](https://t.me/mohmrzw).

[v1.0.0](https://github.com/MohmRzw/FileDrop/blob/v1.0.0/LICENSE) remains MIT-licensed. The new terms cannot restrict reuse of that earlier code under MIT. Third-party licenses remain in effect.
