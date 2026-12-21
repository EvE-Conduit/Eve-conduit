# Installing EvE Conduit on Linux (without Docker)

This guide is for anyone with a Linux server (usually a rented "VPS" or "cloud server") who wants EvE
Conduit installed directly on it, without Docker. An install script does the work; you copy and paste a
handful of commands. At the end you have your own EvE Conduit website at an address like
`https://auth.yourcorp.com`, with a padlock (HTTPS), and you are its administrator.

> **Which guide is right for me?**
> - You own a **Windows PC or Windows server** and want to run it there → [the Windows guide](install-windows.md).
> - You rent a **Linux server** and are unsure → [the Docker guide](install-docker.md).
> - You run **Linux and don't want Docker** → **this guide**.

**How long it takes:** about 40 minutes, of which the install script itself takes 5 to 15.

---

## Before you start

Tick off each line before Step 1.

- [ ] **A Linux server** with at least **2 CPU cores, 4 GB memory (RAM) and 20 GB disk**, running one of:
      **Ubuntu 22.04 or 24.04**, **Debian 12 or 13**, or **Rocky Linux, AlmaLinux, RHEL or CentOS Stream 9 or 10**.
      If your provider asks which system to install, choose **Ubuntu 24.04**. Use a fresh server: the script
      installs system packages and replaces the web server's default site. For a large alliance see
      [Sizing](#sizing-for-larger-installs).
- [ ] **The server's public IP address and its login.** The provider's control panel shows the IP address
      (four numbers with dots, like `203.0.113.7`) and the user name (usually `root` or `ubuntu`) and password
      or SSH key.
- [ ] **A domain name** you can change settings for, for example `yourcorp.com`. EvE Conduit will live on a
      "subdomain" of it such as `auth.yourcorp.com`. Don't have one? Buy one from a registrar (Cloudflare,
      Namecheap, Porkbun, Gandi; about 10 EUR/USD a year). You only need the domain, no hosting or extras.
      No domain at all? See [Using an IP address instead of a domain](#using-an-ip-address-instead-of-a-domain).
- [ ] **Ports 80 and 443 open.** Most providers have a firewall in their control panel (sometimes called a
      "security group"). If yours does, allow incoming **TCP 80** and **TCP 443** there (and keep **TCP 22**
      open, which is how you connect).
- [ ] **An EVE Online account.** You sign in to CCP's developer site with it in Step 6, and to your new site
      at the end.
- [ ] **Your email address.** It goes to Let's Encrypt (which issues the free certificate and warns you before
      it expires) and to CCP as your site's contact.
- [ ] **A text file to keep notes in** (Notepad is fine).
- [ ] **About 40 minutes.**

### How to use this guide

- Grey boxes are commands. Copy the whole box, paste it into the terminal, then press **Enter**.
  - Pasting in **Windows PowerShell or Windows Terminal**: right-click inside the window (or press **Ctrl+V**).
  - Pasting in a **Mac Terminal**: **Cmd+V**. In a **Linux terminal**: **Ctrl+Shift+V** or right-click → **Paste**.
- Words in **CAPITALS** such as `auth.YOURDOMAIN.com` or `YOUR-SERVER-IP` are placeholders. Replace them with
  your own value before pressing Enter. The guide says so above every box that has one.
