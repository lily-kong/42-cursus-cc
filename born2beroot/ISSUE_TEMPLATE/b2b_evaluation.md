---
name: Born2beRoot evaluation
about: Checklist for one Born2beRoot evaluation. Delete the issue when you finish.
title: "B2B evaluation: <login>"
labels: []
---

# Born2beRoot evaluation

> [!IMPORTANT]
> **One issue = one evaluation.** When you finish, **delete** this issue (right sidebar → **Delete issue**). Closing it is not enough.

> [!NOTE]
> **How to read each step**
> - Tick the box only when the step **passes**.
> - The line starting with **→** is the expected result.
> - ![HOST][host] run on the host (where VirtualBox runs). No badge = run inside the VM.
> - ![ASK][ask] ask the student to explain. Expect a clear answer in their own words.
> - ![GRADE 0][g0] if it fails, the evaluation ends with grade 0.
> - ![EXTRA][extra] good practice only. Never changes the grade.

<details>
<summary><b>Placeholders</b>: replace every <code>&lt; &gt;</code> value (click to open)</summary>

| Placeholder | Value |
| --- | --- |
| `<login>` | student's login |
| `<your_login>` | your login |
| `<repo_url>` | student's repository |
| `<vm_name>` | VM name in VirtualBox |
| `<vdi_path>` | full path of the VM disk file |
| `<new_user>` | the user you create (for example `evaltest`) |
| `<host_port>` | host port forwarded to 4242 |
| `<web_port>` | host port forwarded to the website |
| `<script_path>` | path of monitoring.sh |
| `<log_file>` | sudo log file |
| `<wp_path>` | WordPress folder (often `/var/www/html`) |
| `<db_name>`, `<wp_user>` | values in wp-config.php |
| `<service>` | free-choice service |
| `<banned_ip>` | IP shown as banned |

Commands are for **Debian**. Where **Rocky** is different, its command is given too. If the student's setup uses another file or path, ask them to show the equivalent.

</details>

---

## ✅ Mandatory part

> [!CAUTION]
> **Any failed step ends the evaluation.** Use the matching flag on the intra.

### 0 · Preliminaries

- [ ] **1 · Student is present**
  → The student (or the whole group) is here.
- [ ] **2 · Clone into an empty folder** ![HOST][host] ![GRADE 0][g0]
  `mkdir /tmp/b2b && cd /tmp/b2b && git clone <repo_url> .`
  → The clone works. The repository belongs to the student.
- [ ] **3 · No fake aliases** ![HOST][host]
  `alias` then `type git sha1sum diff`
  → No alias or function replaces git, sha1sum or diff. If results are faked, use the **Cheat** flag.
- [ ] **4 · Expected files only** ![HOST][host] ![GRADE 0][g0]
  `ls -a`
  → `README.md` and `signature.txt` at the root. No VM disk file in the repository.

### 1 · README

- [ ] **5 · First line** ![HOST][host]
  `head -n 1 README.md`
  → Exactly (`*` means italics): `*This project has been created as part of the 42 curriculum by <login>.*`
- [ ] **6 · Required sections** ![HOST][host]
  → **Description**, **Instructions**, **Resources** (with AI usage), and **Project description** with OS choice (pros and cons) and design choices (partitioning, security policies, user management, services).
- [ ] **7 · Required comparisons** ![HOST][host]
  → All 4: **Debian vs Rocky**, **AppArmor vs SELinux**, **UFW vs firewalld**, **VirtualBox vs UTM**.

### 2 · Signature and VM

- [ ] **8 · Signature file** ![HOST][host] ![GRADE 0][g0]
  `cat signature.txt`
  → One SHA-1 hash: 40 characters, only `0–9` and `a–f`.
- [ ] **9 · VM is turned off** ![HOST][host]
  `VBoxManage list runningvms`
  → The student's VM is **not** listed. Do not accept a running VM.
- [ ] **10 · Signature matches the disk** ![HOST][host] ![GRADE 0][g0]
  Ask where the disk file is, then run in the cloned folder:
  ```bash
  sha1sum <vdi_path> | cut -d' ' -f1 | diff - signature.txt && echo SAME
  ```
  → Prints `SAME`. *(UTM: use `shasum` on the `.qcow2` file.)*
