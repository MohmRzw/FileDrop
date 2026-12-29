<p align="center"><img src="screens/cover.svg" width="100%" alt="FileDrop · اشتراک موقت فایل"></p>

<p align="center">
  <a href="README-fa.md"><strong>راهنمای فارسی</strong></a>　·　<a href="README.md">English</a>　·　<a href="https://github.com/MohmRzw/FileDrop/releases/tag/v1.1.0">v1.1.0</a>　·　<a href="SECURITY.md">Security</a>
</p>

<p align="center"><strong>Share a file from your own server with a temporary direct link.</strong><br>
English and Persian · Adaptive upload limits · 1 hour to 7 days</p>

<p align="center"><a href="#install">Install</a>　/　<a href="#first-transfer">First transfer</a>　/　<a href="#manage">Manage</a>　/　<a href="#local-demo">Local demo</a></p>

<p align="center">
  <a href="https://github.com/MohmRzw/FileDrop/actions/workflows/check.yml"><img alt="Tests" src="https://github.com/MohmRzw/FileDrop/actions/workflows/check.yml/badge.svg?branch=main"></a>
  <a href="Dockerfile"><img alt="Docker" src="https://img.shields.io/badge/Docker-2563EB?logo=docker&amp;logoColor=white"></a>
  <a href="LICENSE"><img alt="Community License" src="https://img.shields.io/badge/License-Community-4338CA"></a>
</p>

<table>
  <tr>
    <th width="50%" align="center">Upload</th>
    <th width="50%" align="center">One-time link</th>
  </tr>
  <tr>
    <td width="50%"><a href="screens/send.png"><img width="100%" src="screens/send.png" alt="Upload"></a></td>
    <td width="50%"><a href="screens/link.png"><img width="100%" src="screens/link.png" alt="One-time link"></a></td>
  </tr>
  <tr>
    <th width="50%" align="center">Dashboard</th>
    <th width="50%" align="center">File manager</th>
  </tr>
  <tr>
    <td width="50%"><a href="screens/dash.png"><img width="100%" src="screens/dash.png" alt="Dashboard"></a></td>
    <td width="50%"><a href="screens/files.png"><img width="100%" src="screens/files.png" alt="File manager"></a></td>
  </tr>
</table>

[Mobile](screens/upload390.png) · [Dark mode](screens/dark.png) · [Changelog](CHANGELOG.md)

## Install

Use Linux with systemd, Bash and curl in an interactive SSH terminal. On Debian and Ubuntu, confirm the prompt to install missing prerequisites via APT (including docker.io if needed). Docker can change firewall rules. On other distributions provide Docker Engine, Python 3, tar, ss and flock yourself. Choose a public IPv4 address or point a domain at the server.

> [!IMPORTANT]
> Keep TCP **80** free and reachable from the internet for certificate issuance and renewal, even with a custom HTTPS port. If a web server already uses port 80, use a separate host. Docker publishes the selected HTTPS port on all interfaces.