- After each step there is a **You should see** line. If you see something else, look at the
  **If you see … instead** line, or at [Troubleshooting](#troubleshooting).

---

## Step 1: Connect to your server

You control the server by typing commands into it from your own computer. This is called **SSH**.

1. Open a terminal on your own computer:
   - **Windows 10 or 11:** click **Start**, type `PowerShell`, and click **Windows PowerShell**.
   - **Mac:** press **Cmd+Space**, type `Terminal`, press **Enter**.
2. Type this, with your server's IP address in place of the capitals, then press **Enter**. Change `root` to
   the user name your provider gave you if it is different (for example `ubuntu` or `rocky`).

   ```bash
   ssh root@YOUR-SERVER-IP
   ```

3. The first time, it asks *"Are you sure you want to continue connecting (yes/no/[fingerprint])?"*.
   Type `yes` and press **Enter**.
4. If it asks for a **password**, type it (or paste it with a right-click) and press **Enter**. **Nothing
   appears while you type, not even stars.** That is normal; just type it and press Enter.

**You should see** a line ending in `#` or `$`, such as `root@myserver:~#`. You are now typing on the server.

**If you see** `Connection timed out`: the IP address is wrong, or the provider's firewall blocks port 22.
`Permission denied`: the user name or password is wrong. Check both in the provider's control panel.

## Step 2: Become the administrator on the server

Every command in this guide needs full rights (on Linux the full-rights user is called **root**).

- If the line from Step 1 ends with **`#`**, you are already root. Skip to Step 3.
- If it ends with **`$`**, paste this and press **Enter** (type your password again if asked):

  ```bash
  sudo -i
  ```

**You should see** the line now end with `#`.

## Step 3: Point your domain at the server

The internet finds websites through **DNS**, a public address book that turns a name like
`auth.yourcorp.com` into your server's IP address. You add one line to that address book, called an
**A record**.

1. Log in to the website where you bought your domain (or where its DNS is managed).
2. Open the DNS settings of your domain. The menu is usually called **DNS**, **DNS settings**, **Manage DNS**,
   **Zone editor** or **Advanced DNS**.
3. Add a new record with these values:

   | Field | What to enter |
   |---|---|
   | **Type** | `A` |
   | **Name** (or Host) | `auth` (only the first part; some sites want the full `auth.yourcorp.com`) |
   | **Value** (or Points to, IPv4 address, Content) | your server's IP address, for example `203.0.113.7` |
   | **TTL** | leave as it is (`Auto` or `3600`) |

4. Click **Save**.

**Worked example, Cloudflare:** click your domain → **DNS** → **Records** → **Add record**. **Type** `A`,
**Name** `auth`, **IPv4 address** your server's IP. Click the orange cloud next to **Proxy status** so it
turns **grey** and says **DNS only** (the orange "Proxied" setting breaks the certificate). Click **Save**.

Two things **not** to add: an `AAAA` record (that is for IPv6 and makes the certificate fail if IPv6 isn't
set up), or a `CNAME` for the same name. One A record is all you need.

From here on, `auth.YOURDOMAIN.com` in this guide means the full name you just created, for example
`auth.yourcorp.com`. Write it in your notes.

**You should see** the new A record in the list.
(More detail, including home connections whose IP address changes, is in [dns.md](dns.md). Optional reading.)

## Step 4: Check that the name works

DNS changes take from a minute to an hour to spread. Check from the server. Replace `auth.YOURDOMAIN.com`
with your name, then paste:

```bash
getent hosts auth.YOURDOMAIN.com
```

**You should see** your server's IP address followed by the name, for example
`203.0.113.7     auth.yourcorp.com`.

**If you see** nothing: wait five minutes and run it again. Still nothing after an hour? Open the record
again and check the name: a site that wanted only `auth` may now hold `auth.yourcorp.com.yourcorp.com`.
**If you see** a different IP address: fix the Value of the record. Don't continue until this shows your
server's IP; the HTTPS certificate can't be issued before that.

## Step 5: Open the server's own firewall (Ubuntu and Debian)

Besides the provider's firewall, Ubuntu can have its own, called `ufw`. Check it:

```bash
ufw status
```

- **`Status: inactive`** or **`command not found`**: nothing to do. Go to Step 6.
- **`Status: active`**: allow web traffic with these two commands, one at a time:

  ```bash
  ufw allow 80/tcp
  ```

  ```bash
  ufw allow 443/tcp
  ```

**You should see** `Rule added` (and `Rule added (v6)`) after each.

On Rocky, AlmaLinux, RHEL and CentOS the install script opens the firewall (`firewalld`) by itself.

## Step 6: Register your site with EVE Online

EvE Conduit signs people in with their EVE accounts through CCP's official login. For that, each site
registers itself once with CCP and gets two keys: a **Client ID** and a **Secret Key**. Do this in a web
browser on your own computer. (The wording on CCP's site may differ slightly from what is written here.)

1. Open <https://developers.eveonline.com/applications> and sign in with your EVE account.
2. Click **Create new application**.
3. **Name** and **Description**: anything, for example your corporation's name. Members see the name when
   they sign in.
4. **Connection type**: choose **Authentication & API Access**.
5. **Permissions (scopes)**: **select every scope** in the list. EvE Conduit asks members for all of them at
   sign-in so that no feature has to ask again later. A missing scope makes the EVE login fail with
   `invalid_scope`.
6. **Callback URL**: type exactly this, with your own name in place of the capitals, and no `/` at the end:

   ```text
   https://auth.YOURDOMAIN.com/sso/callback
   ```

7. Click the button to create the application. Then open the application and copy its **Client ID** and
   **Secret Key** into your notes.

**You should see** your application in the list, with a Client ID (a long string of letters and digits).

> **Keep the Secret Key secret.** Anyone who has it can pretend to be your site. Never share it, post it in
> Discord or put it in a screenshot. You will paste it into your own site at the end, and nowhere else.

## Step 7: Download EvE Conduit

1. In your browser, open <https://github.com/EvE-Conduit/Eve-conduit/releases>. The newest release is at the
   top. Note its number, for example `0.5.58` (shown as `v0.5.58`; you need it without the `v`).
2. Back in the terminal, tell the server which version to fetch. Replace `NEWEST-VERSION` with that number
   (for example `V=0.5.58`), then paste:

   ```bash
   V=NEWEST-VERSION
   ```

3. Download it:

   ```bash
   cd ~ && curl -LO https://github.com/EvE-Conduit/Eve-conduit/releases/download/v$V/eve-conduit-$V.tar.gz
   ```

4. Unpack it and go into the unpacked folder:

   ```bash
   tar -xzf eve-conduit-$V.tar.gz && cd eve-conduit-$V
   ```

**You should see** a short download progress table, then the `#` line again with `eve-conduit-0.5.58` (your
number) in it.

**If you see** `gzip: stdin: not in gzip format`: the version number was wrong, so the download was an error
page. Check the number on the releases page and repeat from item 2.

(Use the file named `eve-conduit-X.Y.Z.tar.gz`. The `-windows.zip` and `.exe` files are for Windows.)

## Step 8: Run the installer

The installer sets up everything: the database, the web server, the HTTPS certificate and EvE Conduit
itself. Replace `auth.YOURDOMAIN.com` with your name and `YOUR-EMAIL@ADDRESS` with your real email address,
then paste:

```bash
./deploy/baremetal/install.sh --domain auth.YOURDOMAIN.com --email YOUR-EMAIL@ADDRESS
```

It shows what it is about to do and asks **"Continue? [y/N]"**. Type `y` and press **Enter**.

Now it installs. **This takes 5 to 15 minutes.** A lot of text scrolls by, in sections that start with `==>`
(`Installing system packages`, `Setting up Python`, `Setting up postgres`, `Configuring nginx`,
`Requesting a Let's Encrypt certificate`). Don't close the window. Wait until you see:

```text
==> EvE Conduit 0.5.58 is installed
  EvE Conduit first-run setup code: ab12cd34ef56...
```

followed by **Next steps**. A line saying **No EVE application yet; EVE login is off** is expected: you connect
the EVE application on the website at the end.

**If you see** `certbot failed (is DNS for … pointing here and port 80 open?)` near the end: everything else
is installed; only the certificate is missing. Check [Step 4](#step-4-check-that-the-name-works) and the
firewalls (provider's and Step 5), then run the command it prints:
`certbot --nginx -d auth.YOURDOMAIN.com`.
**If you see** `EvE Conduit is already installed`: an earlier attempt got far enough. See
[Troubleshooting](#troubleshooting).
**If you see** `unsupported distribution`: the server runs a system this script doesn't support. Reinstall it
with Ubuntu 24.04, or use the Docker guide.

## Step 9: Write down the setup code

The **setup code** is a one-time password that proves you are the one running this server. Whoever enters
it first becomes the administrator of the site, so keep it to yourself.

Copy the code into your notes: select it with the mouse and press **Ctrl+C** (Mac: **Cmd+C**), or simply type
it over. Copy only the code, not the words around it.

Lost it? This shows it again (until someone has become administrator with it):

```bash
conduit setup-code
```

**You should see** a box with `EvE Conduit first-run setup code: ab12cd34…`.

You are done with the terminal for now. You can type `exit` (twice if you used `sudo -i`) to disconnect.

---

## First sign-in and the first things to set up

Do this in a web browser on your own computer.

1. **Open your site.** Type `https://auth.YOURDOMAIN.com` into the address bar.
   **You should see** the EvE Conduit sign-in page with a padlock next to the address, and a yellow box
   **"EVE login isn't configured yet"**.
   **If you see** a certificate warning ("Your connection is not private"): the certificate wasn't issued. See
   the first row of [Troubleshooting](#troubleshooting).
2. In the yellow box, click **Open the setup guide**. A page **"Let's get your site ready"** opens on the step
   **Connect EVE Online login**.
3. Paste the **Client ID** and the **Secret Key** from Step 6 and the **Setup code** from Step 9 into the three
   boxes. Click **Connect EVE login**.
   **You should see** "EVE login connected" and the next step, **Sign in with your main character**.
   **If you see** "That setup code is not correct": copy it again (`conduit setup-code`), without spaces.
4. Click **Log in with EVE Online**. CCP's login page opens. Sign in, pick your **main character** and
   approve the list of permissions (it is long; that is expected).
   **You should see** your site again, and it makes you the administrator by itself.
5. **Make it yours:** type your site's name, pick a colour, click **Save and continue**.
6. **Choose your plugins:** switch on the extra features you want (you can add more later). Click
   **Finish setup**.

**It worked if** you now see your site's dashboard with your character's portrait, and the menu has an
**Administration** section (on a wide screen it sits on the right side of the page). Congratulations: your
EvE Conduit is running.

**The first things to set up**, all in the **Administration** menu:

- **States:** everybody who signs in starts as **Guest**. Create a state for your members (for example
  "Member", for your corporation or alliance) so they get the right access.
- **Groups:** groups for roles and teams, which members can join or which fill themselves by rules.
- **Plugins:** click **Browse** to see the official plugins (recruitment, SRP, fleets, Discord, timers and
  more). Tick the ones you want and install them. The server installs them within seconds, after taking a
  backup. New plugins appear **switched off**; switch them on in the same Plugins page.
- **Health:** shows whether everything is running. Right after the install EVE's game data (items, systems,
  skills) is imported in the background; that takes about a minute.
- **Settings → EVE application:** where the Client ID and Secret Key live from now on, if you ever need to
  change them.
- **Backups:** set up nightly backups now; see [Backups and restore](#backups-and-restore).

Then tell your members the address.

---

## Updating

Your site checks for new versions once a day. When there is one, **Administration → Updates** shows what
changed and an **Install** button. It asks before downloading and again before installing; nothing happens
until you click **Install**.

When you do, the server's updater starts within seconds. It checks the release's signature, makes a backup,
installs the new version next to the old one, updates the database, and restarts. If anything fails before
the switch, the running version is left untouched. The site is offline for about a minute.

**By hand instead:** download the new release as in [Step 7](#step-7-download-eve-conduit) (items 2 and 3),
then:

```bash
conduit upgrade eve-conduit-$V.tar.gz
```

If the new version misbehaves, `conduit rollback` switches back to the previous one. Database changes are not
undone; if the old version won't start, restore the backup taken during the upgrade (see below).

Releases are listed at <https://github.com/EvE-Conduit/Eve-conduit/releases>; what changed is in
[CHANGELOG.md](../CHANGELOG.md).

## Backups and restore

**Make a backup now.** Connect, become root (Steps 1 and 2), then:

```bash
conduit backup
```

**You should see** `Backup written to /var/backups/conduit/conduit-<date>-<time>.tar.gz (contains secrets; keep it safe)`.

The file holds the database, the settings file `conduit.env` (with the key that unlocks members' stored EVE
logins), the plugin lists and the version. It contains secrets: keep it readable by root only, and keep a
copy somewhere other than the server (your own PC, cloud storage).

**Every night, automatically:** paste this once. It makes a backup at 03:15 every night.

```bash
echo '15 3 * * * root /usr/local/bin/conduit backup >/dev/null 2>&1' > /etc/cron.d/conduit-backup
```

Backups also appear on the website under **Administration → Backups**, with **Back up now** and **Restore**.
(The website lists backups made by the nightly job within two minutes.)

**Restoring**, from **Administration → Backups**, or on the server with the file's name:

```bash
conduit restore conduit-DATE-TIME.tar.gz
```

What happens:

1. The backup is checked first. One made by a newer EvE Conduit is refused (update to that version first).
2. The current database is backed up (`conduit-<date>-before-restore.tar.gz`) and the services stop.
3. The database is replaced with the backup's (PostgreSQL in a single transaction), then brought up to the
   running version.
4. This server's `conduit.env` is kept. If the backup's EVE login keys differ, they are added to
   `CONDUIT_TOKEN_KEY_PREVIOUS` and the stored logins are re-encrypted with the current key.
5. The cache and queued background jobs are emptied, and the services start again.

If any step fails, the database is put back from the backup made in item 2. Everything since the backup was
made is lost, sign-ins included, so members may have to sign in again.

**On a new server:** install the same version (or newer), copy the backup into `/var/backups/conduit/` and run
`conduit restore <file>`. Don't copy the backup's `conduit.env` over the new one: it has the old server's
database password. The restore takes the EVE login keys it needs from the backup by itself.

## Troubleshooting

Commands below run on the server as root.

| What you see | What to do |
|---|---|
| The browser warns about the certificate, or HTTPS doesn't work | certbot failed. Check that `getent hosts auth.YOURDOMAIN.com` shows this server's IP and that port 80 is open (provider's firewall, [Step 5](#step-5-open-the-servers-own-firewall-ubuntu-and-debian)). Then run `certbot --nginx -d auth.YOURDOMAIN.com` (or `conduit ip-cert` for an IP address). On Cloudflare, the record must be **DNS only** (grey cloud). |
| The site isn't reachable from the internet at all | The server's firewall (`ufw status` or `firewall-cmd --list-all`), and the provider's firewall or security group. |
| Signing in seems to do nothing, or **Claim admin** fails | You opened the site with `http://` instead of `https://`; the browser then drops the login. The site shows a red warning in that case. Open the `https://` address; if the browser refuses it, the certificate isn't there yet (first row). |
| `502 Bad Gateway` | EvE Conduit isn't running. `conduit status`, then `conduit logs web` for the error (stop with **Ctrl+C**). On Rocky/Alma/RHEL, SELinux must let nginx connect: `setsebool -P httpd_can_network_connect 1`. |
| EVE login fails with `invalid_scope` | A scope is missing on your EVE application. Edit it at developers.eveonline.com and select every scope. |
| EVE login fails with a redirect or callback error | The Callback URL of the EVE application must be exactly `https://auth.YOURDOMAIN.com/sso/callback`, matching `CONDUIT_SITE_URL` in `/etc/conduit/conduit.env`. |
| `Bad Request (400)` | `CONDUIT_ALLOWED_HOSTS` in `/etc/conduit/conduit.env` doesn't contain the name in the address bar. Fix it with `nano /etc/conduit/conduit.env` (save: **Ctrl+O**, **Enter**, quit: **Ctrl+X**), then `conduit restart`. |
| "That setup code is not correct" | Copy the code again with `conduit setup-code`, without spaces. If it prints no code, someone has already become administrator with it. |
| "EvE Conduit is already installed" from the script | `/etc/conduit/conduit.env` exists from an earlier attempt. For a new version use `conduit upgrade <file>`; to start over, `conduit uninstall` (see [Uninstalling](#uninstalling)) and run the installer again. |
| `run as root` | You forgot [Step 2](#step-2-become-the-administrator-on-the-server). Run `sudo -i` first. |
| Updates approved on the website never install | `systemctl status conduit-update.path` should be active and `/etc/cron.d/conduit-update` should exist; `conduit setup-updater` recreates the first. `conduit apply-update` runs the updater by hand and shows errors. |
| The site is slow, or characters update late | **Administration → Health** shows the job queue, workers and EVE server errors. For big alliances, see [Sizing](#sizing-for-larger-installs). |

---

## Advanced

Everything below is optional.

### Everyday commands

All of these need root:

| Task | Command |
|---|---|
| Service status | `conduit status` (expect `conduit:web`, `conduit:worker` and `conduit:beat` as `RUNNING`) |
| Restart after editing the config | `conduit restart` (or `conduit restart web`) |
| Follow a log (stop with **Ctrl+C**) | `conduit logs web` (or `worker`, `beat`) |
| Run a management command | `conduit manage <command>` |
| Show the setup code again (until someone has become admin) | `conduit setup-code` |
| Back up the database and config | `conduit backup` |
| Put a backup's database back | `conduit restore <file>` |
| Install a plugin from the server | `conduit plugin install <package>` |
| List installed plugins | `conduit plugin list` |
| Upgrade to a new release by hand | `conduit upgrade eve-conduit-X.Y.Z.tar.gz` |
| Go back to the previous release | `conduit rollback` |
| Request or repair the IP address certificate | `conduit ip-cert` |
| Remove EvE Conduit | `conduit uninstall` |

Supervisor's own tool works too: `supervisorctl status conduit:*`.

### What gets installed, and where

| Piece | What is used |
|---|---|
| Application | Python 3.12 in a virtualenv at `/opt/conduit/venv`, served by gunicorn on `127.0.0.1:8000` |
| Database | PostgreSQL (recommended) or MariaDB |
| Cache and job queue | Redis (Valkey on RHEL 10, which speaks the same protocol) |
| Background jobs | a Celery worker and Celery beat (the scheduler) |
| Process manager | Supervisor, which starts the three services and restarts them if they crash |
| Web server and HTTPS | nginx, with a free Let's Encrypt certificate from certbot |
| Admin command | `conduit` in `/usr/local/bin` |
| Updates | approved on the website, installed by a root systemd unit (cron as backup) |

| Path | Contents |
|---|---|
| `/opt/conduit/releases/<version>` | unpacked releases; `/opt/conduit/app` is a link to the one running |
| `/opt/conduit/venv` | the Python virtualenv (owned by root, so the service can't change its own code) |
| `/etc/conduit/conduit.env` | configuration and secrets |
| `/etc/conduit/plugins.txt` | plugins installed from the server |
| `/var/www/conduit/web`, `/var/www/conduit/static` | the front end and static files, served by nginx |
| `/var/log/conduit` | `web.log`, `worker.log`, `beat.log`, `updater.log` (owned by root; the `conduit` group may read) |
| `/var/lib/conduit` | scheduler state and downloaded updates |
| `/var/backups/conduit` | backups made by `conduit backup` |

### Installer options

| Option | Meaning |
|---|---|
| `--domain NAME` | the site's domain, or the server's public IPv4 address (required) |
| `--email ADDRESS` | for Let's Encrypt and CCP's ESI contact (required) |
| `--db mariadb` | use MariaDB instead of PostgreSQL (the default is `--db postgres`) |
| `--esi-client-id ID --esi-secret KEY` | put the EVE application in the config file now |
| `--no-tls` | plain HTTP, no certificate (a test on a local network, or behind another proxy that does HTTPS) |
| `--yes` | don't ask for confirmation |

`./deploy/baremetal/install.sh --help` lists them. If you pass the EVE application here, or set
`ESI_CLIENT_ID` and `ESI_SECRET_KEY` in `/etc/conduit/conduit.env`, the file takes precedence: the website
skips **Connect EVE Online login**, you sign in first, and the step **Prove you run this server** asks for the
setup code (**Claim admin**). With `--no-tls` the callback URL starts with `http://`.

What the script does: installs the packages, creates the `conduit` system user, sets up Python 3.12, creates
the database with a random password, writes `/etc/conduit/conduit.env` with fresh secrets, installs EvE
Conduit, starts the services under Supervisor, sets up the updater, configures nginx (and on RHEL, SELinux and
firewalld) and asks Let's Encrypt for the certificate.

### Using an IP address instead of a domain

With no domain, pass the server's **public, fixed IPv4 address**: `--domain 203.0.113.7`. The site is then
`https://203.0.113.7` and the EVE callback URL `https://203.0.113.7/sso/callback`.

Two conditions: the address must never change (ask your provider for a static IP; the EVE login and the
certificate are tied to it), and port 80 must be reachable from the internet. Private addresses
(`192.168.x.x`, `10.x.x.x`, `172.16.x.x` to `172.31.x.x`) and connections behind carrier-grade NAT cannot get
a certificate; the installer refuses them unless you add `--no-tls`.

Let's Encrypt issues IP address certificates valid for six days, and only certbot 5.4 or newer can ask for
them (the distributions' certbot is older). So for an IP address the installer runs `conduit ip-cert` instead.
That installs a current certbot in `/opt/conduit/certbot`, keeps its files in `/etc/conduit/letsencrypt`, adds
HTTPS to the nginx site and renews from `/etc/cron.d/conduit-certbot` every four hours. If the request failed,
fix the cause (usually port 80 not reachable) and run `conduit ip-cert` again; that is always safe.

### MariaDB instead of PostgreSQL

Add `--db mariadb` to the installer. Backups then hold a MariaDB SQL dump. The script suggests running
`mariadb-secure-installation` afterwards to remove MariaDB's test users and databases.

### Plugins in more depth

- **From the website** (Administration → Plugins → Browse): the server's updater (the same one that installs
  updates) does the work within seconds, takes a backup first and puts things back if anything fails. Plugins
  from other git repositories can be installed there too once you set `CONDUIT_PLUGIN_URLS=true` in
  `conduit.env` (git must be installed). Leave that off unless everyone who may manage plugins on the website
  is trusted with the server itself: plugins are built as root, so a website administrator could then run any
  code as root.
- **From the server:** `conduit plugin install <package>`, where the package is a PyPI name, a git URL or a
  path. It is added to `/etc/conduit/plugins.txt` and installed.

Either way, the new plugin appears switched off under **Administration → Plugins**.

### How the updater works

The website runs as the `conduit` user and can't change the installed code. When an administrator clicks
**Install**, it leaves a request in `/var/lib/conduit/updates`. A root systemd path unit
(`conduit-update.path`) starts `conduit apply-update` within seconds; `/etc/cron.d/conduit-update` runs it every
two minutes as a backup. The updater trusts nothing in that folder, which the service user owns: it never
follows a symlink there, checks the release's signature again in a root-only folder, and refuses a version
older than the running one. Refused requests are noted in `/var/log/conduit/updater.log`.

### Sizing for larger installs

The defaults suit up to a few hundred members on a 4 GB server. For a large alliance (about 4000 members,
8 cores, 16 to 32 GB RAM):

- In `/etc/conduit/conduit.env`, set `WORKER_CONCURRENCY=100` (background jobs running at once; about 16 per
  1000 characters), then `conduit restart`.
- Raise PostgreSQL's stock settings (`/etc/postgresql/*/main/postgresql.conf` on Debian/Ubuntu,
  `/var/lib/pgsql/data/postgresql.conf` on RHEL), then `systemctl restart postgresql`:

```ini
max_connections = 200            # above WORKER_CONCURRENCY + 4, plus a few for web and beat
shared_buffers = 4GB             # a quarter of RAM
effective_cache_size = 12GB      # half to three quarters of RAM
work_mem = 16MB
maintenance_work_mem = 256MB
max_wal_size = 2GB
random_page_cost = 1.1           # SSD
autovacuum_naptime = 30s         # syncs rewrite the same tables all day: vacuum little and often
autovacuum_vacuum_scale_factor = 0.05
autovacuum_analyze_scale_factor = 0.02
autovacuum_vacuum_cost_limit = 1000
```

### Uninstalling

```bash
conduit uninstall
```

It asks what to remove:

1. **Everything, including the database and the configuration.** It first offers to save a final backup to a
   folder you choose outside the install, then asks you to type `DELETE`.
2. **The programs only.** It keeps `/etc/conduit` (settings and the key that decrypts members' stored EVE
   logins), the database and `/var/backups/conduit`.

It then stops and unregisters the Supervisor programs, removes the updater's systemd units and cron jobs and
the nginx site, drops the database and its database role (option 1), and deletes `/opt/conduit`,
`/var/www/conduit`, `/var/log/conduit`, `/var/lib/conduit` and the `conduit` command. It leaves the system
packages (nginx, PostgreSQL or MariaDB, Redis, Supervisor, certbot), Let's Encrypt certificates and firewall
rules in place, and never deletes a user account, not even the `conduit` service account.

For scripts: `conduit uninstall --mode all --backup-to /root/conduit-final --yes` (or `--mode keep-data`,
`--no-backup`). The same script is in every release as `deploy/baremetal/uninstall.sh`, for an install whose
`conduit` command is gone. To reinstall afterwards, unpack a release and run the installer again.

### Manual install

The installer's work by hand, for people who want to see exactly what happens or need to deviate from it.
Commands are for Ubuntu/Debian; RHEL-family differences are noted. Run everything as root. Replace
`auth.example.com` with your domain and `X.Y.Z` with the version throughout.

#### 1. Update the system

```bash
apt-get update && apt-get full-upgrade -y
```

RHEL family: `dnf upgrade -y && dnf install -y epel-release`

#### 2. Install packages

```bash
apt-get install -y curl ca-certificates build-essential pkg-config python3 python3-venv \
    nginx redis-server supervisor certbot python3-certbot-nginx cron
# PostgreSQL (recommended):
apt-get install -y postgresql postgresql-client
# ...or MariaDB:
apt-get install -y mariadb-server mariadb-client libmariadb-dev

systemctl enable --now redis-server
```

RHEL family:

```bash
dnf install -y curl gcc make pkgconf python3 nginx supervisor certbot python3-certbot-nginx \
    policycoreutils-python-utils cronie redis   # RHEL 10: valkey instead of redis
dnf install -y postgresql-server postgresql     # or: mariadb-server mariadb mariadb-connector-c-devel
systemctl enable --now redis                    # RHEL 10: valkey
```

#### 3. Create the service user and directories

```bash
useradd --system --home-dir /opt/conduit --shell /usr/sbin/nologin conduit
install -d -o root    -g conduit -m 0755 /opt/conduit /opt/conduit/releases
install -d -o root    -g conduit -m 0750 /etc/conduit
install -d -o root    -g conduit -m 0750 /var/log/conduit
install -d -o conduit -g conduit -m 0755 /var/www/conduit/static
install -d -o conduit -g conduit -m 0750 /var/lib/conduit /var/lib/conduit/updates
install -d -o root    -g root    -m 0755 /var/www/conduit /var/www/conduit/web /var/www/conduit/acme
```

#### 4. Unpack the release

Download `eve-conduit-X.Y.Z.tar.gz` from the [releases page](https://github.com/EvE-Conduit/Eve-conduit/releases), then:

```bash
tar -xzf eve-conduit-X.Y.Z.tar.gz -C /opt/conduit/releases
mv /opt/conduit/releases/eve-conduit-X.Y.Z /opt/conduit/releases/X.Y.Z
chown -R root:conduit /opt/conduit/releases/X.Y.Z
ln -sfn /opt/conduit/releases/X.Y.Z /opt/conduit/app
install -m 0755 /opt/conduit/app/deploy/baremetal/conduit /usr/local/bin/conduit
cp -a /opt/conduit/app/web/. /var/www/conduit/web/
```

#### 5. Python 3.12 and the virtualenv

EvE Conduit needs Python 3.12 or newer. Ubuntu 22.04 and Debian 12 ship older versions, so
[uv](https://docs.astral.sh/uv/) is used to get the same Python everywhere without adding package
repositories:

```bash
python3 -m venv /opt/conduit/tools
/opt/conduit/tools/bin/pip install --upgrade pip uv
UV_PYTHON_INSTALL_DIR=/opt/conduit/python /opt/conduit/tools/bin/uv python install 3.12
UV_PYTHON_INSTALL_DIR=/opt/conduit/python /opt/conduit/tools/bin/uv venv --seed --python 3.12 /opt/conduit/venv
```

The virtualenv stays owned by root on purpose: the service can run the code but not change it.

#### 6. Create the database

Choose a database password first (letters and digits, for example
`head -c 32 /dev/urandom | base64 | tr -dc A-Za-z0-9 | head -c 32`) and use it in place of
`CHOOSE-A-PASSWORD`.

**PostgreSQL:**

```bash
# RHEL family only: initialise, then allow password logins over TCP
postgresql-setup --initdb
sed -i -E 's/^(host\s+all\s+all\s+(127\.0\.0\.1\/32|::1\/128)\s+)ident/\1scram-sha-256/' /var/lib/pgsql/data/pg_hba.conf

systemctl enable --now postgresql
sudo -u postgres psql <<'SQL'
CREATE USER conduit WITH PASSWORD 'CHOOSE-A-PASSWORD';
CREATE DATABASE conduit OWNER conduit ENCODING 'UTF8';
SQL
```

**MariaDB:**

```bash
systemctl enable --now mariadb
mariadb -u root <<'SQL'
CREATE DATABASE conduit CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'conduit'@'localhost' IDENTIFIED BY 'CHOOSE-A-PASSWORD';
CREATE USER 'conduit'@'127.0.0.1' IDENTIFIED BY 'CHOOSE-A-PASSWORD';
GRANT ALL PRIVILEGES ON conduit.* TO 'conduit'@'localhost';
GRANT ALL PRIVILEGES ON conduit.* TO 'conduit'@'127.0.0.1';
FLUSH PRIVILEGES;
SQL
mariadb-secure-installation
```

#### 7. Configure EvE Conduit

```bash
cp /opt/conduit/app/deploy/baremetal/conduit.env.example /etc/conduit/conduit.env
chown root:conduit /etc/conduit/conduit.env && chmod 0640 /etc/conduit/conduit.env
nano /etc/conduit/conduit.env
```

Set:

| Setting | What to put there |
|---|---|
| `CONDUIT_SECRET_KEY` | a long random string: `head -c 64 /dev/urandom \| base64 \| tr -dc A-Za-z0-9 \| head -c 60` |
| `CONDUIT_TOKEN_KEY` | the key that encrypts members' stored EVE logins: `openssl rand -base64 32 \| tr '+/' '-_'` |
| `CONDUIT_SITE_URL` | `https://auth.example.com` |
| `CONDUIT_ALLOWED_HOSTS` | `auth.example.com` |
| `DATABASE_URL` | `postgres://conduit:CHOOSE-A-PASSWORD@127.0.0.1:5432/conduit` or `mysql://conduit:CHOOSE-A-PASSWORD@127.0.0.1:3306/conduit` |
| `CONDUIT_INSTALL_KIND` | `baremetal` (tells the website this install can update itself) |
| `CONDUIT_UPDATES_DIR` | `/var/lib/conduit/updates` |
| `ESI_USER_AGENT_CONTACT` | your email address (CCP asks every ESI application to identify its operator) |
| `ESI_CLIENT_ID`, `ESI_SECRET_KEY` | leave empty: the setup wizard on the website asks for them. Fill them in only to keep them in the file |

Then list the plugins that ship with the release so they get installed:

```bash
grep -v '^\s*#' /opt/conduit/app/requirements-plugins.txt | sed '/^\s*$/d' > /etc/conduit/plugins.txt
chown root:conduit /etc/conduit/plugins.txt
```

#### 8. Install the application and prepare the database

```bash
cd /opt/conduit/app
/opt/conduit/venv/bin/pip install ./backend            # MariaDB: ./backend[mysql]
/opt/conduit/venv/bin/python -I -m conduit.plugins.installer constraints > /opt/conduit/venv/pip-constraints.txt
/opt/conduit/venv/bin/pip install -c /opt/conduit/venv/pip-constraints.txt -r /etc/conduit/plugins.txt

conduit manage migrate
conduit manage collectstatic --noinput
conduit manage conduit_init      # creates defaults and prints the first-run setup code
```

The constraints file pins plugins' dependency on `conduit` to the backend just installed (PyPI has an
unrelated package of that name). Keep the setup code. The EVE static data import is queued now and runs as
soon as the worker starts; it takes about a minute.

#### 9. Start the services

```bash
cp /opt/conduit/app/deploy/baremetal/supervisor/conduit.conf /etc/supervisor/conf.d/conduit.conf
# RHEL family: /etc/supervisord.d/conduit.ini, and the service is called supervisord
systemctl enable --now supervisor
supervisorctl reread && supervisorctl update
conduit status
```

You should see `conduit:web`, `conduit:worker` and `conduit:beat` as `RUNNING`.

Then set up the updater that installs updates and plugins approved on the website:

```bash
cat > /etc/cron.d/conduit-update <<'CRON'
*/2 * * * * root /usr/local/bin/conduit apply-update >/dev/null 2>&1
CRON
chmod 0644 /etc/cron.d/conduit-update
systemctl enable --now cron     # RHEL family: crond
conduit setup-updater           # the systemd path unit that starts within seconds; cron is the backup
```

#### 10. Register the EVE application

As in [Step 6](#step-6-register-your-site-with-eve-online).

#### 11. nginx and HTTPS

```bash
sed 's/auth\.example\.com/YOUR-DOMAIN/g' /opt/conduit/app/deploy/baremetal/nginx/conduit.conf \
    > /etc/nginx/sites-available/conduit.conf
ln -s /etc/nginx/sites-available/conduit.conf /etc/nginx/sites-enabled/conduit.conf
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl enable --now nginx && systemctl reload nginx

certbot --nginx -d YOUR-DOMAIN -m you@example.com --agree-tos --redirect
```

RHEL family: put the file in `/etc/nginx/conf.d/conduit.conf` (there is no `sites-enabled`), then allow nginx
through SELinux and the firewall:

```bash
setsebool -P httpd_can_network_connect 1
restorecon -R /var/www/conduit
firewall-cmd --permanent --add-service=http --add-service=https && firewall-cmd --reload
```

For a site on an IP address, run `conduit ip-cert` instead of certbot.

#### 12. First login

As in [First sign-in](#first-sign-in-and-the-first-things-to-set-up), with the setup code from item 8
(`conduit setup-code` shows it again).

### Coming from Alliance Auth or SeAT?

The layout follows the same pattern, with different paths and names:

| | Alliance Auth | SeAT | EvE Conduit |
|---|---|---|---|
| Service user | `allianceserver` | `www-data` | `conduit` |
| Code | `/home/allianceserver/myauth` | `/var/www/seat` | `/opt/conduit/app` |
| Settings | `settings/local.py` | `.env` | `/etc/conduit/conduit.env` |
| Processes | Supervisor | Supervisor (Horizon) | Supervisor |
| Scheduler | Celery beat | cron + `schedule:run` | Celery beat |
| First admin | `createsuperuser` | first login + config | setup code from the installer |
| Static data | not covered in the install guide | `artisan eve:update:sde` | automatic, or `conduit manage sde_update` |

Moving your members over from SeAT, with their characters, tokens and squads, is covered in
[tools/seat-import](../tools/seat-import/README.md).

---

## Glossary

- **A record:** a line in DNS that says "this name lives at this IP address".
- **Callback URL:** the address on your site that CCP's login sends people back to after they sign in.
- **Certificate / HTTPS:** the padlock in the browser. The certificate comes free from Let's Encrypt.
- **Client ID / Secret Key:** the two keys CCP gives your site. The Client ID is not secret; the Secret Key is.
- **DNS:** the internet's address book that turns names into IP addresses.
- **Domain / subdomain:** a name like `yourcorp.com`; `auth.yourcorp.com` is a subdomain of it.
- **Firewall:** a filter that decides which ports can be reached from the internet.
- **IP address:** the numeric address of a computer on the internet, like `203.0.113.7`.
- **nginx:** the web server program that answers visitors and passes them on to EvE Conduit.
- **Port:** a numbered door on the server. Websites use 80 (HTTP) and 443 (HTTPS); SSH uses 22.
- **Release:** one published version of EvE Conduit, such as `0.5.58`.
- **root:** the Linux user with full rights.
- **Setup code:** a one-time password that makes the first person who enters it the site's administrator.
- **SSH:** the way you type commands into a server from your own computer.
- **Terminal:** the window you type commands into (PowerShell on Windows, Terminal on a Mac).