- [ ] **11 · No snapshots** ![HOST][host]
  `VBoxManage snapshot <vm_name> list`
  → `This machine does not have any snapshots`
- [ ] **12 · Protect the original disk** ![HOST][host]
  **Before starting the VM**, take a snapshot (delete it at step 93) **or** copy the disk file and boot the copy.
  → The original disk will not change. **Do not start the VM until this is done.**
- [ ] **13 · VM starts**
  → The VM boots.

### 3 · Project overview

- [ ] **14 · Virtual machines** ![ASK][ask]
  How does a VM work? What is it for?
- [ ] **15 · OS choice** ![ASK][ask]
  Why this OS? What are the basic differences between Debian and Rocky?
- [ ] **16 · OS-specific questions** ![ASK][ask]
  Debian: apt vs aptitude, and what AppArmor is. Rocky: what SELinux and DNF are.

### 4 · Simple setup

- [ ] **17 · Password at boot**
  → Asks for the disk encryption password before the system starts.
- [ ] **18 · No graphical environment** ![GRADE 0][g0]
  ```bash
  systemctl get-default
  dpkg -l | grep -Ei "xorg|xserver|wayland"   # Rocky: rpm -qa | grep -Ei "xorg|wayland"
  ```
  → `multi-user.target`, and the grep prints **nothing**.
- [ ] **19 · Log in as a normal user**
  The student logs in, then runs `whoami`.
  → Prints the student's login, **not** `root`.
- [ ] **20 · Student's password follows the rules**
  Watch them type it and ask which rules it follows. **Do not ask to see it.**
  → At least 10 characters, with uppercase, lowercase and a digit.
- [ ] **21 · Firewall is running**
  `sudo ufw status` (Rocky: `sudo firewall-cmd --state`)
  → `Status: active` (Rocky: `running`)
- [ ] **22 · SSH is running**
  `sudo systemctl status ssh` (Rocky: `sshd`)
  → `active (running)`
- [ ] **23 · OS is Debian or Rocky**
  `cat /etc/os-release`
  → Debian or Rocky, **latest stable** (not testing or unstable). *(December 2026: Debian 13 "trixie".)*
- [ ] **24 · AppArmor / SELinux is running**
  `sudo aa-status` (Rocky: `getenforce`)
  → `apparmor module is loaded.` with profiles in **enforce** mode (Rocky: `Enforcing`)

### 5 · User step 1

- [ ] **25 · Student's user and groups**
  `groups <login>`
  → Includes **`sudo`** and **`user42`**.
- [ ] **26 · Password ageing: student's user**
  `sudo chage -l <login>`
  → Maximum **30**, Minimum **2**, Warning **7**. *(`/etc/login.defs` only applies to new users. Older users need `chage`.)*
- [ ] **27 · Password ageing: default**
  `grep -E "^PASS_(MAX|MIN|WARN)" /etc/login.defs`
  → `PASS_MAX_DAYS 30`, `PASS_MIN_DAYS 2`, `PASS_WARN_AGE 7`
- [ ] **28 · Password quality rules**
  Ask to see the file. Usually `grep pam_pwquality /etc/pam.d/common-password` or `cat /etc/security/pwquality.conf`.
  → `minlen=10` `ucredit=-1` `lcredit=-1` `dcredit=-1` `maxrepeat=3` `reject_username` `difok=7` `enforce_for_root` *(1 or 2 modified files is normal.)*
- [ ] **29 · Create a new user**
  `sudo adduser <new_user>` (Rocky: `sudo useradd <new_user>`, then `sudo passwd <new_user>`)
  → Asks for a password.
- [ ] **30 · Weak passwords are refused**
  Try one by one: `abc12345` (too short), `abcdefgh12` (no uppercase), `Aaaaa12345` (5 in a row), `X<new_user>12` (contains the user name).
  → **Each one is refused.** *(After 3 refusals, adduser may ask `Try again? [y/N]`. Answer `y`.)*
- [ ] **31 · A good password is accepted**
  Type your own password that follows all rules.
  → The user is created.
- [ ] **32 · New user gets the ageing rules**
  `sudo chage -l <new_user>`
  → Maximum **30**, Minimum **2**, Warning **7**.
