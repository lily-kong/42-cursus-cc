*This project has been created as part of the 42 curriculum by yakong.*

# Born2beRoot

![Debian](https://img.shields.io/badge/OS-Debian-A81D33?logo=debian&logoColor=white)
![VirtualBox](https://img.shields.io/badge/VM-VirtualBox-183A61?logo=virtualbox&logoColor=white)
![LUKS + LVM](https://img.shields.io/badge/Disk-LUKS%20%2B%20LVM-4B5563)
![Bash](https://img.shields.io/badge/Script-Bash-4EAA25?logo=gnubash&logoColor=white)
![Bonus](https://img.shields.io/badge/Bonus-Partitions%20%7C%20WordPress%20%7C%20Fail2Ban-F59E0B)

## Contents

| | Section | Covers |
| --- | --- | --- |
| 📖 | [Description](#-description) | Goal and configuration at a glance |
| 🧭 | [Project Description](#-project-description) | Virtual machine, OS choice, design choices, comparisons |
| 🚀 | [Instructions](#-instructions) | Defense walkthrough, in evaluation-sheet order |
| ⭐ | [Bonus](#-bonus) | What each bonus proves and how to demo it |
| 📚 | [Resources](#-resources) | References and AI usage |

## 📖 Description

Born2beRoot is a 42 system-administration project: set up a minimal, hardened Debian server in a virtual machine under strict rules, and be able to explain every choice.

| Item | Configuration |
| --- | --- |
| Hypervisor / OS | VirtualBox / Debian (latest stable), no graphical server |
| Hostname | `yakong42` |
| User | `yakong`, groups `sudo` and `user42` |
| Disk | 40 GB, LUKS encryption, LVM (bonus layout) |
| Remote access | SSH on port **4242**, root login disabled |
| Firewall | UFW, active at boot, only 4242 open (+ 80/tcp for the WordPress bonus) |
| MAC | AppArmor, active at boot |
| Policies | Strong password policy, strict sudo rules |
| Monitoring | `monitoring.sh`, broadcast with `wall` at boot and every 10 min (cron) |
| Bonus | Bonus partitions, WordPress (lighttpd + MariaDB + PHP), Fail2Ban |

## 🧭 Project Description

### 💻 Virtual Machine

| Question | Answer |
| --- | --- |
| What is it? | A computer made of software: the hypervisor gives the guest OS a virtual CPU, RAM, disk and network card, all taken from the host. |
| How does it work? | VirtualBox is a **type-2 hypervisor** (it runs on top of the host OS). It uses CPU virtualization extensions (Intel VT-x / AMD-V) to run guest code at near-native speed while keeping the guest isolated. |
| Why use one? | Isolation (a broken server can't harm the host), several OSes on one machine, easy copies and snapshots, a safe place to learn and test. |

### 🐧 Operating System Choice

I chose **Debian**.

|  | Debian | Rocky Linux |
| --- | --- | --- |
| Pros | Very stable, simple minimal install, large community and docs, APT, 100% free software | Binary-compatible with RHEL (the enterprise standard), SELinux enforcing by default, ~10-year support per release |
| Cons | Older package versions, shorter support (~5 years with LTS) | Harder for beginners, SELinux is complex, smaller community docs |

**Why Debian:** the subject recommends it for beginners. Its minimal, transparent install let me focus on how Linux works, and I share the GNU free-software philosophy behind it.

### 🏗️ Main Design Choices

#### 1. Partitioning

`/boot` stays unencrypted (the bootloader must read the kernel). Everything else is in one **LUKS**-encrypted partition that holds an **LVM** volume group.

| Device | Type | Size | Mount | Purpose |
| --- | --- | --- | --- | --- |
| sda1 | Primary | 476 MB | `/boot` | Kernel and bootloader |
| sda2 | Extended | 1 KB | n/a | Container for sda5 |
| sda5 | Logical, LUKS | 39.5 GB | n/a | Encrypted container that becomes the LVM physical volume |
| root | LV | 9.3 GB | `/` | System and programs |
| swap | LV | 2.1 GB | `[SWAP]` | Virtual memory |
| home | LV | 4.7 GB | `/home` | User files |
| var | LV | 2.8 GB | `/var` | Variable data (packages, database) |
| srv | LV | 2.8 GB | `/srv` | Data served by services |
| tmp | LV | 2.8 GB | `/tmp` | Temporary files |
| var-log | LV | 3.7 GB | `/var/log` | Logs |

- **LUKS** encrypts data at rest: without the passphrase asked at boot, the disk can't be read.
- **LVM** stacks storage in 3 layers: `PV` (the encrypted partition), then `VG` (a storage pool), then `LV` (flexible "partitions"). An LV can be resized or added later without repartitioning.
- **Separate LVs** mean a full `/var/log` or `/tmp` cannot fill `/` and crash the system.

#### 2. Security Policies

| Area | Policy | Configured in |
| --- | --- | --- |
| Passwords | Expire every 30 days, min 2 days between changes, warning 7 days before; ≥10 chars with upper, lower and digit; ≤3 identical in a row; no username; ≥7 new chars | `/etc/login.defs`, `/etc/pam.d/common-password` |
| Sudo | 3 tries, custom error message, full I/O logging, TTY required, restricted PATH | `/etc/sudoers.d/sudo_config` |
| SSH | Port 4242, no root login | `/etc/ssh/sshd_config` |
| Firewall | Deny incoming by default, allow 4242 only (+ 80/tcp for the WordPress bonus) | UFW |
| MAC | AppArmor profiles enforced at boot | AppArmor |
| Brute force (bonus) | Ban IPs after repeated SSH failures | Fail2Ban |

#### 3. User Management

- `root` is for administration only. It is never used for daily work and cannot log in over SSH.
- `yakong` is the daily user, in `sudo` (admin rights through sudo) and `user42` (required by the subject).
- After the policy was applied, every account's password was changed, root included.

#### 4. Services

| Service | Role | At boot |
| --- | --- | --- |
| ssh | Encrypted remote access (port 4242) | ✅ |
| ufw | Firewall | ✅ |
| apparmor | Mandatory access control | ✅ |
| cron | Runs `monitoring.sh` | ✅ |
| sudo | Controlled privilege escalation (a program, not a daemon) | — |
| lighttpd, mariadb, PHP | WordPress stack (bonus) | ✅ |
| fail2ban | SSH brute-force protection (bonus) | ✅ |

### ⚖️ Comparisons

#### Debian vs Rocky Linux

|  | Debian | Rocky Linux |
| --- | --- | --- |
| Origin | Community project (since 1993) | RHEL rebuild (since 2021, after CentOS became Stream) |
| Packages | `.deb` with APT / dpkg | `.rpm` with DNF / rpm |
| MAC | AppArmor | SELinux |
| Firewall | UFW (common choice) | firewalld |
| Target | General purpose: servers and desktops | Enterprise servers |

#### apt vs aptitude

Both are front-ends to `dpkg`, the low-level tool that installs `.deb` files.

|  | apt | aptitude |
| --- | --- | --- |
| Interface | Command line | Command line + interactive text UI |
| Dependency conflict | Stops and reports | Proposes alternative solutions |
| Unused dependencies | Removed with `apt autoremove` | Removed automatically |
| Installed by default | Yes | No |
| Best for | Daily use and scripts | Untangling complex dependency problems |

#### AppArmor vs SELinux

Both are Linux Security Modules that implement **Mandatory Access Control (MAC)**: a process can only touch what its policy allows, even when it runs as root. If a program is compromised, the damage stays limited.

|  | AppArmor | SELinux |
| --- | --- | --- |
| Model | Per-program profiles based on **file paths** | **Labels** (security contexts) on every file and process |
| Modes | enforce / complain | enforcing / permissive / disabled |
| Difficulty | Easy to read and write | Very fine-grained, but complex |
| Check | `sudo aa-status` | `getenforce` |
| Default on | Debian, Ubuntu | Rocky, RHEL, Fedora |

#### UFW vs firewalld

Both are front-ends to the kernel firewall (netfilter, through iptables or nftables).

|  | UFW | firewalld |
| --- | --- | --- |
| Model | Simple allow/deny rules | Zones (a trust level per interface) + services |
| Changes | Applied by reloading rules | Runtime vs permanent config, applied live |
| Example | `ufw allow 4242` | `firewall-cmd --permanent --add-port=4242/tcp` |
| Default on | Debian, Ubuntu | Rocky, RHEL, Fedora |

#### VirtualBox vs UTM

|  | VirtualBox | UTM |
| --- | --- | --- |
| Host | Windows, Linux, macOS | macOS (and iOS) |
| Engine | Its own type-2 hypervisor | QEMU / Apple Virtualization framework |
| Apple Silicon | ARM guests only (v7.1+) | Native ARM, plus x86 emulation (slow) |
| Disk file | `.vdi` | `.qcow2` |
| In this project | Required | Only if VirtualBox can't be used |

## 🚀 Instructions

The steps follow the order of the evaluation sheet. Commands run inside the VM unless marked **(host)**.

| Box | Meaning |
| --- | --- |
| **Note** (blue) | What to explain to the evaluator |
| **Important** (purple) | A rule that can end the evaluation |
| **Warning** (yellow) | A common pitfall during the demo |

### 🔏 0. Before Starting: Signature and Snapshots

```bash
# (host) the signature must match the VM disk
sha1sum /home/yakong/42/born2beroot/virtualbox/born2beroot.vdi | cut -d' ' -f1 | diff - signature.txt && echo "Signature OK"
# (host) no snapshot may exist
VBoxManage snapshot born2beroot list    # → This machine does not have any snapshots
```

> [!IMPORTANT]
> - The VM must be powered off before the defense starts.
> - Booting changes the `.vdi`. Evaluate on a **copy** (e.g. in `/tmp`) or on a cold snapshot that is deleted at the end, so the signature stays valid for the next evaluation.

### 🖥️ 1. Simple Setup

Boot: enter the LUKS passphrase, then log in as `yakong` (not root).

| Check | Command | Expected |
| --- | --- | --- |
| No GUI | `systemctl get-default` | `multi-user.target` |
| OS | `head -n 2 /etc/os-release` | `Debian GNU/Linux …` |
| AppArmor | `sudo aa-status` | `apparmor module is loaded.` |
| UFW | `sudo ufw status` | `Status: active` |
| SSH | `sudo systemctl status ssh` | `active (running)` |

### 👥 2. Users and Password Policy

| Task | Command |
| --- | --- |
| Check yakong's groups | `groups yakong` (must include `sudo user42`) |
| Create a user | `sudo adduser evaluser` |
| Create a group | `sudo groupadd evaluating` |
| Add the user to it | `sudo usermod -aG evaluating evaluser` |
| Verify | `getent group evaluating` |
| Check password ageing | `sudo chage -l evaluser` |

**The two modified files:**

`/etc/login.defs` sets password ageing:

```text
PASS_MAX_DAYS   30
PASS_MIN_DAYS   2
PASS_WARN_AGE   7
```

> [!IMPORTANT]
> `login.defs` does not change existing accounts. Root and yakong were updated with `sudo chage -M 30 -m 2 -W 7 <user>`.

`/etc/pam.d/common-password` sets complexity (package `libpam-pwquality`):

```text
password requisite pam_pwquality.so retry=3 minlen=10 ucredit=-1 lcredit=-1 dcredit=-1 maxrepeat=3 reject_username difok=7 enforce_for_root
```

| Option | Rule |
| --- | --- |
| `minlen=10` | At least 10 characters |
| `ucredit` / `lcredit` / `dcredit` `=-1` | At least 1 uppercase / lowercase / digit |
| `maxrepeat=3` | At most 3 identical consecutive characters |
| `reject_username` | Must not contain the username |
| `difok=7` | At least 7 characters not in the old password |
| `enforce_for_root` | The rules also apply to root |

`difok` is never checked for root, because root is not asked for the old password. That matches the subject's exception.

> [!NOTE]
> **Explain: why this policy?**
>
> | Advantages | Disadvantages |
> | --- | --- |
> | Resists brute-force and dictionary attacks | Hard to remember, so users may write passwords down |
> | Expiry limits how long a leaked password stays useful | Forced changes lead to predictable patterns (`Pass1!` → `Pass2!`); NIST SP 800-63B now advises against periodic expiry |
> | Minimum age stops users from cycling straight back to their old password | Minimum age blocks an urgent change after a leak (root must step in) |
> | Applies to everyone, root included | More lockouts and resets to handle |

### 💽 3. Hostname and Partitions

| Task | Command |
| --- | --- |
| Show hostname | `hostnamectl` (should be `yakong42`) |
| Change it | `sudo hostnamectl set-hostname <login>42`, then edit the `127.0.1.1` line in `/etc/hosts` |
| Apply | `sudo reboot`, then `hostnamectl` |
| Restore | Same steps with `yakong42` |
| Show partitions | `lsblk` (compare with the subject's **bonus** example) |
| LVM details | `sudo pvs`, `sudo vgs`, `sudo lvs` |

> [!NOTE]
> **Explain: LVM.** See [Partitioning](#1-partitioning): PV → VG → LV, inside LUKS.

### 🛡️ 4. Sudo

| Task | Command |
| --- | --- |
| Installed | `dpkg -s sudo` |
| Add the new user to sudo | `sudo usermod -aG sudo evaluser`, then `getent group sudo` |
| Show the rules | `sudo cat /etc/sudoers.d/sudo_config` |
| Log folder exists | `sudo ls /var/log/sudo` |
| Command history | `sudo tail /var/log/sudo/sudo_config` |
| Log is updated | Run any sudo command, then repeat the previous line |
| Recorded I/O sessions | `sudo sudoreplay -l` |

`/etc/sudoers.d/sudo_config` (always edit with `sudo visudo -f`, which checks the syntax):

```text
Defaults  passwd_tries=3                       # 3 attempts max
Defaults  badpass_message="..."                # custom wrong-password message
Defaults  logfile="/var/log/sudo/sudo_config"  # one line per command
Defaults  log_input, log_output                # record keyboard input and screen output
Defaults  iolog_dir="/var/log/sudo"            # where I/O sessions are stored
Defaults  requiretty                           # sudo only from a real terminal
Defaults  secure_path="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/snap/bin"
```

> [!NOTE]
> **Explain: sudo.** It lets an authorized user run one command as root (or as another user) with **their own** password.
> - Value: no shared root password, least privilege, every action is traced to a person, and rights are revoked by removing the user from the group.
> - Examples: `sudo apt update` (needs root); `sudo -u evaluser whoami` prints `evaluser`.
> - `secure_path` stops a fake `ls` placed earlier in a user's PATH from running as root. `requiretty` blocks sudo from scripts with no terminal.

### 🧱 5. UFW

| Task | Command | Expected |
| --- | --- | --- |
| Installed and active | `sudo ufw status verbose` | `Status: active`, `deny (incoming)` |
| List rules | `sudo ufw status numbered` | `4242` (+ `80/tcp` for the bonus) |
| Add 8080 | `sudo ufw allow 8080` | Rule listed |
| Delete 8080 | `sudo ufw delete allow 8080` | Both the IPv4 and IPv6 rules are removed |

> [!NOTE]
> **Explain: UFW** ("Uncomplicated Firewall") is a simple front-end to the kernel firewall. Incoming traffic is denied by default, so only ports opened on purpose can be reached, which shrinks the attack surface.

### 🔐 6. SSH

`/etc/ssh/sshd_config`:

```text
Port 4242
PermitRootLogin no
```

| Task | Command | Expected |
| --- | --- | --- |
| Running | `sudo systemctl status ssh` | `active (running)` |
| Port 4242 only | `sudo ss -tlnp \| grep sshd` | Only `:4242` |
| Log in as the new user **(host)** | `ssh evaluser@localhost -p 4242` | Shell on `yakong42` |
| Root refused **(host)** | `ssh root@localhost -p 4242` | `Permission denied` |

VirtualBox NAT forwards host port 4242 to guest port 4242.

> [!WARNING]
> Failed logins, including the root test, count for Fail2Ban. See [Fail2Ban](#-3-fail2ban-free-choice-service).

> [!NOTE]
> **Explain: SSH** (Secure Shell) gives an encrypted remote terminal: keys are exchanged first, then the whole session is encrypted. Authentication uses a password or a key. It replaces plain-text tools like telnet. A non-default port avoids most automated scans. Banning root login forces an attacker to guess both a username and a password, and keeps admin actions traceable through sudo.

### 📊 7. Monitoring Script

`/usr/local/bin/monitoring.sh` (bash) runs from **root's** crontab (`sudo crontab -u root -e`), so `wall` and `journalctl` work without sudo:

```cron
@reboot      /usr/local/bin/monitoring.sh
*/10 * * * * /usr/local/bin/monitoring.sh
# min hour day month weekday
```

- `@reboot` runs it once at startup.
- `*/10` runs it every 10 minutes, aligned on the clock (xx:00, xx:10, …).

> [!NOTE]
> **Explain: cron** is a daemon that checks every minute for scheduled commands. Each user has their own crontab.

| Output line | Source |
| --- | --- |
| Architecture | `uname -a` |
| Physical CPU / vCPU | `lscpu` (`Socket(s)`) / `nproc` |
| Memory usage | `free --mega` (used / total, %) |
| Disk usage | `df -m`, summed over `/dev/mapper/*` (the LVM volumes) |
| CPU load | `vmstat 1 2`: 100 − idle |
| Last boot | `uptime -s` |
| LVM use | Does `lsblk` show any `lvm` device? |
| TCP connections | `ss -Htan state established` |
| User log | `users \| wc -w` |
| Network | `hostname -I` (IPv4), `ip link` (MAC) |
| Sudo | `journalctl _COMM=sudo`, counting lines with `COMMAND=` |

| Defense task | How |
| --- | --- |
| Run it by hand | `sudo /usr/local/bin/monitoring.sh` |
| Run every minute | In root's crontab, change `*/10` to `*` |
| Show dynamic values | Open a 2nd SSH session (User log and TCP go up by 1), run a sudo command (Sudo goes up by 1) |
| Stop it at startup without editing the script | `sudo systemctl disable cron`, then `sudo reboot` (undo with `sudo systemctl enable cron`) |
| Prove the script is unchanged | `ls -l` and `sha1sum` on the script before and after the reboot: both must be identical |

<details>
<summary><b>monitoring.sh</b> (click to expand)</summary>

```bash
#!/bin/bash

#       SYSTEM INFO
# ARCH
arch=$(uname -a)

# CPU
cpu_phys=$(lscpu | grep "Socket(s)" | cut -d ':' -f2 | xargs)
cpu_virt=$(nproc)

# RAM
ram_total=$(free --mega | awk '$1 == "Mem:" {print $2 "MB"}')
ram_used=$(free --mega | awk '$1 == "Mem:" {print $3}')
ram_pct=$(free --mega | awk '$1 == "Mem:" {printf("%.2f%%\n", $3/$2*100)}')

# DISK
disk_total=$(df -m | grep "/dev/mapper" | awk '{total += $2/1024} END {printf("%.1fGb\n", total)}')
disk_used=$(df -m | grep "/dev/mapper" | awk '{used += $3} END {print used}')
disk_pct=$(df -m | grep "/dev/mapper" | awk '{total += $2} {used += $3} END {printf("%d%%\n", used/total*100)}')

# CPU LOAD
cpu_usage=$(vmstat 1 2 | tail -1 | awk '{printf("%.1f%%", 100 - $15)}')

# LAST BOOT
last_boot=$(uptime -s | awk '{print $1 " " $2}')

# LVM USE
lvm_use=$(
        if (( $(lsblk | grep -c "lvm") > 0 )); then
                echo yes
        else
                echo no
        fi
)

# TCP CONNECTIONS
tcp_conns=$(ss -Htan state established | wc -l)

# USER LOG
user_log=$(users | wc -w)

# NETWORK
ip_addr=$(hostname -I)
mac_addr=$(ip link | grep "link/ether" | awk '{print $2}')

# SUDO
sudo_cmnd=$(journalctl --no-pager _COMM=sudo | grep -c "COMMAND=")


#       WRITE ALL
wall "
  ===== SYSTEM MONITORING =====

  #Architecture:        $arch
  #Physical CPU:        $cpu_phys
  #vCPU:                $cpu_virt
  #Memory Usage:        $ram_used/$ram_total ($ram_pct)
  #Disk Usage:          $disk_used/$disk_total ($disk_pct)
  #CPU load:            $cpu_usage
  #Last boot:           $last_boot
  #LVM use:             $lvm_use
  #TCP Connections:     $tcp_conns ESTABLISHED
  #User log:            $user_log
  #Network:             IP $ip_addr ($mac_addr)
  #Sudo:                $sudo_cmnd cmd

  ==============================
"
```

</details>

## ⭐ Bonus

> [!IMPORTANT]
> The bonus is graded only if the mandatory part is **perfect**.

| Bonus | Pts | What it proves I learned | Quick proof |
| --- | --- | --- | --- |
| 💽 Partitions | 2 | Planning a disk layout by role; LUKS and LVM in practice | `lsblk` |
| 🌐 WordPress | 2 | Building a web stack from separate services; ports and firewall | Open `http://localhost:8080` on the host |
| 🚫 Fail2Ban | 1 | Log-based intrusion prevention; layered security | `sudo fail2ban-client status sshd` |

### 💽 1. Partitions

**Goal:** give each part of the filesystem its own LV, so that no single directory can fill the whole disk. The layout is in [Partitioning](#1-partitioning).

| Demo step | Command | Shows |
| --- | --- | --- |
| Layout | `lsblk` | Same structure as the subject's bonus example, inside `sda5_crypt` |
| Pool | `sudo vgs` / `sudo lvs` | VG size, free space, each LV |
| Mounted | `df -h` | Every LV mounted where expected |

> [!NOTE]
> **Be ready to explain:**
> - Why each LV is separate: logs can't fill `/`; `/tmp` can be cleaned or restricted; `/home` survives an OS reinstall; `/srv` keeps service data apart.
> - How to grow one live: `sudo lvextend -r -L +1G <vg>/home` (`-r` also resizes the filesystem).

### 🌐 2. WordPress (lighttpd + MariaDB + PHP)

**Goal:** run a dynamic website using only the services the subject allows (no NGINX or Apache2).

```text
Browser ── host:8080 ──(VirtualBox NAT)── guest:80 ── lighttpd ──FastCGI── PHP ── MariaDB
```

| Service | Role |
| --- | --- |
| lighttpd | Lightweight, event-driven web server: receives HTTP requests and serves files |
| PHP (FastCGI) | Runs the WordPress code and builds each page |
| MariaDB | Stores posts, users and settings (dedicated DB user, rights on the WordPress database only) |
| WordPress | CMS; connection settings in `wp-config.php` |

| Demo step | Command / action | Shows |
| --- | --- | --- |
| Services up | `systemctl is-active lighttpd mariadb`, `php -v` | `active`, PHP version |
| No forbidden server | `dpkg -l \| grep -E "nginx\|apache2"` | Empty output |
| Firewall | `sudo ufw status` | Port 80/tcp allowed |
| Site works **(host)** | Open `http://localhost:8080`, log in to `/wp-admin` | WordPress dashboard |
| Data is really in the database | Publish a post, then `sudo mariadb -e "SELECT post_title FROM wp_database.wp_posts ORDER BY ID DESC LIMIT 1;"` | The new title |

> [!NOTE]
> **Be ready to explain:** the path of one request through the diagram above, why lighttpd fits a small server, and why the database user has only the rights it needs.

### 🚫 3. Fail2Ban (free-choice service)

**Why it's useful:** SSH is the server's exposed door, and bots constantly try passwords against it. Fail2Ban reads the logs and temporarily bans IPs that fail too often. UFW decides **which ports** are open; Fail2Ban decides **who** may keep using them.

`/etc/fail2ban/jail.local`:

```ini
[sshd]
enabled  = true
port     = 4242
backend  = systemd
filter   = sshd
maxretry = 3
findtime = 10m
bantime  = 10m
```

| Option | Meaning |
| --- | --- |
| `port = 4242` | The default jail watches port 22, which this server doesn't use |
| `backend = systemd` | Debian logs SSH to journald |
| `filter = sshd` | Regex rules in `/etc/fail2ban/filter.d/sshd.conf` that recognize failed logins |
| `maxretry` / `findtime` | Ban after 3 failures within 10 minutes |
| `bantime` | Length of the ban |

| Demo step | Command | Shows |
| --- | --- | --- |
| Running at boot | `sudo systemctl is-enabled fail2ban && sudo systemctl is-active fail2ban` | `enabled`, `active` |
| Jail status | `sudo fail2ban-client status sshd` | `Currently banned: 0` |
| Trigger **(host)** | `ssh evaluser@localhost -p 4242` with a wrong password, 3 times | Next connection is closed or times out |
| See the ban (VM console) | `sudo fail2ban-client status sshd` | `Banned IP list: 10.0.2.2` |
| Unban (VM console) | `sudo fail2ban-client set sshd unbanip 10.0.2.2` | SSH works again |

> [!WARNING]
> Under VirtualBox NAT, every host connection arrives from `10.0.2.2`, so a ban blocks the evaluator's SSH as well. Run the last two steps from the VM console. The root-login test in [SSH](#-6-ssh) also counts as failures.

## 📚 Resources

- [Debian Administrator's Handbook / docs](https://www.debian.org/doc/)
- [Rocky Linux documentation](https://docs.rockylinux.org/)
- [Linux man pages](https://man7.org/linux/man-pages/): `sudoers(5)`, `pam_pwquality(8)`, `login.defs(5)`, `crontab(5)`, `sshd_config(5)`
- [UFW manual](https://manpages.debian.org/ufw)
- [AppArmor](https://apparmor.net/) · [SELinux Project](https://selinuxproject.org/)
- [LVM2](https://sourceware.org/lvm2/) · [Arch Wiki: LVM, dm-crypt](https://wiki.archlinux.org/)
- [VirtualBox manual](https://www.virtualbox.org/manual/) · [UTM docs](https://docs.getutm.app/)
- [Fail2Ban](https://github.com/fail2ban/fail2ban)
- [NIST SP 800-63B: password guidelines](https://pages.nist.gov/800-63-4/sp800-63b.html)

### 🤖 AI Usage

AI tools (ChatGPT, Claude) were used as a learning and writing aid, not to replace hands-on work.

- **Used for:** explaining concepts (LVM, MAC, PAM, cron, sudo options); comparing Debian/Rocky, AppArmor/SELinux, UFW/firewalld and VirtualBox/UTM; structuring and proofreading this README.
- **Not used for:** installing, configuring or testing the VM. I did all of that myself and checked every setting on the machine.
- Every AI explanation was checked against the man pages and documentation above, so that I can explain and reproduce it during the defense.