> **Administrator access**
> Setup needs `root` to configure Docker, HTTPS and the certificate renewal timer. Review the [bootstrap script](get.sh) and [installer](https://github.com/MohmRzw/FileDrop/blob/v1.1.0/install.sh) before running them.

```bash
curl -fsSL https://raw.githubusercontent.com/MohmRzw/FileDrop/main/get.sh | bash
```

New installations use the latest stable release. Running the command again opens the management menu or resumes a supported incomplete setup. **It does not upgrade an existing installation.**

Run the command as root or as a user with sudo access. The script requests elevated privileges after verifying the installer.

1. Set different passwords for administration and uploads. At each prompt, press Enter to generate a random 12-character password or type and confirm at least 12 characters. Pause screen recording before revealing generated passwords.
2. Enter the public IPv4 address or lowercase domain and a free HTTPS port (default **443**).
3. Open the HTTPS address printed by the installer. Include the port if you changed it.

## Security checklist

Uploads require a password on fresh installs. Existing installations keep their access settings. Check **Admin → Settings → Upload access**. Enabling public uploads requires confirmation. The dashboard displays a reminder while anyone with the address can use your storage and bandwidth.

Enable two-step verification for the administrator. Review firewall rules, monitor disk space and certificate renewal, and test restores separately. Protect download links and backups. FileDrop does not scan files for malware. See [SECURITY.md](SECURITY.md).


## First transfer

| Where | What to do |
| --- | --- |
| `/` | If required, sign in with the upload password. Choose a file and set its lifetime. |
| Direct link | Copy the link and try it in a private window. Anyone with the link can download while it is active. |
| `/admin` | Check the download count, pause the link and try it again. |

Expired files are cleaned up every 30 seconds. Share the upload password only with trusted people. New installations use available storage with a system reserve. Files are not scanned for malware.

<details>
<summary><strong>How do I send a one-time link?</strong></summary>

Open access settings and set the download limit to 1. If you set a file password, send it separately. The next request after the first download returns HTTP 404. Test with a sample file so you don’t use up the recipient’s download.

</details>

## Manage

```bash
sudo filedrop
```

Type the number and press Enter. 0 returns to the menu or exits from the main screen. Choose 1 for your IP, domain and port, or 2 to reset both passwords. Enter generates 12 random characters per password.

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

FileDrop does not support resumable uploads, per-user accounts, automated upgrades and rollback. Do not enable anonymous uploads on an internet-facing instance without independent traffic and storage controls.

</details>

## License

FileDrop is source-available under the [FileDrop Community License v1.0](LICENSE).
Personal noncommercial hosting, customization, GitHub forks and pull requests are permitted. Keep creator credits and notices. Independent redistribution, renamed releases, sales and commercial hosting require [prior written permission](https://t.me/mohmrzw).

[v1.0.0](https://github.com/MohmRzw/FileDrop/blob/v1.0.0/LICENSE) remains MIT-licensed. The new terms cannot restrict reuse of that earlier code under MIT. Third-party licenses remain in effect.

---

**[MohmRzw](https://github.com/MohmRzw)**　·　[YouTube](https://www.youtube.com/@Mohmrzw)　·　[Telegram](https://t.me/mohmrzw)　·　[Instagram](https://instagram.com/mohmrzw)

## FileDrop 1.1.0

Tested on AMD64 and ARM64 with Ubuntu 22.04, 24.04 and 26.04, and Debian 12 and 13. The installer uses Docker and systemd.

Under **Settings → Uploads and transfers**, choose all available storage, a fixed quota in GiB or a percentage of the data volume. The per-file limit is independent. New installs use all available capacity after subtracting unfinished uploads and the system reserve. Existing limits are preserved. Automatic reserve targets 2% up to 2 GiB. Both modes enforce a minimum of 5% capped at 512 MiB with an 8 MiB floor. Other processes can still consume disk space.

English and Persian are selected from the browser language by default. Admins can choose a site default. Separate language buttons remember your choice for the dashboard and public site. After editing Persian labels or scripts, update english.json and run python translate.py before rebuilding checksums.

HTTPS supports chunk verification, pause between chunks and resuming after selecting the same file in the same browser profile. Resume retains the original sharing policy. For unlocked files, sequential HTTP ranges in the same browser can continue for ten minutes per chunk without using another download. Independent requests count separately. Keep chunk size below every proxy request limit. If you disable chunks, an entire file must fit one request.

The admin version indicator checks stable GitHub releases. Installation via the optional host worker requires an independently trusted RSA public key, a signed release bundle and password confirmation plus TOTP when enabled. The installer includes a public verification key. Never put the private signing key on a server. Console options 13?17 manage releases. Backups need additional disk space. Rollback restores an earlier data snapshot.

### Direct text
Turn on direct viewing for a typed note or a UTF-8 .txt file up to 2 MiB. The link returns plain text. Password, expiry and access limits still apply. Use the separate download link for an attachment. Link previews may consume a one-time view.

After setup, the update worker checks in on a one-minute timer. If the dashboard shows it as unavailable, wait for the first check and refresh.

### Upgrade from 1.0.15

Back up /opt/filedrop and finish active transfers. Run the standard installer again, choose 1 and confirm with `UPGRADE`. For a manual upgrade, follow the steps below.
Use a trusted copy of the new source. Verify release.pub independently and save a separate backup of /opt/filedrop first. Download release.json, release.json.sig and filedrop.tar.gz from the official stable release into one folder. Wait for transfers to finish. Run sudo bash upgrade-local.sh /absolute/path/to/bundle in the reviewed source directory. Confirm UPGRADE. Check the HTTPS page and the update timer before allowing new uploads. Option 16 restores an earlier snapshot and archives newer data. Do not run the upgrade script against an unsigned preview.


## Server console and transfer controls

Use filedrop status, filedrop version, filedrop check-update, filedrop update, filedrop versions, filedrop install-version v1.1.0, filedrop update-history or filedrop rollback. Options 13–17 use the same worker as the dashboard. Version selection lists recent stable releases. A listed tag does not guarantee signed assets. Select a newer patch in the same series. Going back requires a local snapshot. Restoring archives later data separately. Back up before switching. Use the stable installer again on 1.0.15 and select 1.

In Settings, adjust file size on a logarithmic scale or enter a precise binary value. The live chart estimates logical disk allocation. Eco, Balanced and Performance set chunk size, parallelism, simultaneous uploads and retry count. Confirm changes using Save.