- [ ] **33 · Explain the setup** ![ASK][ask]
  How were the rules set up? The student shows each modified file and explains each setting.

### 6 · User step 2

- [ ] **34 · Create the group `evaluating`**
  The student runs:
  ```bash
  sudo groupadd evaluating
  sudo usermod -aG evaluating <new_user>
  ```
  → No error.
- [ ] **35 · Check the group**
  `getent group evaluating`
  → The line ends with the new user's name.
- [ ] **36 · Explain the policy** ![ASK][ask]
  What are the advantages of this password policy? What are the pros and cons of how it was set up? **"The subject asks for it" is not an answer.**

### 7 · Hostname and partitions

- [ ] **37 · Hostname format**
  `hostnamectl --static`
  → `<login>42`
- [ ] **38 · Change the hostname**
  ```bash
  sudo hostnamectl set-hostname <your_login>42
  # replace the old name in /etc/hosts (line 127.0.1.1)
  sudo reboot
  ```
  → After the reboot, `hostnamectl --static` prints `<your_login>42`.
- [ ] **39 · Restore the hostname**
  Same steps with `<login>42`.
  → Prints `<login>42`. Fix it before you go on.
- [ ] **40 · Show the partitions**
  Ask how. Usually `lsblk`.
  → Like the subject's example (the **bonus** example if the bonus was done). **At least 2 encrypted LVM partitions.**
- [ ] **41 · Explain LVM** ![ASK][ask]
  What is LVM and how does it work? (physical volume → volume group → logical volume)

### 8 · Sudo

- [ ] **42 · sudo is installed**
  `dpkg -s sudo | grep Status` (Rocky: `rpm -q sudo`)
  → `install ok installed`
- [ ] **43 · Add the new user to sudo**
  The student runs `sudo usermod -aG sudo <new_user>`, then `getent group sudo`.
  → The sudo group lists the new user.
- [ ] **44 · Explain sudo** ![ASK][ask]
  What is sudo for and how does it work? With examples.
- [ ] **45 · Sudo rules**
  Ask to see the rules. Usually `sudo cat /etc/sudoers.d/<file>`.
  → `passwd_tries=3`, `badpass_message`, `log_input` + `log_output`, logs in `/var/log/sudo/`, `requiretty`, `secure_path`
- [ ] **46 · 3 tries and custom message**
  `sudo -k`, then `sudo ls` with a wrong password **3 times**.
  → The custom message shows each time. sudo stops after 3 tries.
- [ ] **47 · Log folder**
  `sudo ls -la /var/log/sudo/`
  → The folder exists, with at least one file.
- [ ] **48 · Command history**
  Ask which file is the log, then `sudo tail <log_file>`.
  → Shows commands run with sudo.
- [ ] **49 · Log updates**
  `sudo whoami`, then `sudo tail -n 3 <log_file>`
  → A **new** entry for `whoami`.
- [ ] **50 · I/O logs** ![EXTRA][extra]
  `sudo sudoreplay -d /var/log/sudo -l`
  → Lists recorded sessions. *(Without `-d`, sudoreplay looks in `/var/log/sudo-io` and fails. That is normal.)*

### 9 · UFW / firewalld

- [ ] **51 · Firewall works**
  `sudo ufw status verbose` (Rocky: `sudo firewall-cmd --list-all`)
  → `Status: active` and `Default: deny (incoming)`
- [ ] **52 · Explain the firewall** ![ASK][ask]
  What is UFW (or firewalld)? Why is it useful?
- [ ] **53 · Rule for port 4242**
  `sudo ufw status numbered` (Rocky: `sudo firewall-cmd --list-ports`)
  → **4242** is allowed. No other port, except bonus ports (for example 80).
- [ ] **54 · Add port 8080**
  `sudo ufw allow 8080`, then `sudo ufw status numbered` (Rocky: `sudo firewall-cmd --add-port=8080/tcp`)
  → 8080 is listed.
- [ ] **55 · Delete port 8080**
  The student deletes it, e.g. `sudo ufw delete allow 8080` (Rocky: `sudo firewall-cmd --remove-port=8080/tcp`)
  → 8080 is gone (both IPv4 and IPv6).

### 10 · SSH

