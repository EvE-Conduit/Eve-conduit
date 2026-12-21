# Installing EvE Conduit with Docker

This guide is for anyone who rents a Linux server (a "VPS" or "cloud server") and wants EvE Conduit running
on it with as little fuss as possible. You do not need to know Linux: every command is written out for you to
copy and paste. At the end you have your own EvE Conduit website at an address like `https://auth.yourcorp.com`,
with a padlock (HTTPS), and you are its administrator.

> **Which guide is right for me?**
> - You own a **Windows PC or Windows server** and want to run it there → [the Windows guide](install-windows.md).
> - You rent a **Linux server** and are unsure → **this guide (Docker)**.
> - You run **Linux and don't want Docker** → [the Linux guide](install-linux.md).

**How long it takes:** about 45 minutes the first time. Most of it is waiting.

---

## Before you start

Tick off each line before Step 1.

- [ ] **A Linux server** with at least **2 CPU cores, 4 GB memory (RAM) and 20 GB disk**. A small cloud server
      (from Hetzner, OVH, DigitalOcean, Vultr, Linode and others) is enough for a corporation. Choose
      **Ubuntu 24.04** when the provider asks which system to install; Ubuntu 22.04 and Debian 12 work too.
      For a large alliance see [Bigger installs](#sizing-for-larger-installs).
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
- [ ] **A text file to keep notes in** (Notepad is fine). You will collect a few values along the way.
- [ ] **About 45 minutes.**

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
2. Type this, with your server's user name and IP address in place of the capitals, then press **Enter**.
   Change `root` to the user name your provider gave you if it is different (for example `ubuntu`).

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

Many commands below need full rights (on Linux the full-rights user is called **root**).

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

## Step 5: Install Docker and the other tools

**Docker** is a program that runs EvE Conduit and everything it needs (database, web server) in sealed
boxes called **containers**, so you don't have to install them one by one.

First the small tools. Paste and press **Enter**:

```bash
apt-get update && apt-get install -y git curl openssl
```

Then Docker, using Docker's own install script. Paste and press **Enter**:

```bash
curl -fsSL https://get.docker.com | sh
```

This takes 1 to 3 minutes; text scrolls by. Wait until the `#` line comes back. Then check it:

```bash
docker compose version
```

**You should see** `Docker Compose version v2…` (any number).

**If you see** `apt-get: command not found`: your server doesn't run Ubuntu or Debian. Docker's own guide
covers the others: <https://docs.docker.com/engine/install/>. Then come back for Step 6.
**If you see** `docker: 'compose' is not a docker command`: the Docker install did not finish. Run the
`curl -fsSL https://get.docker.com | sh` line again.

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
> Discord or put it in a screenshot. You will paste it into your own site in a moment, and nowhere else.

## Step 7: Download EvE Conduit

This copies EvE Conduit into the folder `/opt/eve-conduit` on the server and goes into that folder. Paste
and press **Enter**:

```bash
git clone https://github.com/EvE-Conduit/Eve-conduit.git /opt/eve-conduit
```

Then:

```bash
cd /opt/eve-conduit
```

**You should see** `Cloning into '/opt/eve-conduit'...` and a few progress lines, then the `#` line again,
now with `/opt/eve-conduit` in it.

Keep this folder. Every later command in this guide runs inside it, so if you log in again later, first
run `cd /opt/eve-conduit`.

## Step 8: Run the installer

The installer asks three questions, writes the settings file with fresh random passwords, builds EvE
Conduit and starts it. Paste and press **Enter**:

```bash
./deploy/docker/install.sh
```

Answer the questions. Press **Enter** after each answer.

1. **"How will members reach the site?"** → **Choose [1/2/3] [1]:** press **Enter** (that picks 1, a domain
   name).
2. **"Domain name:"** → type `auth.YOURDOMAIN.com` (your name, without `https://`).
3. **"Your email address (CCP sees it as the contact for this site's ESI requests):"** → type your real email address. CCP asks
   every site that talks to EVE's servers to name a contact; this is it.
4. **"Client ID:"** → **just press Enter** and leave it empty. You will paste the Client ID and Secret Key into
   your website instead, in a moment. (The installer shows the callback URL here again; it should match what
   you entered in Step 6.)
5. It shows a summary and asks **"Continue? [y/N]"** → type `y` and press **Enter**.

Now it builds and starts everything. **This takes 5 to 10 minutes.** A lot of text scrolls by (downloading,
building, `Pulling`, `Started`). Don't close the window. Wait until you see a box like this:

```text
================================================================
  EvE Conduit is starting. One-time setup code: ab12cd34ef56...
================================================================
```

**You should see** that box, followed by a table of six containers (`web`, `worker`, `beat`, `caddy`, `db`,
`redis`) and **Next steps**.

**If you see** `.env already exists`: the installer already ran once in this folder. Skip to Step 9.
**If you see** `Warning: something on this machine already listens on port(s) 80 443`: another web server
(often `apache2` or `nginx`) is installed. Remove it with `apt-get remove -y apache2 nginx`, then run
`docker compose up -d`.
**If you see** `Container(s) not running:` followed by a log: see [Troubleshooting](#troubleshooting).

## Step 9: Write down the setup code

The **setup code** is a one-time password that proves you are the one running this server. Whoever enters
it first becomes the administrator of the site, so keep it to yourself.

Copy the code into your notes: select it with the mouse and press **Ctrl+C** (Mac: **Cmd+C**), or simply type it
over. Copy only the code, not the words around it.

Lost it, or the box said the code wasn't printed yet? Run this in `/opt/eve-conduit` to show it again:

```bash
docker compose logs web | grep "setup code"
```

**You should see** a line ending in `EvE Conduit first-run setup code: ab12cd34…`.

You are done with the terminal for now. You can type `exit` (twice if you used `sudo -i`) to disconnect.

---

## First sign-in and the first things to set up

Do this in a web browser on your own computer.

1. **Open your site.** Type `https://auth.YOURDOMAIN.com` into the address bar.
   **You should see** the EvE Conduit sign-in page with a padlock next to the address, and a yellow box
   **"EVE login isn't configured yet"**.
   **If you see** a certificate warning ("Your connection is not private"): wait two minutes and reload. Still
   there? See the first row of [Troubleshooting](#troubleshooting).
2. In the yellow box, click **Open the setup guide**. A page **"Let's get your site ready"** opens on the step
   **Connect EVE Online login**.
3. Paste the **Client ID** and the **Secret Key** from Step 6 and the **Setup code** from Step 9 into the three
   boxes. Click **Connect EVE login**.
   **You should see** "EVE login connected" and the next step, **Sign in with your main character**.
   **If you see** "That setup code is not correct": copy it again from Step 9, without spaces.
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
  more). Tick the ones you want and click **Install**. The site restarts and is offline for about a minute.
  New plugins appear **switched off**; switch them on in the same Plugins page.
- **Health:** shows whether everything is running. Right after the install EVE's game data (items, systems,
  skills) is imported in the background; that takes about a minute.
- **Settings → EVE application:** where the Client ID and Secret Key live from now on, if you ever need to
  change them.

Then tell your members the address. Also set up [backups](#backups-and-restore) now, while you remember.

---

## Updating

New versions are announced in **Administration → Updates**, which shows what changed. A Docker install does
not update itself; you run two commands.

1. Connect to the server and become root ([Step 1](#step-1-connect-to-your-server) and
   [Step 2](#step-2-become-the-administrator-on-the-server)).
2. Make a [backup](#backups-and-restore) first, so you can go back.
3. Go to the folder and fetch the new version:

   ```bash
   cd /opt/eve-conduit
   ```

   ```bash
   git pull
   ```

4. Rebuild with fresh base images (security fixes for Python, Caddy and the rest come this way), fetch the
   newest database and Redis images, and restart:

   ```bash
   docker compose build --pull
   ```

   ```bash
   docker compose pull --ignore-buildable
   ```

   ```bash
   docker compose up -d
   ```

**You should see** the build scroll by (a few minutes) and then lines ending in `Started` or `Running`. The
site is offline for a minute or two. Database changes are applied by themselves when it starts.

Releases are listed at <https://github.com/EvE-Conduit/Eve-conduit/releases>; what changed is in
[CHANGELOG.md](../CHANGELOG.md).

## Backups and restore

Two things need backing up: the **database** and the settings file **`.env`**. The `.env` file holds the key
that unlocks members' stored EVE logins; without it a database backup is useless. Keep both together, and
keep a copy somewhere other than the server (your own PC, cloud storage). Both contain secrets.

**Make a backup now.** Connect, become root, then paste these one at a time:

```bash
cd /opt/eve-conduit
```

```bash
mkdir -p /var/backups/eve-conduit
```

```bash
docker compose exec -T db pg_dump -U conduit -Fc conduit > /var/backups/eve-conduit/db-$(date +%F).dump
```

```bash
cp .env /var/backups/eve-conduit/env-$(date +%F) && chmod 600 /var/backups/eve-conduit/*
```

**You should see** no message at all. `ls -l /var/backups/eve-conduit` lists the two new files, named with
today's date.

**Every night, automatically:** paste this once. It makes the same backup at 03:15 every night.

```bash
echo '15 3 * * * root cd /opt/eve-conduit && docker compose exec -T db pg_dump -U conduit -Fc conduit > /var/backups/eve-conduit/db-$(date +\%F).dump && cp .env /var/backups/eve-conduit/env-$(date +\%F)' > /etc/cron.d/eve-conduit-backup
```

The HTTPS certificates need no backup; they are fetched again by themselves. **Administration → Backups** on
the website does not make backups on a Docker install; it shows these commands.

**Restoring** a backup (on the same server, or a fresh install that uses the **same `.env`** and was started
once). Replace `2026-10-11` with the date of the backup you want, then paste one line at a time:

```bash
cd /opt/eve-conduit
docker compose stop web worker beat
docker compose exec db dropdb -U conduit conduit
docker compose exec db createdb -U conduit conduit
docker compose exec -T db pg_restore -U conduit -d conduit < /var/backups/eve-conduit/db-2026-10-11.dump
docker compose up -d
```

Everything since the backup was made is lost, sign-ins included, so members may have to sign in again.

## Troubleshooting

Commands below run on the server, in `/opt/eve-conduit`, as root.

| What you see | What to do |
|---|---|
| The browser warns about the certificate, or the site won't load over `https://` | The web server could not get a certificate yet. `docker compose logs caddy` says why. Usually the name doesn't point at the server yet ([Step 4](#step-4-check-that-the-name-works)) or port 80 is blocked (the provider's firewall). Fix that; it retries by itself within a few minutes. On Cloudflare, the record must be **DNS only** (grey cloud). |
| The site isn't reachable from the internet at all | Check the provider's firewall or security group allows TCP 80 and 443, and that `docker compose ps` shows `caddy` as running. |
| Signing in seems to do nothing, or **Claim admin** fails | You opened the site with `http://` instead of `https://`; the browser then drops the login. The site shows a red warning in that case. Open the `https://` address. |
| EVE login fails with `invalid_scope` | A scope is missing on your EVE application. Edit it at developers.eveonline.com and select every scope. |
| EVE login fails with a redirect or callback error | The Callback URL of the EVE application must be exactly `https://auth.YOURDOMAIN.com/sso/callback`, matching `CONDUIT_SITE_URL` in `.env`. |
| `Bad Request (400)` | `CONDUIT_ALLOWED_HOSTS` in `.env` doesn't contain the name in the address bar. Fix it with `nano .env` (save: **Ctrl+O**, **Enter**, quit: **Ctrl+X**), then `docker compose up -d`. |
| "That setup code is not correct" | Copy the code again (`docker compose logs web \| grep "setup code"`), without spaces. |
| `grep "setup code"` prints nothing | Run `docker compose exec web python manage.py conduit_init`. If that prints no code either, someone has already become administrator with it. |
| `.env already exists` from the installer | It already ran here. To change a setting, edit `.env` and run `docker compose up -d`. To start completely over, move `.env` away (`mv .env .env.old`) and run the installer again. |
| `web` keeps restarting (`docker compose ps` shows `Restarting`) | `docker compose logs web` shows the error. The usual cause is a changed `POSTGRES_PASSWORD` after the first start: the database was created with the old one, so put the old one back. |
| `docker: permission denied` or `docker isn't usable by this user` | You are not root. Run `sudo -i` first ([Step 2](#step-2-become-the-administrator-on-the-server)). |
| The site is slow, or characters update late | **Administration → Health** shows the job queue, workers and EVE server errors. For big alliances, see [Bigger installs](#sizing-for-larger-installs). |

---

## Advanced

Everything below is optional.

### Everyday commands

Run these in `/opt/eve-conduit`, as root:

| Task | Command |
|---|---|
| Status of every container | `docker compose ps` (every row should say `Up`; `db` says `Up (healthy)`) |
| Follow the application log (stop with **Ctrl+C**) | `docker compose logs -f web` (or `worker`, `beat`, `caddy`, `db`) |
| Apply a change to `.env` | `docker compose up -d` |
| Restart everything | `docker compose restart` |
| Stop everything (data is kept) | `docker compose down` |
| Start again | `docker compose up -d` |
| Run a management command | `docker compose exec web python manage.py <command>` |
| Show the setup code again (until someone has become admin) | `docker compose exec web python manage.py conduit_init` |

The containers start by themselves after the server reboots (`restart: unless-stopped`), unless you stopped
them with `docker compose down`.

### What runs where

| Container | What it does |
|---|---|
| `web` | EvE Conduit itself (Django, served by gunicorn) |
| `worker` | background jobs: syncing characters from EVE, webhooks, imports |
| `beat` | the scheduler that queues those jobs |
| `caddy` | the web server: serves the site, forwards API calls to `web`, gets and renews the HTTPS certificate |
| `db` | PostgreSQL 17, the database |
| `redis` | Redis 7, the cache and job queue |

Data lives in Docker volumes that survive rebuilds and updates: `db_data` (database), `redis_data`,
`caddy_data` (certificates), `plugins` (plugins installed from the website) and `seat_import` (uploads from
the SeAT import tool).

On the first start `web` creates the database tables and `worker` imports EVE's static data (about a
minute). Caddy asks Let's Encrypt for the certificate as soon as it starts.

### Installer options

Every question can be answered on the command line instead: `--domain NAME` (a domain or public IPv4
address), `--http ADDRESS` (plain HTTP, see below), `--email ADDRESS`, `--esi-client-id ID`,
`--esi-secret KEY`, `--yes` (ask nothing; needs `--domain` or `--http`, and `--email`) and `--no-start`
(write `.env` only). `./deploy/docker/install.sh --help` lists them. The script refuses to run when `.env`
already exists. If Docker is missing on Linux it offers to install it with Docker's script. It also warns
when something already listens on port 80 or 443.

If you pass the EVE application with `--esi-client-id`/`--esi-secret` (or put it in `.env`), the website
skips the **Connect EVE Online login** step: you sign in first, and the step **Prove you run this server**
asks for the setup code (**Claim admin**). Keys in `.env` take precedence over the ones entered on the
website.

The installer writes your email only into `ESI_USER_AGENT_CONTACT` (the contact CCP sees). Caddy requests
certificates without an email address.

### Running without root

To run `docker` as a normal user: `sudo usermod -aG docker $USER`, then log out and in again. Then
`sudo mkdir -p /opt/eve-conduit && sudo chown $USER /opt/eve-conduit` before the `git clone`. Otherwise put
`sudo` in front of the commands in this guide.

### Doing the installer's work by hand

Instead of `./deploy/docker/install.sh`:

1. `cp .env.example .env`, then `nano .env`, and fill in everything under **Required**:

   | Setting | What to put there |
   |---|---|
   | `CONDUIT_SECRET_KEY` | a long random string that signs sessions (command below) |
   | `POSTGRES_PASSWORD` | the database password, another random string (letters and digits only) |
   | `CONDUIT_DOMAIN` | your domain, for example `auth.example.com`; Caddy gets the certificate for it |
   | `CONDUIT_SITE_URL` | `https://auth.example.com` (no `/` at the end) |
   | `CONDUIT_ALLOWED_HOSTS` | `auth.example.com` |
   | `ESI_CLIENT_ID`, `ESI_SECRET_KEY` | leave empty (the website asks), or fill in to keep them in the file |
   | `ESI_USER_AGENT_CONTACT` | your email address |
   | `CONDUIT_TOKEN_KEY` | the key that encrypts members' stored EVE logins (command below) |

   Generate the random values and paste each printed line over the matching line:

   ```bash
   echo "CONDUIT_SECRET_KEY=$(head -c 64 /dev/urandom | base64 | tr -dc A-Za-z0-9 | head -c 60)"
   echo "POSTGRES_PASSWORD=$(head -c 32 /dev/urandom | base64 | tr -dc A-Za-z0-9 | head -c 32)"
   echo "CONDUIT_TOKEN_KEY=$(openssl rand -base64 32 | tr '+/' '-_')"
   ```

   Don't change `POSTGRES_PASSWORD` after the first start: the database is created with it.
   `CONDUIT_TOKEN_KEY` can be changed later; see [security.md](security.md#setting-or-changing-the-token-key).
   The **Optional** settings can stay commented out.
2. `chmod 600 .env` (it holds secrets).
3. `docker compose up -d --build` (5 to 10 minutes the first time), then `docker compose ps`.
4. `docker compose logs web | grep "setup code"` for the setup code.

### Using an IP address instead of a domain

With no domain, use the server's **public, fixed IPv4 address**: choose option **2** in the installer (or
`--domain 203.0.113.7`). By hand, put the address in all three lines of `.env`:

```ini
CONDUIT_DOMAIN=203.0.113.7
CONDUIT_SITE_URL=https://203.0.113.7
CONDUIT_ALLOWED_HOSTS=203.0.113.7
```

and register the EVE callback URL as `https://203.0.113.7/sso/callback`. Caddy then gets a Let's Encrypt
certificate for the IP address, valid for six days and renewed by itself.

Two conditions: the address must never change (ask your provider for a static IP; the EVE login and the
certificate are tied to it), and port 80 or 443 must be reachable from the internet. Private addresses
(`192.168.x.x`, `10.x.x.x`, `172.16.x.x` to `172.31.x.x`) and connections behind carrier-grade NAT
(`100.64.x.x` to `100.127.x.x`) cannot get a certificate; the installer refuses them.

### Plain HTTP on a local network (testing only)

Choose option **3** in the installer (or `--http 192.168.1.10`), or by hand leave `CONDUIT_DOMAIN` empty and
set `CONDUIT_SITE_URL=http://192.168.1.10` and `CONDUIT_ALLOWED_HOSTS=192.168.1.10` (the server's local
address). Caddy then serves plain HTTP on port 80. Register the callback as
`http://192.168.1.10/sso/callback`. Without HTTPS, sign-ins are only as safe as the network.

### Plugins in more depth

Plugins installed from **Administration → Plugins → Browse** live in the `plugins` volume, so they survive
`git pull` and rebuilds, and they update themselves when a new version is published. If a plugin fails to
install, the previous plugins are put back and the error is shown on the Plugins page.

Plugins from other git repositories can be installed there too once you set `CONDUIT_PLUGIN_URLS=true` in
`.env`. Only do that if everyone who may manage plugins on the website is trusted with the server: they can
then run any code inside the containers. On every start the containers only install lines of the volume's
`plugins-site.txt` that a signed plugin catalog pins (or git URLs, when `CONDUIT_PLUGIN_URLS` is on);
anything else is skipped and noted in the volume's `updater.log`.

You can also build plugins into the image: add the line **Browse** shows to `requirements-plugins.txt` and run
`docker compose up -d --build`. Plugins installed that way can't be removed from the website; delete the
line and rebuild.

### Sizing for larger installs

The defaults suit up to a few hundred members on a 4 GB server. For a large alliance (about 4000 members,
8 cores, 16 to 32 GB RAM), uncomment and set in `.env`:

- `WORKER_CONCURRENCY=100`: background jobs running at once, about 16 per 1000 characters. Past 100, run a
  second worker instead: `docker compose up -d --scale worker=2`.
- `POSTGRES_SHARED_BUFFERS`: a quarter of RAM, for example `4GB`.
- `POSTGRES_EFFECTIVE_CACHE_SIZE`: half to three quarters of RAM, for example `12GB`.
- `POSTGRES_MAX_CONNECTIONS`: more than every worker's `WORKER_CONCURRENCY + 4` added up, plus a few for `web`
  and `beat`.

Apply the database settings with `docker compose up -d db`, the rest with `docker compose up -d`.

### Windows with Docker Desktop

Docker Desktop runs the same Linux containers on Windows 10 or 11, using WSL 2 (Windows' built-in Linux
layer). Nothing in EvE Conduit changes.

**What you need:** Windows 11, or Windows 10 22H2, 64-bit; hardware virtualisation switched on in the
BIOS/UEFI (called Intel VT-x, AMD-V or SVM); 8 GB RAM or more and 20 GB free disk; a domain pointing at your
public IP and TCP ports 80 and 443 forwarded from your router to this PC (see [dns.md](dns.md) for port
forwarding). Docker Desktop is free for personal use and small organisations; larger ones should check
[Docker's terms](https://www.docker.com/pricing/). Docker Desktop is not for Windows Server; there, use the
native Windows install from the Windows guide.

1. **Install WSL 2 and Docker Desktop.** In **PowerShell as Administrator**, run `wsl --install` and restart
   when asked. Then install [Docker Desktop](https://www.docker.com/products/docker-desktop/), keeping
   **Use WSL 2 instead of Hyper-V** ticked. Start it, wait for **Engine running**, and in
   **Settings → General** tick **Start Docker Desktop when you sign in**. Check with
   `docker compose version` in PowerShell.
2. **Get EvE Conduit** with [Git for Windows](https://git-scm.com/download/win):
   ```powershell
   git clone https://github.com/EvE-Conduit/Eve-conduit.git C:\EvE-Conduit
   cd C:\EvE-Conduit
   ```
3. **Register the EVE application** as in [Step 6](#step-6-register-your-site-with-eve-online).
4. **Run the installer** in **Git Bash** (installed with Git for Windows): open Git Bash in
   `C:\EvE-Conduit` and run `./deploy/docker/install.sh`, as in [Step 8](#step-8-run-the-installer).
   Or configure by hand: `copy .env.example .env`, `notepad .env`, and fill in the Required values as in
   [Doing the installer's work by hand](#doing-the-installers-work-by-hand). Random values in PowerShell:
   ```powershell
   $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
   $b = New-Object byte[] 48; $rng.GetBytes($b); "CONDUIT_SECRET_KEY=" + ([Convert]::ToBase64String($b) -replace '[^A-Za-z0-9]', '')
   $b = New-Object byte[] 24; $rng.GetBytes($b); "POSTGRES_PASSWORD=" + ([Convert]::ToBase64String($b) -replace '[^A-Za-z0-9]', '')
   $b = New-Object byte[] 32; $rng.GetBytes($b); "CONDUIT_TOKEN_KEY=" + [Convert]::ToBase64String($b).Replace('+', '-').Replace('/', '_')
   ```
   then `docker compose up -d --build` and `docker compose logs web | Select-String "setup code"`.
5. **Let the internet reach it.** Forward TCP 80 and 443 on your router to this PC's local IP address.
   Docker Desktop normally adds the Windows Firewall rules itself; if the site isn't reachable from outside,
   add one in an Administrator PowerShell:
   ```powershell
   New-NetFirewallRule -DisplayName "EvE Conduit HTTP/HTTPS" -Direction Inbound -Protocol TCP -LocalPort 80,443 -Action Allow
   ```
6. **Keep it running.** In **Settings → System → Power** set *Sleep* to **Never** when plugged in. Under
   **Windows Update → Advanced options** set active hours so restarts happen at night. Docker Desktop only
   runs while a user is signed in, so lock the screen rather than signing out, or turn on automatic sign-in
   for that account. After a reboot the containers come back once Docker Desktop has started.

Day to day, backups and updates use the same commands, run in PowerShell in `C:\EvE-Conduit`. For the date
in a backup file name, use `$(Get-Date -Format yyyy-MM-dd)`.

---

## Glossary

- **A record:** a line in DNS that says "this name lives at this IP address".
- **Callback URL:** the address on your site that CCP's login sends people back to after they sign in.
- **Client ID / Secret Key:** the two keys CCP gives your site. The Client ID is not secret; the Secret Key is.
- **Container:** a sealed box Docker runs a program in, with everything it needs.
- **DNS:** the internet's address book that turns names into IP addresses.
- **Docker:** the program that runs the containers. **Docker Compose** starts all of EvE Conduit's containers together.
- **Domain / subdomain:** a name like `yourcorp.com`; `auth.yourcorp.com` is a subdomain of it.
- **HTTPS / certificate:** the padlock in the browser. The certificate comes free from Let's Encrypt.
- **IP address:** the numeric address of a computer on the internet, like `203.0.113.7`.
- **Port:** a numbered door on the server. Websites use 80 (HTTP) and 443 (HTTPS); SSH uses 22.
- **root:** the Linux user with full rights.
- **Setup code:** a one-time password that makes the first person who enters it the site's administrator.
- **SSH:** the way you type commands into a server from your own computer.
- **Terminal:** the window you type commands into (PowerShell on Windows, Terminal on a Mac).
