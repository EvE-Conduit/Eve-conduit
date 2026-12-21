# Installing EvE Conduit on Windows

This guide is for anyone who wants to run EvE Conduit on their own Windows PC or Windows server, with a
normal setup program: no Docker, no Linux. At the end you have your own EvE Conduit website at an address like
`https://auth.yourcorp.com`, with a padlock (HTTPS), running in the background on this PC, and you are its
administrator.

> **Which guide is right for me?**
> - You own a **Windows PC or Windows server** and want to run it there → **this guide**.
> - You rent a **Linux server** and are unsure → [the Docker guide](install-docker.md).
> - You run **Linux and don't want Docker** → [the Linux guide](install-linux.md).

> **Status: experimental.** The Windows install has been built and tested piece by piece, but has not yet been
> run end to end on a real Windows machine, and two of its parts (Celery and the Garnet cache) are not
> officially supported on Windows by their makers. Try it on a test machine first. The most proven way to run
> EvE Conduit on a Windows PC is Docker Desktop, described at the end of the Docker guide.

**How long it takes:** about an hour the first time, including setting up your router and domain. The setup
program itself takes 15 to 30 minutes.

---

## Before you start

Tick off each line before Step 1.

- [ ] **A PC with Windows 10 (version 1809 or newer), Windows 11, or Windows Server 2019 or newer**, 64-bit.
      [Step 1](#step-1-check-your-pc) shows how to check.
- [ ] **At least 4 GB memory (RAM)**, 8 GB recommended, and **5 GB free** on the drive you install to.
- [ ] **An administrator account** on the PC (the account you normally use at home usually is one).
- [ ] **A PC that stays on.** EvE Conduit is a website; members can't sign in while the PC is off or asleep.
- [ ] **Internet access** during the install (it downloads about 500 MB).
- [ ] **Access to your router's settings** (at home), to let the internet reach this PC on ports 80 and 443.
      The login is often printed on a sticker on the router.
- [ ] **A domain name** you can change settings for, for example `yourcorp.com`. EvE Conduit will live on a
      "subdomain" of it such as `auth.yourcorp.com`. Don't have one? Buy one from a registrar (Cloudflare,
      Namecheap, Porkbun, Gandi; about 10 EUR/USD a year). You only need the domain, no hosting or extras.
      No domain at all? See [Using an IP address instead of a domain](#using-an-ip-address-instead-of-a-domain).
- [ ] **An EVE Online account.** You sign in to CCP's developer site with it in Step 6, and to your new site
      at the end.
- [ ] **Your email address.** It goes to Let's Encrypt (which issues the free certificate) and to CCP as your
      site's contact.
- [ ] **A text file to keep notes in** (Notepad is fine).

### How to use this guide

- Grey boxes are commands for **PowerShell**, Windows' command window. Copy the whole box, paste it into
  PowerShell by **right-clicking** inside the window (or **Ctrl+V**), then press **Enter**.
- To open PowerShell: click **Start**, type `PowerShell`, click **Windows PowerShell**.
- To open PowerShell **as administrator** (needed for the `conduit` commands later): click **Start**, type
  `PowerShell`, **right-click** **Windows PowerShell**, click **Run as administrator**, then **Yes**.
- Words in **CAPITALS** such as `auth.YOURDOMAIN.com` are placeholders. Replace them with your own value before
  pressing Enter. The guide says so above every box that has one.
- After each step there is a **You should see** line. If you see something else, look at the
  **If you see … instead** line, or at [Troubleshooting](#troubleshooting).

---

## Step 1: Check your PC

1. Press **Windows key + R**, type `winver`, press **Enter**. A small window shows the Windows version.
   Windows 11 is fine. Windows 10 must say **Version 1809** or higher (for example 22H2). Click **OK**.
2. Click **Start** → **Settings** → **System** → **About**. Under **Device specifications**:
   **Installed RAM** should be 4 GB or more, and **System type** should say **64-bit operating system**.

**You should see** a supported version and a 64-bit system. If not, this PC can't run EvE Conduit.

## Step 2: Find your public and local IP addresses

Your PC has two addresses. The **public IP address** is how the internet sees your home (your router). The
**local IP address** is how your router sees this PC.

1. **Public:** in a browser on this PC, open <https://whatismyip.com> (or search "what is my IP"). Note the
   **IPv4** address (four numbers with dots, like `84.12.34.56`) in your notes as *public IP*.
2. **Local:** open PowerShell and paste:

   ```powershell
   ipconfig
   ```

   Find the block for your network (**Ethernet adapter** or **Wireless LAN adapter Wi-Fi**) and note the
   **IPv4 Address** (usually like `192.168.1.23`) as *local IP*.

**You should see** two different addresses.

**If** the public IP starts with `10.`, `192.168.`, `172.16.` to `172.31.` or `100.64.` to `100.127.`: your
internet provider shares one address among many customers ("carrier-grade NAT"), and the internet can't reach
your PC. Ask the provider for a public IPv4 address (some do this free or for a small fee), or rent a server
and use the Docker guide instead.

**Does your public IP change?** Many home connections get a new one now and then. If yours does, the site
becomes unreachable after each change until the DNS record is updated. A fixed ("static") IP from your
provider is best; [dns.md](dns.md) explains automatic updates (Dynamic DNS) if you can't get one. Optional
reading.

## Step 3: Set up your router

Your router has to pass web visitors on to this PC. Every router looks different; look for the words below.

1. In a browser, open your router's page. It is usually <http://192.168.1.1> or <http://192.168.0.1> (the
   **Default Gateway** line in `ipconfig`). Log in (the password is often on a sticker on the router).
2. **Give this PC a fixed local address**, so the forwarding keeps working after a reboot. Look for **DHCP
   reservation**, **Static lease** or **Address reservation**. Pick this PC from the list of devices and tick
   "always use this address". Save.
3. **Forward the web ports.** Look for **Port forwarding** (also called **NAT**, **Virtual server** or
   **Applications**). Add two rules:

   | External port | Internal IP | Internal port | Protocol |
   |---|---|---|---|
   | `80` | your local IP from Step 2 | `80` | **TCP** |
   | `443` | your local IP from Step 2 | `443` | **TCP** |

   Save.

**You should see** both rules in the router's list.

On a rented Windows server there is no router: instead, allow **TCP 80** and **TCP 443** in the provider's
firewall in their control panel. The setup program opens the Windows Firewall by itself.

## Step 4: Point your domain at your public IP

The internet finds websites through **DNS**, a public address book that turns a name like
`auth.yourcorp.com` into an IP address. You add one line to that address book, called an **A record**.

1. Log in to the website where you bought your domain (or where its DNS is managed).
2. Open the DNS settings of your domain. The menu is usually called **DNS**, **DNS settings**, **Manage DNS**,
   **Zone editor** or **Advanced DNS**.
3. Add a new record with these values:

   | Field | What to enter |
   |---|---|
   | **Type** | `A` |
   | **Name** (or Host) | `auth` (only the first part; some sites want the full `auth.yourcorp.com`) |
   | **Value** (or Points to, IPv4 address, Content) | your **public IP** from Step 2 |
   | **TTL** | leave as it is (`Auto` or `3600`) |

4. Click **Save**.

**Worked example, Cloudflare:** click your domain → **DNS** → **Records** → **Add record**. **Type** `A`,
**Name** `auth`, **IPv4 address** your public IP. Click the orange cloud next to **Proxy status** so it turns
**grey** and says **DNS only** (the orange "Proxied" setting breaks the certificate). Click **Save**.

Two things **not** to add: an `AAAA` record (that is for IPv6 and makes the certificate fail if IPv6 isn't
set up), or a `CNAME` for the same name. One A record is all you need.

From here on, `auth.YOURDOMAIN.com` in this guide means the full name you just created, for example
`auth.yourcorp.com`. Write it in your notes.

**You should see** the new A record in the list.
(More detail is in [dns.md](dns.md). Optional reading.)

## Step 5: Check that the name works

DNS changes take from a minute to an hour to spread. Open PowerShell, replace `auth.YOURDOMAIN.com` with your
name, then paste:

```powershell
Resolve-DnsName auth.YOURDOMAIN.com -Type A
```

**You should see** a small table whose **IPAddress** column shows your public IP.

**If you see** `DNS name does not exist`: wait five minutes and try again. Still failing after an hour? Open the
record again and check the name: a site that wanted only `auth` may now hold `auth.yourcorp.com.yourcorp.com`.
**If you see** a different address: fix the Value of the record. Don't continue until this shows your public
IP; the HTTPS certificate can't be issued before that.

## Step 6: Register your site with EVE Online

EvE Conduit signs people in with their EVE accounts through CCP's official login. For that, each site
registers itself once with CCP and gets two keys: a **Client ID** and a **Secret Key**. (The wording on CCP's
site may differ slightly from what is written here.)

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

## Step 7: Download the setup program

1. Open <https://github.com/EvE-Conduit/Eve-conduit/releases>. The newest release is at the top.
2. Under it, click **Assets** if the list is folded, then click **`EvE-Conduit-Setup-X.Y.Z.exe`** (X.Y.Z is
   the version number, for example `EvE-Conduit-Setup-0.5.58.exe`).
3. Your browser saves it to your **Downloads** folder. If the browser warns that the file "isn't commonly
   downloaded", choose **Keep** (in Edge: **…** → **Keep**).

**You should see** the file in your Downloads folder.

## Step 8: Run the setup program

1. Double-click **EvE-Conduit-Setup-X.Y.Z.exe** in your Downloads folder.
2. A blue window **"Windows protected your PC"** may appear, because the setup isn't signed yet. Click
   **More info**, then **Run anyway**.
3. Windows asks **"Do you want to allow this app to make changes to your device?"**. Click **Yes**.
4. Answer the pages. On any page you are unsure about, keep the suggestion and click **Next**.

   | Page | What to do |
   |---|---|
   | **Select Destination Location** (the install folder) | Keep `C:\EvE-Conduit`. Click **Next**. |
   | **Your site** | **Domain name or public IP address:** `auth.YOURDOMAIN.com`. **Email address:** your real email. Click **Next**. |
   | **Connection** | Keep **HTTPS with a free, automatic Let's Encrypt certificate (recommended)**. Click **Next**. |
   | **Database** | Keep **PostgreSQL (recommended)**. Click **Next**. |
   | **Ports** | Keep all suggestions (80, 443, 8000, 6379, 5432). Click **Next**. If another program already uses one, the setup tells you; see [Troubleshooting](#troubleshooting). |
   | **EVE Online login** | **Leave both boxes empty** and click **Next**. You will paste the keys into your website instead, in a moment. (The page shows the callback URL; it should match Step 6.) |
   | **Ready to Install** | Lists your answers. Click **Install**. |

5. The setup now downloads and sets up everything. **This takes 5 to 15 minutes.** A progress bar moves through
   the steps: downloading the components, installing Python, setting up the database, installing EvE
   Conduit, creating the services and starting them. Don't close the window.

**You should see** a last page saying **EvE Conduit X.Y.Z is installed in C:\EvE-Conduit**, with the site's
address and the line **"Sign in with your main character, then enter this one-time setup code to become the
administrator:"** followed by the code.

**If you see** an error with the last lines of the install log: the full log is
`C:\EvE-Conduit\logs\installer.log` (or `%TEMP%\EvE-Conduit-installer.log` if the folder was never created).
Fix the cause shown, delete the `C:\EvE-Conduit` folder if it was created (the setup needs an empty folder),
and run the setup again.

## Step 9: Write down the setup code

The **setup code** is a one-time password that proves you are the one running this PC. Whoever enters it first
becomes the administrator of the site, so keep it to yourself.

1. Copy the code from the last page into your notes (select it with the mouse and press **Ctrl+C**, or type it
   over).
2. Leave **Open EvE Conduit in the browser** ticked and click **Finish**.

Lost the code? Open PowerShell **as administrator** (see [How to use this guide](#how-to-use-this-guide)) and
run:

```powershell
conduit setup-code
```

**You should see** a box with `EvE Conduit first-run setup code: ab12cd34…`.

## Step 10: Keep the PC running

A Windows PC is not a server by default. Change two settings:

1. **Start** → **Settings** → **System** → **Power** (Windows 10: **Power & sleep**). Set **Sleep** (when
   plugged in) to **Never**.
2. **Start** → **Settings** → **Windows Update** → **Advanced options** (Windows 10: **Update & Security** →
   **Windows Update** → **Change active hours**). Set **active hours** so that automatic restarts happen at
   night.

Nobody needs to be signed in to Windows: EvE Conduit runs in the background as Windows services and starts by
itself after a restart.

**You should see** Sleep set to **Never**.

---

## First sign-in and the first things to set up

Your browser opened the site after Step 9. If not, type `https://auth.YOURDOMAIN.com` into the address bar.

1. **You should see** the EvE Conduit sign-in page with a padlock next to the address, and a yellow box
   **"EVE login isn't configured yet"**.
   **If you see** a certificate warning ("Your connection is not private"): wait two minutes and reload. Still
   there? See the first row of [Troubleshooting](#troubleshooting).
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
**Administration** section (on a wide screen it sits on the right side of the page). Then check it from
outside your home: open the address on your **phone with Wi-Fi switched off**. Many home routers can't show
your own site from inside your own network, so this is the real test. Congratulations: your EvE Conduit is
running.

**The first things to set up**, all in the **Administration** menu:

- **States:** everybody who signs in starts as **Guest**. Create a state for your members (for example
  "Member", for your corporation or alliance) so they get the right access.
- **Groups:** groups for roles and teams, which members can join or which fill themselves by rules.
- **Plugins:** click **Browse** to see the official plugins (recruitment, SRP, fleets, Discord, timers and
  more). Tick the ones you want and install them. The PC installs them within seconds, after taking a backup.
  New plugins appear **switched off**; switch them on in the same Plugins page.
- **Health:** shows whether everything is running. Right after the install EVE's game data (items, systems,
  skills) is imported in the background; that takes about a minute.
- **Settings → EVE application:** where the Client ID and Secret Key live from now on, if you ever need to
  change them.
- **Backups:** set up nightly backups now; see [Backups and restore](#backups-and-restore).

A hexagon icon by the clock (the **tray control panel**) shows the site's health while you are signed in to
Windows: green is good. See [The tray control panel](#the-tray-control-panel).

Then tell your members the address.

---

## Updating

Your site checks for new versions once a day. When there is one, **Administration → Updates** shows what
changed and an **Install** button. It asks before downloading and again before installing; nothing happens
until you click **Install**.

When you do, the PC's updater (a scheduled task running as SYSTEM) starts within seconds. It checks the
release's signature, makes a backup, stops EvE Conduit, installs the new version next to the old one, updates
the database and starts everything again. If installing fails, it puts the running version back. The site is
offline for a few minutes.

**By hand instead**, either:

- download and run the newer `EvE-Conduit-Setup-X.Y.Z.exe`. It finds the existing install and offers to
  upgrade it; or
- download `eve-conduit-X.Y.Z-windows.zip` from the releases page and, in PowerShell **as administrator**
  in your Downloads folder (`cd $HOME\Downloads`), replace `X.Y.Z` and run:

  ```powershell
  Unblock-File .\eve-conduit-X.Y.Z-windows.zip
  ```

  ```powershell
  conduit upgrade .\eve-conduit-X.Y.Z-windows.zip
  ```

If an upgrade stops half-way after switching versions (for example because a service was down), fix the cause
and run `conduit repair` to redo the remaining steps. `conduit rollback` returns to the previous version;
database changes are not undone, so restore the backup made before the upgrade if the old version won't start.

Releases are listed at <https://github.com/EvE-Conduit/Eve-conduit/releases>; what changed is in
[CHANGELOG.md](../CHANGELOG.md).

## Backups and restore

**Make a backup now:** right-click the tray icon and choose **Back up now**, or click **Back up now** in
**Administration → Backups**, or in PowerShell **as administrator**:

```powershell
conduit backup
```

**You should see** `Backup written to C:\EvE-Conduit\backups\conduit-<date>-<time>.zip (contains secrets; keep it safe)`.

The zip holds the database, the settings file `conduit.env` (with the key that unlocks members' stored EVE
logins; without it a database backup is useless) and the plugin lists. The `backups` folder is readable by
administrators only. Keep a copy somewhere other than this PC (a USB drive, cloud storage).

**Every night, automatically:** in PowerShell **as administrator**, paste this box as a whole (it is three
lines; press **Enter** once more if the last line doesn't run by itself). It makes a backup at 03:15 every
night. If you installed somewhere other than `C:\EvE-Conduit`, change the path first.

```powershell
$action  = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File C:\EvE-Conduit\conduit.ps1 backup"
$trigger = New-ScheduledTaskTrigger -Daily -At 3:15am
Register-ScheduledTask -TaskName "EvE Conduit backup" -Action $action -Trigger $trigger -User "SYSTEM" -RunLevel Highest
```

**You should see** a table with **EvE Conduit backup** and **Ready**. The website lists backups made this way
within two minutes.

**Restoring**, from **Administration → Backups** → **Restore**, or in PowerShell **as administrator** with the
file's name (replace the capitals):

```powershell
conduit restore conduit-DATE-TIME.zip
```

What happens:

1. The backup is checked first. One made by a newer EvE Conduit is refused (update to that version first).
2. The current database is backed up (`conduit-<date>-before-restore.zip`) and the EvE Conduit services stop
   (the database and Garnet keep running).
3. The database is replaced with the backup's (PostgreSQL in a single transaction), then brought up to the
   running version.
4. This install's `conduit.env` is kept. If the backup's EVE login keys differ, they are added to
   `CONDUIT_TOKEN_KEY_PREVIOUS` and the stored logins are re-encrypted with the current key.
5. The cache and queued background jobs are emptied, and the services start again.

If any step fails, the database is put back from the backup made in item 2. Everything since the backup was
made is lost, sign-ins included, so members may have to sign in again. What happened is in
`C:\EvE-Conduit\updater\updater.log` when the website asked for it (installs updated from an earlier release
have older entries in `logs\updater.log`).

**On a new PC:** install the same version (or newer), copy the backup into the `backups` folder and run
`conduit restore <file>`. Don't copy the backup's `conduit.env` over the new one: it has the old PC's database
password. The restore takes the EVE login keys it needs from the backup by itself.

## Troubleshooting

`conduit` commands run in PowerShell **as administrator**.

| What you see | What to do |
|---|---|
| The browser warns about the certificate, or HTTPS doesn't work | The web server (Caddy) couldn't get a certificate. `conduit logs caddy` says why (stop with **Ctrl+C**). Usually the name doesn't point at your public IP yet ([Step 5](#step-5-check-that-the-name-works)) or port 80 isn't forwarded to this PC ([Step 3](#step-3-set-up-your-router)). Fix that; it retries by itself. On Cloudflare, the record must be **DNS only** (grey cloud). |
| The site works on this PC but not from outside | Router port forwarding for 80 and 443 to this PC's local IP ([Step 3](#step-3-set-up-your-router)), and the Windows Firewall rule the setup created: `Get-NetFirewallRule -DisplayName "EvE Conduit web"`. Some internet providers block incoming ports 80 and 443 at home; if everything is right and nothing arrives, ask them. |
| The site works from outside but not from this PC (or the other way round) | Many home routers can't loop your own public address back inside. Test from a phone on mobile data. |
| Signing in seems to do nothing, or **Claim admin** fails | You opened the site with `http://` instead of `https://`; the browser then drops the login. The site shows a red warning in that case. Open the `https://` address. |
| EVE login fails with `invalid_scope` | A scope is missing on your EVE application. Edit it at developers.eveonline.com and select every scope. |
| EVE login fails with a redirect or callback error | The Callback URL of the EVE application must be exactly `https://auth.YOURDOMAIN.com/sso/callback`, matching `CONDUIT_SITE_URL` in `C:\EvE-Conduit\config\conduit.env`. |
| `Bad Request (400)` | `CONDUIT_ALLOWED_HOSTS` in `config\conduit.env` doesn't contain the name in the address bar. Fix it (open the file with Notepad as administrator), then `conduit restart`. |
| "That setup code is not correct" | Copy the code again with `conduit setup-code`, without spaces. If it prints no code, someone has already become administrator with it. |
| `conduit` is not recognized | Open a **new** PowerShell window as administrator (the setup added the command to the PATH; old windows don't know it yet). |
| Tray icon is red | `conduit status` shows which service is down; `conduit logs <name>` shows why. PostgreSQL or Garnet refusing to start with a missing `msvcp140.dll` or `vcruntime140.dll` means the Visual C++ runtime files weren't copied: copy those DLLs next to the program's `.exe` (in `C:\EvE-Conduit\bin\vcruntime` after the install). |
| The setup refused a port | Another program listens on it, or it is in a range Windows reserves for Hyper-V, WSL or Docker. Pick another port on the **Ports** page; `conduit ports` shows what an install uses. |
| The setup says the folder already contains files | Choose an empty or new folder, or delete the old one first. |
| Updates approved on the website never install | The updater scheduled task is missing. `conduit apply-update` installs a pending update by hand and shows errors. |

---

## Advanced

Everything below is optional.

### Everyday commands

Open PowerShell **as administrator**. The setup put the `conduit` command on the PATH.

| Task | Command |
|---|---|
| Status of every service and its port | `conduit status` |
| Restart after editing `conduit.env` | `conduit restart` (or `conduit restart web`) |
| Follow a log (stop with **Ctrl+C**) | `conduit logs web` (or `worker`, `beat`, `caddy`, `garnet`, `postgres` or `mariadb`) |
| Run a management command | `conduit manage <command>` |
| Show the setup code again (until someone has become admin) | `conduit setup-code` |
| Back up the database and config | `conduit backup` |
| Put a backup's database back | `conduit restore <file>` |
| Install a plugin from the PC | `conduit plugin install <package>` |
| List installed plugins | `conduit plugin list` |
| Upgrade to a new release by hand | `conduit upgrade eve-conduit-X.Y.Z-windows.zip` |
| Redo the last steps of a half-finished upgrade | `conduit repair` |
| Go back to the previous release | `conduit rollback` |
| Show the ports in use | `conduit ports` |
| Open the tray control panel | `conduit tray` (`conduit tray on` or `off` starts it at sign-in or not) |
| Remove EvE Conduit | `conduit uninstall` |

The services also appear in **services.msc** as "EvE Conduit …".

### What gets installed

Everything is installed into, and runs from, the one folder you chose: EvE Conduit, Python, the database
server, the cache, the web server, settings, logs and backups. Nothing goes to `Program Files` and nothing is
installed system-wide. Outside the folder only the services, one firewall rule and the PATH entry change.

| Piece | What is used |
|---|---|
| Application | Python 3.12 in a virtualenv, served by waitress |
| Database | a portable PostgreSQL 17 (recommended) or MariaDB 11.8 |
| Cache and job queue | Garnet, Microsoft's Redis-compatible server |
| Background jobs | a Celery worker and Celery beat (the scheduler) |
| Web server and HTTPS | Caddy, with a free Let's Encrypt certificate it renews itself |
| Services | `conduit-postgres` (or `-mariadb`), `conduit-garnet`, `conduit-web`, `conduit-worker`, `conduit-beat`, `conduit-caddy`; they start at boot and restart if they crash |
| Admin command | `conduit` in any administrator PowerShell |
| Tray control panel | an icon by the clock showing the site's health, with restart, backup and logs |
| Updates | approved on the website, installed by a scheduled task running as SYSTEM |

The folder layout, every step the installer takes and how to do it by hand are in
[windows/README.md](../windows/README.md).

### The tray control panel

A hexagon icon by the clock shows the site's health: **green** when every service runs and answers on its
port, **amber** when a background service is stopped or still starting, **red** when the database, cache,
application or web server is down, **grey** while checking. It checks every 30 seconds and shows a
notification when the health changes. Hover for a summary; double-click for the status window with
*Restart selected*, *Restart all*, *Open site* and *Show log*; right-click to open the site, restart, start or
stop all services, back up now or close the panel. Anything that changes the services asks for administrator
rights. The panel only shows while someone is signed in; the services run either way.

### The setup's other choices

- **Install folder:** it must be a new or empty folder on a fixed local drive, not the root of a drive,
  outside `C:\Windows`, `C:\Users` and `C:\ProgramData`, under 80 characters and without
  `& < > " ' % ; | * ?`.
- **EVE Online login page:** you may paste the Client ID and Secret Key here instead of on the website. They
  are then kept in `config\conduit.env`, which takes precedence. The website skips **Connect EVE Online login**:
  you sign in first, and the step **Prove you run this server** asks for the setup code (**Claim admin**).
- **Ports / Public ports:** keep 80 and 443 unless another program needs them. If you change the web ports, a
  **Public ports** page asks whether your router forwards the public 80 and 443 to them (the address stays
  `https://auth.example.com`), or members use the chosen ports directly (the address becomes, for example,
  `https://auth.example.com:8443`). Only the two web ports are reachable from outside.
- **Database:** MariaDB instead of PostgreSQL works the same way.

### Using an IP address instead of a domain

With no domain, enter your **public, fixed IPv4 address** (for example `203.0.113.7`) on the **Your site**
page. The site is then `https://203.0.113.7` and the EVE callback URL `https://203.0.113.7/sso/callback`. Caddy
gets a Let's Encrypt certificate for the IP address, valid for six days and renewed by itself.

Two conditions: the address must never change (ask your provider for a static IP; the EVE login and the
certificate are tied to it), and port 80 or 443 must be reachable from the internet. Private addresses
(`192.168.x.x`, `10.x.x.x`, `172.16.x.x` to `172.31.x.x`) and connections behind carrier-grade NAT cannot get
a certificate.

### Plain HTTP on your own network (testing only)

Choose **Plain HTTP only** on the **Connection** page. Use it for a test on your local network, or when another
proxy in front of this PC already does HTTPS. The callback URL then starts with `http://`.

### Installing from PowerShell instead of the setup program

The setup runs `windows\install.ps1` underneath; you can run it yourself, for example on Server Core or to
script an install.

1. Download `eve-conduit-X.Y.Z-windows.zip` from the releases page. In PowerShell, **unblock it before
   extracting** so Windows doesn't block the scripts inside:
   ```powershell
   Unblock-File $HOME\Downloads\eve-conduit-X.Y.Z-windows.zip
   Expand-Archive $HOME\Downloads\eve-conduit-X.Y.Z-windows.zip -DestinationPath $HOME\Downloads
   ```
2. In PowerShell **as administrator**:
   ```powershell
   cd $HOME\Downloads\eve-conduit-X.Y.Z-windows
   Set-ExecutionPolicy -Scope Process Bypass
   .\windows\install.ps1 -Domain auth.example.com -Email you@example.com
   ```
3. It asks for the install folder and the ports (press Enter to accept each suggestion), shows a summary, asks
   you to confirm, and prints the **setup code** at the end.

Options: `-Database MariaDB`; `-DatabaseUrl postgres://...` to use an existing database server instead of
installing one; `-NoTls` for plain HTTP; `-EsiClientId` and `-EsiSecret`; `-InstallRoot`, `-HttpPort`,
`-HttpsPort`, `-AppPort`, `-CachePort`, `-DatabasePort` and `-PublicPorts Standard|AsChosen` to answer the
questions in advance; `-NoTray`; and `-Yes` to ask nothing (requires `-InstallRoot`).

The setup program can also run silently; see
[windows/installer/README.md](../windows/installer/README.md#silent-installs).

### Plugins in more depth

- **From the website** (Administration → Plugins → Browse): the PC's updater (the same one that installs
  updates) does the work within seconds, takes a backup first and puts things back if anything fails. Plugins
  from other git repositories can be installed there too once you set `CONDUIT_PLUGIN_URLS=true` in
  `conduit.env` (git must be installed). Leave that off unless everyone who may manage plugins on the website
  is trusted with the PC itself: plugins are built as SYSTEM, so a website administrator could then run any
  code as SYSTEM.
- **From the PC:** `conduit plugin install <package>`, where the package is a PyPI name, a git URL or a path.

Either way, the new plugin appears switched off under **Administration → Plugins**.

### Changing ports after the install

Not automated yet. Edit `config\conduit.env` (`CONDUIT_BIND`, `REDIS_URL`, `DATABASE_URL`), `config\Caddyfile`
and the port in `services\conduit-garnet.xml`, re-register that service (`services\conduit-garnet.exe uninstall`,
then `install`) and `conduit restart`. For the database port also change `port` in
`data\postgres\postgresql.conf` (or `data\mariadb\my.ini`).

### Uninstalling

Use **Settings → Apps → Installed apps → EvE Conduit → Uninstall**, or `conduit uninstall` in PowerShell as
administrator. It asks what to remove:

1. **Everything, including the database.** It first offers to save a final backup to a folder you choose
   outside the install folder, then asks you to type `DELETE`.
2. **The programs only.** It keeps `config` (settings and passwords), `data` (the database files) and `backups`
   in the install folder.

It then closes the tray panel, stops and removes the services, removes the firewall rule, the PATH entry, the
sign-in entry and the Apps & features entry, and deletes the files. For scripts:
`conduit uninstall -Mode All -BackupTo D:\Backups -Yes` (or `-Mode KeepData`, `-NoBackup`).

---

## Glossary

- **A record:** a line in DNS that says "this name lives at this IP address".
- **Callback URL:** the address on your site that CCP's login sends people back to after they sign in.
- **Certificate / HTTPS:** the padlock in the browser. The certificate comes free from Let's Encrypt.
- **Client ID / Secret Key:** the two keys CCP gives your site. The Client ID is not secret; the Secret Key is.
- **DHCP reservation:** a router setting that always gives the same device the same local address.
- **DNS:** the internet's address book that turns names into IP addresses.
- **Domain / subdomain:** a name like `yourcorp.com`; `auth.yourcorp.com` is a subdomain of it.
- **IP address (public / local):** the public one is your home's address on the internet; the local one is
  this PC's address inside your home network.
- **Port / port forwarding:** a port is a numbered door (websites use 80 and 443); forwarding tells the router
  to send visitors on those doors to this PC.
- **PowerShell:** Windows' window for typing commands. "As administrator" means with full rights.
- **Service:** a program Windows runs in the background, even when nobody is signed in.
- **Setup code:** a one-time password that makes the first person who enters it the site's administrator.