- [ ] **56 · SSH works**
  `sudo systemctl status ssh` (Rocky: `sshd`)
  → `active (running)`
- [ ] **57 · Explain SSH** ![ASK][ask]
  What is SSH? Why is it useful?
- [ ] **58 · Only port 4242**
  ```bash
  sudo ss -tlnp | grep ssh
  sudo sshd -T | grep -E "^(port|permitrootlogin) "
  ```
  → Listens **only on 4242**. Shows `port 4242` and `permitrootlogin no`.
- [ ] **59 · Port forwarding** ![HOST][host]
  `VBoxManage showvminfo <vm_name> | grep -i rule`
  → A host port (`<host_port>`) goes to guest port 4242. *(Bridged network: no rule needed. Connect to the VM's IP instead.)*
- [ ] **60 · Log in with the new user** ![HOST][host]
  `ssh <new_user>@localhost -p <host_port>`
  → Login works.
- [ ] **61 · Root cannot log in** ![HOST][host]
  `ssh root@localhost -p <host_port>`. **Try once only.**
  → `Permission denied` *(With Fail2Ban, failed logins count toward a ban.)*

### 11 · Monitoring script

- [ ] **62 · Record the script state**
  Ask for the path, then `ls -l <script_path>` and `sha1sum <script_path>`.
  → **Paste both outputs in a comment.** You need them at step 70.
- [ ] **63 · Explain the script** ![ASK][ask]
  The student shows the code and explains how it works.
- [ ] **64 · Explain cron** ![ASK][ask]
  What is cron?
- [ ] **65 · Runs every 10 minutes**
  `sudo crontab -u root -l`. Ask how it runs every 10 minutes from server start.
  → An entry runs it every 10 minutes. The student explains how it also runs at startup.
- [ ] **66 · Output is complete**
  Read one message.
  → **12 items:** Architecture, Physical CPU, vCPU, Memory Usage, Disk Usage, CPU load, Last boot, LVM use, TCP Connections, User log, Network (IPv4 + MAC), Sudo. **No error text.**
- [ ] **67 · Every minute**
  The student makes it run every minute.
  → A message every minute.
- [ ] **68 · Values are dynamic**
  Change something: open a 2nd SSH session, run a sudo command, or `fallocate -l 100M ~/test`.
  → The matching values change (User log, TCP, Sudo, Disk).
- [ ] **69 · Stop it without editing the script**
  The student stops it at startup **without changing the script**, then `sudo reboot`.
  → No message after the reboot.
- [ ] **70 · Script is unchanged**
  After the reboot: `ls -l <script_path>` and `sha1sum <script_path>`
  → **Same as step 62:** same place, same rights, same hash.

---

## ⭐ Bonus

> [!WARNING]
> Grade the bonus **only if every mandatory step passed**. Here, a failed step gives **0 points for that bonus**. Go on with the next one.

- [ ] **71 · Mandatory part is perfect**
  → Steps 1–70 all passed. If not, **skip the bonus. Bonus = 0.**

### Bonus 1 · Partitions (2 points)

- [ ] **72 · Partition layout**
  `lsblk`
  → Like the subject's bonus example: `/boot` outside; inside the encrypted partition: root, swap, home, var, srv, tmp, var-log.
- [ ] **73 · Volumes are mounted**
  `df -h`
  → `/`, `/home`, `/var`, `/srv`, `/tmp` and `/var/log` each on its own `/dev/mapper/...` device.
- [ ] **74 · Sizes make sense**
  `lsblk` and `sudo vgs`. Ask the student to explain the sizes.
  → Each size fits its use. No large waste. *(The subject wants sensible sizes, not the example's sizes.)*

### Bonus 2 · WordPress (2 points)

- [ ] **75 · No NGINX or Apache2**
  `dpkg -l | grep -Ei "nginx|apache2"`
  → Prints **nothing**. *(Installing the `php` package can also install Apache2.)*
- [ ] **76 · lighttpd serves the site**
  `sudo ss -tlnp | grep -E ":(80|443) "`
  → Only **lighttpd** listens on port 80.
- [ ] **77 · Services start at boot**
  `systemctl is-enabled lighttpd mariadb` and `systemctl is-active lighttpd mariadb`
  → `enabled` twice, `active` twice.
- [ ] **78 · PHP runs through FastCGI**
  `ls /etc/lighttpd/conf-enabled/` and `dpkg -l | grep -E "php[0-9.]*-(cgi|fpm)"`
  → fastcgi and fastcgi-php are enabled. php-cgi or php-fpm is installed.
- [ ] **79 · Firewall allows the web port**
  `sudo ufw status`
  → Port 80 (or the site's port) is allowed.
- [ ] **80 · Site works** ![HOST][host]
  Open `http://localhost:<web_port>`
  → A working WordPress site, **not** the install page.
- [ ] **81 · Admin works** ![HOST][host]
  Open `http://localhost:<web_port>/wp-admin`. The student logs in.
  → The dashboard opens.
- [ ] **82 · Data goes to MariaDB**
  Find the database name, publish a post, then read it:
  ```bash
  sudo grep DB_NAME <wp_path>/wp-config.php
  sudo mariadb -e "SELECT post_title FROM <db_name>.wp_posts ORDER BY ID DESC LIMIT 1;"
  ```
  → Shows the new post's title. *(Table not found? Check `$table_prefix` in wp-config.php.)*
- [ ] **83 · Database not open to the network** ![EXTRA][extra]
  `sudo ss -tlnp | grep 3306`
  → Only `127.0.0.1`, or nothing. No firewall rule for 3306.
- [ ] **84 · Database user has limited rights** ![EXTRA][extra]
  ```bash
  sudo grep DB_USER <wp_path>/wp-config.php
  sudo mariadb -e "SHOW GRANTS FOR '<wp_user>'@'localhost';"
  ```
  → Rights only on `<db_name>.*`

### Bonus 3 · Free-choice service (1 point)

- [ ] **85 · Service is allowed**
  Ask which service it is.
  → **Not** NGINX and **not** Apache2.
- [ ] **86 · Runs at boot**
  `systemctl is-enabled <service>` and `systemctl is-active <service>`
  → `enabled` and `active`
- [ ] **87 · Student justifies the choice** ![ASK][ask]
  How does it work? Why is it useful?
- [ ] **88 · Service works**
  The student shows it working. Fail2Ban → use steps 89–92. Another service → skip them.
  → Works as described.

<details>
<summary><b>Fail2Ban: steps 89–92</b> (click to open)</summary>

- [ ] **89 · Config**
  `sudo cat /etc/fail2ban/jail.local`
  → `[sshd]` is enabled, `port` is the SSH port (4242), and `maxretry`, `findtime`, `bantime` are set. *(Without `port`, the jail protects port 22, which is not used.)*
- [ ] **90 · Jail runs**
  `sudo fail2ban-client status sshd`
  → The sshd jail is shown with its counters.
- [ ] **91 · Ban works** ![HOST][host]
  On the host: `ssh <new_user>@localhost -p <host_port>` with a wrong password, `maxretry` times.
  Then on the **VM screen** (not over SSH): `sudo fail2ban-client status sshd`
  → "Banned IP list" shows an IP (`10.0.2.2` with NAT). The next SSH try fails.
  **With VirtualBox NAT, the ban blocks all SSH from the host. Use the VM screen for steps 91–92.**
- [ ] **92 · Unban**
  On the VM screen: `sudo fail2ban-client set sshd unbanip <banned_ip>`
  → SSH from the host works again.

</details>

---

## 🧹 Wrap-up

- [ ] **93 · Clean up** ![HOST][host]
  Shut down the VM. Delete your snapshot from step 12, or your copy of the disk.
  → Only the original disk is left.
- [ ] **94 · Signature still matches** ![HOST][host]
  Repeat step 10.
  → Prints `SAME`. If not, tell the student: their next evaluation would fail.
- [ ] **95 · Delete this issue**
  Enter the results on the intra, then **right sidebar → Delete issue**.

[host]: https://img.shields.io/badge/HOST-1f6feb?style=flat-square
[ask]: https://img.shields.io/badge/ASK-8250df?style=flat-square
[g0]: https://img.shields.io/badge/GRADE%200-d1242f?style=flat-square
[extra]: https://img.shields.io/badge/EXTRA-6e7781?style=flat-square
