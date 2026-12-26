<p align="center"><img src="screens/cover.svg" width="100%" alt="FileDrop · اشتراک موقت فایل"></p>

<p align="center">
  <a href="README-fa.md"><strong>راهنمای فارسی</strong></a>　·　<a href="README.md">English</a>　·　<a href="https://github.com/MohmRzw/FileDrop/releases/tag/v1.0.1">v1.0.1</a>　·　<a href="SECURITY.md">Security</a>
</p>

<p align="center"><strong>Share a file from your own server with a temporary direct link.</strong><br>
Persian RTL interface · 512 MB per file · 1 hour to 7 days</p>

<p align="center"><a href="#install">Install</a>　/　<a href="#first-transfer">First transfer</a>　/　<a href="#manage">Manage</a>　/　<a href="#local-demo">Local demo</a></p>

<p align="center">
  <a href="screens/upload1366.png"><img width="49%" src="screens/upload1366.png" alt="Upload · ارسال فایل"></a>
  <a href="screens/dash1366.png"><img width="49%" src="screens/dash1366.png" alt="Dashboard · داشبورد با داده آزمایشی"></a>
</p>

[Mobile upload](screens/upload390.png) · [File manager](screens/files1366.png) · [Dark mode](screens/dark.png)

## Install

Use a Linux host with systemd, a running Docker Engine, Bash, Python 3, curl, tar, ss and flock. Choose a public IPv4 address or point a domain at the server.

> [!IMPORTANT]
> Keep TCP **80** free and reachable from the internet for certificate issuance and renewal, even with a custom HTTPS port. If a web server already uses port 80, use a separate host. Docker publishes the selected HTTPS port on all interfaces.

Review the [installer](install.sh) before running it as root. Test on a staging VPS first. No Linux distribution has been validated end to end.

```bash
curl -fsSL https://raw.githubusercontent.com/MohmRzw/FileDrop/v1.0.1/install.sh | sudo bash
```

1. Set separate admin and upload passwords of at least 12 characters each.
2. Enter the public IPv4 address or lowercase domain and a free HTTPS port (default **443**).
3. Open the HTTPS address printed by the installer. Include the port if you changed it.

## First transfer

| Where | What to do |
| --- | --- |
| `/` | Sign in with the upload password, choose a file and set its lifetime. |
| Direct link | Copy the link and try it in a private window. Anyone with the link can download while it is active. |
| `/admin` | Check the download count, pause the link and try it again. |

Expired files are cleaned up every 30 seconds. Share the upload password only with trusted people. There is no global storage quota or malware scanner.

## Manage

```bash
sudo filedrop
```

| Menu | Action |
| --- | --- |
| 1 · 2 | Change IP, domain or port, or reset passwords. Copy links again after changing hosts. |
| 3 · 5 · 8 | Check status, TLS renewal or logs. |
| 9 · 10 | Take an offline snapshot or restore one. Snapshots contain uploads and credentials. Back up certificates separately. |

<details>
<summary><strong>Storage, renewal and troubleshooting</strong></summary>

Keep protected off-host backups of `/opt/filedrop/data`, `/opt/filedrop/acme` and `/opt/filedrop/tls` with the container stopped. If initial issuance fails, check DNS and TCP 80, then retry with option 1.

Single Gunicorn worker with threads, Flask and SQLite on a persistent local volume. Do not run multiple replicas. TLS terminates in Gunicorn. Systemd checks Certbot every six hours. Check journalctl -u filedrop-renew.service for failures. Restart interrupts transfers and logs users out.

</details>

## Local demo

From a checkout with Python 3.12 in a virtual environment, run the following on a trusted machine.

```bash
python -m pip install -r requirements.txt
python demo.py
```

Open [the local dashboard](http://127.0.0.1:5179/admin) with `Preview-2026!`. Data is temporary. Never expose the demo to the internet.

<details>
<summary>Browser tests and limitations</summary>

Install Playwright and Chrome on Windows or Chromium via Playwright on Linux. Run python test_flow.py. With demo.py running, preview_test.py captures desktop and mobile screens in Chrome. Only run against the local demo.

This preview lacks resumable uploads, per-user accounts, automated upgrades and rollback. Do not enable anonymous uploads on an internet-facing instance without independent traffic and storage controls.

</details>

## License

FileDrop is source-available under the [FileDrop Community License v1.0](LICENSE).
Personal noncommercial hosting, customization, GitHub forks and pull requests are permitted. Keep creator credits and notices. Independent redistribution, renamed releases, sales and commercial hosting require [prior written permission](https://t.me/mohmrzw).

[v1.0.0](https://github.com/MohmRzw/FileDrop/blob/v1.0.0/LICENSE) remains MIT-licensed. The new terms cannot restrict reuse of that earlier code under MIT. Third-party licenses remain in effect.

---

**[MohmRzw](https://github.com/MohmRzw)**　·　[YouTube](https://www.youtube.com/@Mohmrzw)　·　[Telegram](https://t.me/mohmrzw)　·　[Instagram](https://instagram.com/mohmrzw)
