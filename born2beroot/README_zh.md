*This project has been created as part of the 42 curriculum by yakong.*

# Born2beRoot（中文版）

> [!NOTE]
> 这是英文 README 的中文对照版，只供自己学习和准备评审。

## 目录（Contents）

| | 章节 | 内容 |
| --- | --- | --- |
| 📖 | Description（项目简介） | 目标和配置一览 |
| 🧭 | Project Description（项目说明） | 虚拟机、系统选择、设计决策、技术对比 |
| 🚀 | Instructions（操作说明） | 按评审表顺序的演示流程 |
| ⭐ | Bonus（加分项） | 每个加分项证明了什么、怎么演示 |
| 📚 | Resources（参考资料） | 参考资料与 AI 使用说明 |

## 📖 Description（项目简介）

Born2beRoot 是 42 的系统管理项目：按照严格的规则，在虚拟机里搭建一台最小化、经过安全加固的 Debian 服务器，并且能解释每一个选择。

| 项目 | 配置 |
| --- | --- |
| 虚拟化软件 / 系统 | VirtualBox / Debian（最新稳定版），没有图形服务器 |
| 主机名 | `yakong42` |
| 用户 | `yakong`，属于 `sudo` 和 `user42` 组 |
| 磁盘 | 40 GB，LUKS 加密，LVM（Bonus 分区结构） |
| 远程访问 | SSH 端口 **4242**，禁止 root 登录 |
| 防火墙 | UFW，开机启动，只开放 4242（WordPress Bonus 额外开放 80） |
| 强制访问控制 | AppArmor，开机启动 |
| 策略 | 强密码策略、严格的 sudo 规则 |
| 监控 | `monitoring.sh`，开机时和之后每 10 分钟用 `wall` 广播（cron） |
| Bonus | Bonus 分区、WordPress（lighttpd + MariaDB + PHP）、Fail2Ban |

## 🧭 Project Description（项目说明）

### 💻 Virtual Machine（虚拟机）

| 问题 | 回答 |
| --- | --- |
| 是什么？ | 用软件模拟出来的一台电脑：虚拟化软件（hypervisor）从主机划出 CPU、内存、磁盘和网卡，虚拟成硬件交给客户机系统使用。 |
| 怎么工作？ | VirtualBox 是 **第二类（type-2）hypervisor**，运行在主机系统之上。它利用 CPU 的虚拟化扩展（Intel VT-x / AMD-V），让客户机代码以接近原生的速度运行，同时与主机隔离。 |
| 为什么用？ | 隔离（服务器坏了不影响主机）、一台机器跑多个系统、方便复制和快照、安全的学习和测试环境。 |

> [!TIP]
> **🎤 讲解要点：虚拟机**
> 1. **一句话：** 虚拟机就是「电脑里的电脑」，它以为自己有真硬件，其实用的是 hypervisor 分给它的资源。
> 2. **两类 hypervisor：**
>    - 第一类（type-1）直接装在硬件上，例如 VMware ESXi、Proxmox，用在数据中心。
>    - 第二类（type-2）装在普通系统上，例如 VirtualBox、UTM，用在个人电脑。
> 3. **用途举例：** 云服务器（AWS、GCP 卖的基本都是虚拟机）、开发测试、运行别的系统。
> 4. **可能的追问：**
>    - 「虚拟机和容器（Docker）有什么区别？」虚拟机虚拟的是**整台机器**，有自己的内核；容器共享主机内核，只隔离进程，所以更轻但隔离更弱。

### 🐧 Operating System Choice（系统选择）

我选择了 **Debian**。

|  | Debian | Rocky Linux |
| --- | --- | --- |
| 优点 | 非常稳定、最小化安装简单、社区大文档多、APT、100% 自由软件 | 与 RHEL 二进制兼容（企业标准）、默认开启 SELinux（enforcing）、每个版本约 10 年支持 |
| 缺点 | 软件版本较旧、支持期较短（含 LTS 约 5 年） | 对新手更难、SELinux 复杂、社区文档较少 |

**为什么选 Debian：** Subject 推荐新手使用 Debian。它的最小化安装简洁透明，让我能专注理解 Linux 本身的运作；我也认同它背后的 GNU 自由软件理念。

> [!TIP]
> **🎤 讲解要点：为什么选 Debian**
> - 按「**Subject 推荐 → 适合学习 → 个人理念**」三层来讲，逻辑最清楚。
> - **「稳定」的意思：** stable 版本发布后，软件版本基本冻结，只打安全补丁，所以不会因为更新突然出问题。代价是软件不是最新的。
> - **可能的追问：**
>   - 「什么时候选 Rocky？」需要和公司现有的 RHEL 环境兼容、需要商业级长期支持、需要 SELinux 的时候。

### 🏗️ Main Design Choices（主要设计决策）

#### 1. Partitioning（分区）

`/boot` 不加密（引导程序必须能读到内核）。其余所有内容都放在一个 **LUKS** 加密分区里，分区里面是一个 **LVM** 卷组。

| 设备 | 类型 | 大小 | 挂载点 | 用途 |
| --- | --- | --- | --- | --- |
| sda1 | 主分区 | 476 MB | `/boot` | 内核和引导程序 |
| sda2 | 扩展分区 | 1 KB | 无 | 容纳 sda5 的容器 |
| sda5 | 逻辑分区，LUKS | 39.5 GB | 无 | 加密容器，作为 LVM 的物理卷 |
| root | 逻辑卷 | 9.3 GB | `/` | 系统和程序 |
| swap | 逻辑卷 | 2.1 GB | `[SWAP]` | 虚拟内存 |
| home | 逻辑卷 | 4.7 GB | `/home` | 用户文件 |
| var | 逻辑卷 | 2.8 GB | `/var` | 可变数据（软件包、数据库） |
| srv | 逻辑卷 | 2.8 GB | `/srv` | 服务对外提供的数据 |
| tmp | 逻辑卷 | 2.8 GB | `/tmp` | 临时文件 |
| var-log | 逻辑卷 | 3.7 GB | `/var/log` | 日志 |

- **LUKS** 加密静态数据：开机时不输入密码，磁盘就无法读取。
- **LVM** 把存储分成 3 层：`PV`（加密分区）→ `VG`（存储池）→ `LV`（灵活的「分区」）。LV 以后可以调整大小或新增，不需要重新分区。
- **分开的 LV** 让 `/var/log` 或 `/tmp` 即使写满，也不会占满 `/` 导致系统崩溃。

> [!TIP]
> **🎤 讲解要点：LVM 和 LUKS**
> 1. **类比：**
>    - **PV** 像几块砖（物理硬盘或分区）。
>    - **VG** 是把砖堆成的一堆材料（存储池）。
>    - **LV** 是从这堆材料里按需切出来的房间（逻辑分区）。房间不够大，可以从材料堆里再拿砖来扩。
> 2. **对比传统分区：** 传统分区一旦划好，大小基本固定，扩容要移动后面的分区；LVM 可以在线扩容：`lvextend -r`。
> 3. **层次顺序（对照 `lsblk`）：** `sda5`（分区）→ `sda5_crypt`（LUKS 解密后的设备）→ LVM 的 PV → VG → 各个 LV。**先解密，再交给 LVM。**
> 4. **为什么 `/boot` 不加密：** 开机最早阶段还没有能解密的程序，内核和 initramfs 必须能直接读到；输入 LUKS 密码的界面就是它们提供的。
> 5. **可能的追问：**
>    - 「LUKS 能防什么？」防的是虚拟机**关机时**磁盘文件被拿走后读取数据；开机解锁后，就靠用户权限等其他机制来保护。

#### 2. Security Policies（安全策略）

| 方面 | 策略 | 配置位置 |
| --- | --- | --- |
| 密码 | 30 天过期，两次修改至少隔 2 天，过期前 7 天提醒；≥10 位，含大写、小写、数字；相同字符连续不超过 3 个；不含用户名；至少 7 个字符与旧密码不同 | `/etc/login.defs`、`/etc/pam.d/common-password` |
| Sudo | 最多 3 次尝试、自定义错误提示、完整记录输入输出、必须有 TTY、限制 PATH | `/etc/sudoers.d/sudo_config` |
| SSH | 端口 4242，禁止 root 登录 | `/etc/ssh/sshd_config` |
| 防火墙 | 默认拒绝入站，只允许 4242（WordPress Bonus 额外开放 80） | UFW |
| 强制访问控制 | 开机强制执行 AppArmor 配置文件 | AppArmor |
| 防暴力破解（Bonus） | SSH 多次失败后封禁 IP | Fail2Ban |

> [!TIP]
> **🎤 讲解要点：整体安全思路**
> 用「**纵深防御**」（defense in depth）一个词把这张表串起来：每一层各管一件事，任何一层被突破，还有下一层。
> - 防火墙管**哪些端口能进来**；
> - SSH 配置管**谁能登录**；
> - 密码策略管**密码够不够强**；
> - Fail2Ban 管**反复试密码的人**；
> - sudo 管**登录后能做什么**，并且留下记录；
> - AppArmor 管**程序被攻破后还能碰什么**；
> - LUKS 管**磁盘被拿走后能不能读**。

#### 3. User Management（用户管理）

- `root` 只用于系统管理，不用于日常工作，也不能通过 SSH 登录。
- `yakong` 是日常用户，属于 `sudo` 组（通过 sudo 获得管理权限）和 `user42` 组（Subject 要求）。
- 密码策略生效后，所有账户的密码（包括 root）都已重新修改。

#### 4. Services（服务）

| 服务 | 作用 | 开机启动 |
| --- | --- | --- |
| ssh | 加密的远程访问（端口 4242） | ✅ |
| ufw | 防火墙 | ✅ |
| apparmor | 强制访问控制 | ✅ |
| cron | 定时运行 `monitoring.sh` | ✅ |
| sudo | 受控的权限提升（是程序，不是常驻服务） | — |
| lighttpd、mariadb、PHP | WordPress 运行环境（Bonus） | ✅ |
| fail2ban | 防 SSH 暴力破解（Bonus） | ✅ |

### ⚖️ Comparisons（技术对比）

#### Debian vs Rocky Linux

|  | Debian | Rocky Linux |
| --- | --- | --- |
| 来源 | 社区项目（1993 年起） | RHEL 的重建版（2021 年起，CentOS 转为 Stream 之后出现） |
| 软件包 | `.deb`，使用 APT / dpkg | `.rpm`，使用 DNF / rpm |
| 强制访问控制 | AppArmor | SELinux |
| 防火墙 | UFW（常用） | firewalld |
| 定位 | 通用：服务器和桌面 | 企业服务器 |

> [!TIP]
> **🎤 讲解要点：Debian vs Rocky**
> - **最核心的区别是「生态」：** Debian 系（Debian、Ubuntu）用 `.deb` + APT + AppArmor；Red Hat 系（RHEL、Rocky、Fedora）用 `.rpm` + DNF + SELinux + firewalld。
> - **背景小知识：** CentOS 原本是 RHEL 的免费重建版。CentOS 改成 Stream（变成 RHEL 的上游测试版）以后，社区做了 Rocky Linux 来接替原来 CentOS 的位置。

#### apt vs aptitude

两者都是 `dpkg`（真正安装 `.deb` 文件的底层工具）的前端。

|  | apt | aptitude |
| --- | --- | --- |
| 界面 | 命令行 | 命令行 + 交互式文本界面 |
| 依赖冲突 | 停下来并报错 | 提出几种可选的解决方案 |
| 不再需要的依赖 | 用 `apt autoremove` 删除 | 自动删除 |
| 默认安装 | 是 | 否 |
| 适合 | 日常使用和脚本 | 处理复杂的依赖问题 |

> [!TIP]
> **🎤 讲解要点：apt vs aptitude（Debian 必考）**
> 1. **先讲层次：** `dpkg` 只会装一个 `.deb` 文件，不会自动下载依赖；apt 和 aptitude 都建在它上面，负责从软件源下载、解决依赖。
> 2. **再讲区别：** 记住两点就够了。
>    - aptitude 有**交互界面**（直接输入 `aptitude` 就能看到）。
>    - aptitude **解决依赖冲突更聪明**：apt 遇到冲突只会报错，aptitude 会给出「删掉 A、降级 B」之类的方案让你选。
> 3. **举例：** 写脚本自动安装软件用 `apt`；遇到「依赖冲突装不上」时，可以试试 `aptitude`。

#### AppArmor vs SELinux

两者都是 Linux 安全模块（LSM），实现**强制访问控制（MAC）**：进程只能访问策略允许的东西，即使它以 root 身份运行。程序被攻破时，损害被限制在有限范围内。

|  | AppArmor | SELinux |
| --- | --- | --- |
| 模型 | 按程序写配置文件（profile），基于**文件路径** | 给每个文件和进程贴**标签**（安全上下文） |
| 模式 | enforce / complain | enforcing / permissive / disabled |
| 难度 | 容易读写 | 非常精细，但复杂 |
| 查看 | `sudo aa-status` | `getenforce` |
| 默认用于 | Debian、Ubuntu | Rocky、RHEL、Fedora |

> [!TIP]
> **🎤 讲解要点：什么是 AppArmor（Debian 必考）**
> 1. **先讲 DAC 和 MAC：**
>    - 普通 Linux 权限（`rwx`、属主）叫 **DAC（自主访问控制）**：文件主人自己决定谁能访问，而 root 能访问一切。
>    - **MAC（强制访问控制）** 是系统层面强制的规则，连 root 运行的程序也必须遵守。
> 2. **AppArmor 的做法：** 给每个程序写一份「白名单」（profile），例如「这个程序只能读 `/etc/xxx`、只能写 `/var/log/xxx`」。程序就算被黑客控制，也碰不到白名单以外的文件。
> 3. **两种模式：**
>    - **enforce**：违规的操作直接拦截，并记录日志。
>    - **complain**：只记录、不拦截，用来调试和编写新的 profile。
> 4. **和 SELinux 一句话对比：** AppArmor 按**路径**认文件，简单；SELinux 按**标签**认文件，更精细、更难。
> 5. **演示：** 运行 `sudo aa-status`，可以看到有多少 profile 处于 enforce 模式。

#### UFW vs firewalld

两者都是内核防火墙 netfilter（通过 iptables 或 nftables）的前端。

|  | UFW | firewalld |
| --- | --- | --- |
| 模型 | 简单的允许 / 拒绝规则 | 区域（每个网卡一个信任级别）+ 服务 |
| 修改方式 | 重新加载规则后生效 | 区分运行时配置和永久配置，实时生效 |
| 示例 | `ufw allow 4242` | `firewall-cmd --permanent --add-port=4242/tcp` |
| 默认用于 | Debian、Ubuntu | Rocky、RHEL、Fedora |

#### VirtualBox vs UTM

|  | VirtualBox | UTM |
| --- | --- | --- |
| 主机系统 | Windows、Linux、macOS | macOS（和 iOS） |
| 引擎 | 自己的第二类 hypervisor | QEMU / Apple 虚拟化框架 |
| Apple 芯片 | 只能运行 ARM 客户机（7.1 及以上） | 原生运行 ARM，也能模拟 x86（慢） |
| 磁盘文件 | `.vdi` | `.qcow2` |
| 本项目中 | 必须使用 | 只在无法使用 VirtualBox 时使用 |

## 🚀 Instructions（操作说明）

步骤按照评审表的顺序排列。没有标 **（主机）** 的命令都在虚拟机里执行。

| 提示框 | 含义 |
| --- | --- |
| **Note**（蓝色） | 需要向评审员讲解的内容 |
| **Important**（紫色） | 出错就会结束评审的规则 |
| **Warning**（黄色） | 演示时常见的坑 |

> 中文版另外加了绿色 **Tip** 框，放的是 🎤 讲解要点。

### 🔏 0. Before Starting: Signature and Snapshots（开始前：签名和快照）

```bash
# （主机）签名必须与虚拟机磁盘一致
sha1sum /home/yakong/42/born2beroot/virtualbox/born2beroot.vdi | cut -d' ' -f1 | diff - signature.txt && echo "Signature OK"
# （主机）不能存在任何快照
VBoxManage snapshot born2beroot list    # → This machine does not have any snapshots
```

> [!IMPORTANT]
> - 评审开始前虚拟机必须是关机状态。
> - 启动虚拟机会改变 `.vdi`。评审时要用**副本**（例如放在 `/tmp`）或冷快照（评审结束后删除），这样签名在下一次评审时仍然有效。

> [!TIP]
> **🎤 为什么签名会变：** SHA1 是文件内容的「指纹」，内容改动一个字节，指纹就完全不同。虚拟机一启动就会写磁盘（日志、时间戳等），所以只要直接启动原文件，签名就不再一致。

### 🖥️ 1. Simple Setup（基础检查）

开机：输入 LUKS 密码，然后用 `yakong` 登录（不是 root）。

| 检查 | 命令 | 预期 |
| --- | --- | --- |
| 没有图形界面 | `systemctl get-default` | `multi-user.target` |
| 系统 | `head -n 2 /etc/os-release` | `Debian GNU/Linux …` |
| AppArmor | `sudo aa-status` | `apparmor module is loaded.` |
| UFW | `sudo ufw status` | `Status: active` |
| SSH | `sudo systemctl status ssh` | `active (running)` |

> [!TIP]
> **🎤 `multi-user.target` 是什么：** systemd 用 target 表示系统启动到哪个状态。`multi-user.target` 是「多用户命令行模式」；`graphical.target` 才会启动图形界面。

### 👥 2. Users and Password Policy（用户和密码策略）

| 任务 | 命令 |
| --- | --- |
| 查看 yakong 的组 | `groups yakong`（必须包含 `sudo user42`） |
| 创建用户 | `sudo adduser evaluser` |
| 创建组 | `sudo groupadd evaluating` |
| 把用户加入组 | `sudo usermod -aG evaluating evaluser` |
| 确认 | `getent group evaluating` |
| 查看密码有效期 | `sudo chage -l evaluser` |

**修改过的两个文件：**

`/etc/login.defs` 设置密码有效期：

```text
PASS_MAX_DAYS   30
PASS_MIN_DAYS   2
PASS_WARN_AGE   7
```

> [!IMPORTANT]
> `login.defs` 不会修改已有的账户。root 和 yakong 是用 `sudo chage -M 30 -m 2 -W 7 <用户>` 单独更新的。

`/etc/pam.d/common-password` 设置密码复杂度（软件包 `libpam-pwquality`）：

```text
password requisite pam_pwquality.so retry=3 minlen=10 ucredit=-1 lcredit=-1 dcredit=-1 maxrepeat=3 reject_username difok=7 enforce_for_root
```

| 选项 | 规则 |
| --- | --- |
| `minlen=10` | 至少 10 个字符 |
| `ucredit` / `lcredit` / `dcredit` `=-1` | 至少 1 个大写字母 / 小写字母 / 数字 |
| `maxrepeat=3` | 相同字符最多连续 3 个 |
| `reject_username` | 不能包含用户名 |
| `difok=7` | 至少 7 个字符不在旧密码里 |
| `enforce_for_root` | 规则同样适用于 root |

`difok` 不会对 root 生效，因为 root 改密码时系统不会询问旧密码，也就没有可比较的对象。这正好符合 Subject 的例外规定。

> [!NOTE]
> **讲解：为什么用这套策略？**
>
> | 优点 | 缺点 |
> | --- | --- |
> | 抵御暴力破解和字典攻击 | 难记，用户可能把密码写下来 |
> | 过期机制限制泄露密码的有效时间 | 强制更换会导致可预测的模式（`Pass1!` → `Pass2!`）；NIST SP 800-63B 现在不建议定期强制改密码 |
> | 最短间隔防止用户马上改回旧密码 | 最短间隔会妨碍泄露后的紧急修改（需要 root 介入） |
> | 对所有人生效，包括 root | 锁定和重置的工作量变多 |

> [!TIP]
> **🎤 讲解要点：密码策略**
> 1. **两个文件，分工不同：**
>    - `login.defs` 管**时间**（多久过期、多久能改、提前几天提醒）。
>    - `common-password` 管**内容**（长度、字符种类、重复、用户名、与旧密码的差异）。
> 2. **PAM 是什么：** 可插拔认证模块。系统里所有和「认证」有关的程序（login、passwd、sudo、ssh）都去问 PAM。`pam_pwquality` 是其中一个模块，负责在**设置新密码时**检查质量。
> 3. **`-1` 的含义：** `ucredit=-1` 中的负数表示「**至少要有 1 个**」；正数是另一种「加分」机制，这里不用。
> 4. **一个容易被问的细节：** 为什么新用户 evaluser 自动是 30/2/7，而 yakong 要用 `chage` 单独设？因为 `login.defs` 只在**创建用户时**读取一次。
> 5. **讲优缺点时：** 不要只说优点；提到 NIST 的现代观点（强制定期改密码反而降低安全性），能体现你真正思考过。

### 💽 3. Hostname and Partitions（主机名和分区）

| 任务 | 命令 |
| --- | --- |
| 查看主机名 | `hostnamectl`（应为 `yakong42`） |
| 修改 | `sudo hostnamectl set-hostname <login>42`，然后修改 `/etc/hosts` 里 `127.0.1.1` 那一行 |
| 生效 | `sudo reboot`，然后 `hostnamectl` |
| 改回 | 用 `yakong42` 重复上面的步骤 |
| 查看分区 | `lsblk`（与 Subject 的 **Bonus** 示例对比） |
| LVM 详情 | `sudo pvs`、`sudo vgs`、`sudo lvs` |

> [!NOTE]
> **讲解：LVM。** 见上文「分区」：PV → VG → LV，位于 LUKS 之内。

> [!TIP]
> **🎤 为什么还要改 `/etc/hosts`：** `hostnamectl` 只改系统的名字；`/etc/hosts` 负责把这个名字解析到本机地址。如果不同步，sudo 等程序会报 `unable to resolve host`，还会卡一下。

### 🛡️ 4. Sudo

| 任务 | 命令 |
| --- | --- |
| 已安装 | `dpkg -s sudo` |
| 把新用户加入 sudo 组 | `sudo usermod -aG sudo evaluser`，然后 `getent group sudo` |
| 显示规则 | `sudo cat /etc/sudoers.d/sudo_config` |
| 日志目录存在 | `sudo ls /var/log/sudo` |
| 命令历史 | `sudo tail /var/log/sudo/sudo_config` |
| 日志会更新 | 执行任意 sudo 命令，再看一次上一行 |
| 已记录的 I/O 会话 | `sudo sudoreplay -l` |

`/etc/sudoers.d/sudo_config`（一定要用 `sudo visudo -f` 编辑，它会检查语法）：

```text
Defaults  passwd_tries=3                       # 最多尝试 3 次
Defaults  badpass_message="..."                # 自定义的密码错误提示
Defaults  logfile="/var/log/sudo/sudo_config"  # 每条命令记一行
Defaults  log_input, log_output                # 记录键盘输入和屏幕输出
Defaults  iolog_dir="/var/log/sudo"            # I/O 会话的保存位置
Defaults  requiretty                           # 只能在真实终端中使用 sudo
Defaults  secure_path="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/snap/bin"
```

> [!NOTE]
> **讲解：sudo。** 它让被授权的用户用**自己的**密码，以 root（或其他用户）身份执行一条命令。
> - 价值：不用共享 root 密码，权限最小化，每个操作都能追溯到具体的人，把用户移出组就能收回权限。
> - 例子：`sudo apt update`（需要 root）；`sudo -u evaluser whoami` 会输出 `evaluser`。
> - `secure_path` 防止有人在 PATH 前面放一个假的 `ls`，借 sudo 以 root 身份运行。`requiretty` 阻止没有终端的脚本使用 sudo。

> [!TIP]
> **🎤 讲解要点：sudo**
> 1. **对比法最好讲：** 直接用 root 就像把整栋楼的万能钥匙给每个人；sudo 是每次开门都要刷自己的卡，并且有记录。
> 2. **sudo 的名字：** superuser do，「以超级用户身份做」。
> 3. **每条规则的「为什么」：**
>    - `passwd_tries=3`：限制在终端前猜密码的次数。
>    - `log_input` / `log_output`：事后审计，能完整回放某人做过什么（`sudoreplay`）。
>    - `requiretty`：防止恶意脚本或 cron 任务在后台悄悄调用 sudo。
>    - `secure_path`：防止 PATH 劫持。
> 4. **为什么放在 `sudoers.d/` 而不是直接改 `/etc/sudoers`：** 自定义规则单独放一个文件，系统升级时不会覆盖，也更清楚。
> 5. **为什么必须用 `visudo`：** sudoers 写错一个字，sudo 就可能完全无法使用，而 root 又没法直接登录，就把自己锁在外面了。`visudo` 保存前会检查语法。
> 6. **可能的追问：**
>    - 「监控脚本用 cron 跑，`requiretty` 不会挡住它吗？」不会。它在 **root 的** crontab 里运行，本来就是 root，不需要 sudo。

### 🧱 5. UFW

| 任务 | 命令 | 预期 |
| --- | --- | --- |
| 已安装并启用 | `sudo ufw status verbose` | `Status: active`、`deny (incoming)` |
| 列出规则 | `sudo ufw status numbered` | `4242`（Bonus 另有 `80`） |
| 添加 8080 | `sudo ufw allow 8080` | 出现在规则列表里 |
| 删除 8080 | `sudo ufw delete allow 8080` | IPv4 和 IPv6 两条规则都被删除 |

> [!NOTE]
> **讲解：UFW**（Uncomplicated Firewall，「简单防火墙」）是内核防火墙的简易前端。默认拒绝所有入站流量，所以只有特意开放的端口才能访问，攻击面因此缩小。

> [!TIP]
> **🎤 讲解要点：UFW**
> 1. **防火墙的作用：** 像大楼的门卫，按名单决定哪些「门」（端口）可以进人。
> 2. **默认策略：** 拒绝入站、允许出站。服务器可以主动访问外网（比如 `apt update`），外面却不能随便连进来。
> 3. **为什么只开 4242：** 用不到的端口不开放，就少一个被攻击的入口。
> 4. **小技巧：** 用 `delete allow 8080` 一次就能删掉 v4 和 v6 两条规则；按编号删除的话，要删两次，而且删完一条后编号会变化。

### 🔐 6. SSH

`/etc/ssh/sshd_config`：

```text
Port 4242
PermitRootLogin no
```

| 任务 | 命令 | 预期 |
| --- | --- | --- |
| 正在运行 | `sudo systemctl status ssh` | `active (running)` |
| 只用 4242 | `sudo ss -tlnp \| grep sshd` | 只有 `:4242` |
| 新用户登录 **（主机）** | `ssh evaluser@localhost -p 4242` | 进入 `yakong42` 的终端 |
| 拒绝 root **（主机）** | `ssh root@localhost -p 4242` | `Permission denied` |

VirtualBox 的 NAT 把主机的 4242 端口转发到虚拟机的 4242 端口。

> [!WARNING]
> 失败的登录（包括 root 测试）都会被 Fail2Ban 计数。见下文「Fail2Ban」。

> [!NOTE]
> **讲解：SSH**（Secure Shell）提供加密的远程终端：先交换密钥，之后整个会话都被加密。认证方式可以是密码或密钥。它取代了 telnet 这类明文工具。改用非默认端口可以避开大部分自动扫描。禁止 root 登录，攻击者就必须同时猜出用户名和密码，管理操作也能通过 sudo 追溯。

> [!TIP]
> **🎤 讲解要点：SSH**
> 1. **一句话：** SSH 让你通过网络安全地操作另一台机器的终端，传输的所有内容都是加密的。
> 2. **为什么不用 telnet：** telnet 是明文传输，同一网络里的人抓包就能看到你的密码。
> 3. **NAT 端口转发：** 虚拟机藏在 VirtualBox 的 NAT 后面，主机连不到它的 IP，所以要设一条规则：「主机的 4242 → 虚拟机的 4242」。这也是 `ssh` 连 `localhost` 的原因。
> 4. **改端口的意义：** 这**不是**真正的安全措施（端口扫描能找到它），但能挡掉大量只扫 22 端口的自动攻击，让日志更干净。要诚实地这样讲。
> 5. **可能的追问：**
>    - 「密码登录和密钥登录哪个更安全？」密钥更安全。私钥不会在网络上传输，也几乎不可能被暴力破解。

### 📊 7. Monitoring Script（监控脚本）

`/usr/local/bin/monitoring.sh`（bash）由 **root 的** crontab 运行（`sudo crontab -u root -e`），所以 `wall` 和 `journalctl` 不需要 sudo：

```cron
@reboot      /usr/local/bin/monitoring.sh
*/10 * * * * /usr/local/bin/monitoring.sh
# 分 时 日 月 星期
```

- `@reboot`：开机时运行一次。
- `*/10`：每 10 分钟运行一次，按时钟对齐（xx:00、xx:10……）。

> [!NOTE]
> **讲解：cron** 是一个守护进程，每分钟检查一次有没有到时间要执行的命令。每个用户都有自己的 crontab。

| 输出项 | 来源 |
| --- | --- |
| 架构 | `uname -a` |
| 物理 CPU / 虚拟 CPU | `lscpu`（`Socket(s)`）/ `nproc` |
| 内存使用 | `free --mega`（已用 / 总量，百分比） |
| 磁盘使用 | `df -m`，把 `/dev/mapper/*`（LVM 卷）加总 |
| CPU 负载 | `vmstat 1 2`：100 − 空闲率 |
| 上次开机 | `uptime -s` |
| 是否使用 LVM | `lsblk` 里有没有 `lvm` 设备 |
| TCP 连接 | `ss -Htan state established` |
| 登录用户数 | `users \| wc -w` |
| 网络 | `hostname -I`（IPv4）、`ip link`（MAC） |
| Sudo 次数 | `journalctl _COMM=sudo`，统计含 `COMMAND=` 的行 |

| 评审任务 | 做法 |
| --- | --- |
| 手动运行 | `sudo /usr/local/bin/monitoring.sh` |
| 改为每分钟运行 | 在 root 的 crontab 里把 `*/10` 改成 `*` |
| 证明数值是动态的 | 再开一个 SSH 会话（登录用户数和 TCP 各 +1），执行一条 sudo 命令（Sudo +1） |
| 不改脚本，让它开机后不再运行 | `sudo systemctl disable cron`，然后 `sudo reboot`（恢复：`sudo systemctl enable cron`） |
| 证明脚本没变 | 重启前后对脚本执行 `ls -l` 和 `sha1sum`，结果必须完全相同 |

> [!TIP]
> **🎤 讲解要点：cron 和脚本**
> 1. **crontab 的 5 个字段：** 分、时、日、月、星期。`*` 表示「每个」，`*/10` 表示「每隔 10 个单位」。例如 `0 3 * * 1` 是每周一凌晨 3:00。
> 2. **讲脚本的方法：** 不要逐行念代码，按「**收集信息 → 用 `wall` 广播**」两步讲。每一项挑出关键命令说明取的是什么，对照上面的表格即可。几个容易被问的：
>    - **物理 CPU 和 vCPU：** `Socket(s)` 是物理 CPU 插槽数；`nproc` 是系统能使用的逻辑处理器数。
>    - **CPU 负载：** `vmstat 1 2` 采样两次，取第二次（第一次是开机以来的平均值），第 15 列是 idle（空闲），100 减去它就是使用率。
>    - **磁盘：** 只统计 `/dev/mapper` 开头的设备，也就是 LVM 卷，不重复统计其他设备。
>    - **Sudo 次数：** sudo 每执行一条命令，系统日志里就会留下一行 `COMMAND=...`，数这些行就行。
> 3. **`wall` 是什么：** write all，把消息发到所有已登录用户的终端。
> 4. **为什么用 root 的 crontab：** `journalctl` 读完整的系统日志需要 root 权限；而 `requiretty` 规定没有终端时不能用 sudo，所以直接以 root 身份运行最合适。
> 5. **停止的原理：** 脚本本身没动，只是让「定时启动它的人」（cron）不再开机启动，所以开机后不会运行。注释掉 crontab 里的那两行也可以。
> 6. **可能的追问：**
>    - 「`*/10` 是从开机开始算每 10 分钟吗？」不是，它对齐时钟（:00、:10……）。`@reboot` 负责开机时显示一次。如果要严格从开机时刻算起，可以写一个小脚本：用 `uptime -s` 算出开机时间的偏移，先 `sleep` 相应秒数，再运行监控脚本。

<details>
<summary><b>monitoring.sh</b>（点击展开，代码与英文版完全相同）</summary>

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

## ⭐ Bonus（加分项）

> [!IMPORTANT]
> 只有必做部分**完美**通过，才会评 Bonus。

| 加分项 | 分值 | 证明我学到了什么 | 快速证明 |
| --- | --- | --- | --- |
| 💽 分区 | 2 | 按用途规划磁盘布局；实际使用 LUKS 和 LVM | `lsblk` |
| 🌐 WordPress | 2 | 用多个独立服务搭建网站；端口和防火墙 | 在主机打开 `http://localhost:8080` |
| 🚫 Fail2Ban | 1 | 基于日志的入侵防御；分层安全 | `sudo fail2ban-client status sshd` |

### 💽 1. Partitions（分区）

**目标：** 文件系统的每个部分都有自己的 LV，任何一个目录都不能占满整块磁盘。分区结构见上文「分区」。

| 演示步骤 | 命令 | 显示 |
| --- | --- | --- |
| 结构 | `lsblk` | 与 Subject 的 Bonus 示例结构相同，位于 `sda5_crypt` 内 |
| 存储池 | `sudo vgs` / `sudo lvs` | VG 大小、剩余空间、每个 LV |
| 挂载 | `df -h` | 每个 LV 都挂载在预期位置 |

> [!NOTE]
> **准备讲解：**
> - 为什么每个 LV 分开：日志写不满 `/`；`/tmp` 可以单独清理或限制；重装系统时 `/home` 能保留；`/srv` 把服务数据分开存放。
> - 如何在线扩容：`sudo lvextend -r -L +1G <vg>/home`（`-r` 同时扩展文件系统）。

> [!TIP]
> **🎤 讲解要点：分区 Bonus**
> - **讲一个真实场景：** 某个程序出 bug 疯狂写日志。如果 `/var/log` 和 `/` 在一起，根目录被写满后系统可能无法登录、服务全部异常；分开以后，最坏只是日志写不进去。
> - **大小怎么定：** Subject 要求「既能正常运行，又不浪费空间」。`/`（系统和程序）最大，日志和服务数据次之，`/tmp` 和 `/srv` 用得少就小一些。
> - **可能的追问：**
>   - 「`lvextend -r` 做了什么？」它先把 LV 变大，再调用 `resize2fs` 让文件系统用上新增的空间。不需要卸载，也不需要重启。

### 🌐 2. WordPress (lighttpd + MariaDB + PHP)

**目标：** 只用 Subject 允许的服务运行一个动态网站（不能用 NGINX 或 Apache2）。

```text
浏览器 ── 主机:8080 ──(VirtualBox NAT)── 虚拟机:80 ── lighttpd ──FastCGI── PHP ── MariaDB
```

| 服务 | 作用 |
| --- | --- |
| lighttpd | 轻量的事件驱动型 Web 服务器：接收 HTTP 请求、提供文件 |
| PHP（FastCGI） | 运行 WordPress 代码，生成每个页面 |
| MariaDB | 存储文章、用户和设置（专用数据库用户，只对 WordPress 数据库有权限） |
| WordPress | 内容管理系统；数据库连接设置在 `wp-config.php` 里 |

| 演示步骤 | 命令 / 操作 | 显示 |
| --- | --- | --- |
| 服务运行中 | `systemctl is-active lighttpd mariadb`、`php -v` | `active`、PHP 版本 |
| 没有禁用的服务器 | `dpkg -l \| grep -E "nginx\|apache2"` | 没有输出 |
| 防火墙 | `sudo ufw status` | 允许 80 端口 |
| 网站可用 **（主机）** | 打开 `http://localhost:8080`，登录 `/wp-admin` | WordPress 控制台 |
| 数据确实在数据库里 | 发布一篇文章，然后 `sudo mariadb -e "SELECT post_title FROM wp_database.wp_posts ORDER BY ID DESC LIMIT 1;"` | 新文章的标题 |

> [!NOTE]
> **准备讲解：** 一个请求如何经过上面的流程图、为什么 lighttpd 适合小服务器、为什么数据库用户只拥有必要的权限。

> [!TIP]
> **🎤 讲解要点：一个请求的旅程（照着流程图讲）**
> 1. 在浏览器打开 `localhost:8080` → VirtualBox NAT 把请求转发到虚拟机的 80 端口（UFW 已放行 80）。
> 2. **lighttpd** 收到请求：静态文件（图片、CSS）直接返回；`.php` 文件通过 **FastCGI** 交给 PHP 处理。
> 3. **PHP** 执行 WordPress 代码，需要数据时去问 **MariaDB**（例如「首页要显示哪些文章」）。
> 4. PHP 把查询结果拼成 HTML，经 lighttpd 返回给浏览器。
> - **FastCGI 是什么：** Web 服务器和 PHP 之间的「传话协议」。PHP 作为独立进程常驻，不用每个请求都重新启动，所以更快。
> - **为什么选 lighttpd：** Subject 指定它，它也确实轻量，占用内存少，适合这种小服务器。
> - **最小权限：** WordPress 的数据库用户只能操作自己的库。即使网站被攻破、密码泄露（`wp-config.php` 里是明文保存的），攻击者也碰不到别的数据库。
> - **为什么要用数据库查询来证明：** 证明网站真的是「动态」的，内容存在数据库里，而不是一个静态页面。

### 🚫 3. Fail2Ban (free-choice service)（自选服务）

**为什么有用：** SSH 是服务器对外暴露的入口，自动程序一直在尝试密码。Fail2Ban 读取日志，暂时封禁失败次数过多的 IP。UFW 决定**开放哪些端口**；Fail2Ban 决定**谁还能继续使用这些端口**。

`/etc/fail2ban/jail.local`：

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

| 选项 | 含义 |
| --- | --- |
| `port = 4242` | 默认的 jail 监控 22 端口，而这台服务器不用 22 |
| `backend = systemd` | Debian 把 SSH 日志写进 systemd 日志（journald） |
| `filter = sshd` | `/etc/fail2ban/filter.d/sshd.conf` 中用来识别登录失败的正则规则 |
| `maxretry` / `findtime` | 10 分钟内失败 3 次就封禁 |
| `bantime` | 封禁时长 |

| 演示步骤 | 命令 | 显示 |
| --- | --- | --- |
| 开机启动并运行 | `sudo systemctl is-enabled fail2ban && sudo systemctl is-active fail2ban` | `enabled`、`active` |
| jail 状态 | `sudo fail2ban-client status sshd` | `Currently banned: 0` |
| 触发 **（主机）** | `ssh evaluser@localhost -p 4242`，连续输错密码 3 次 | 下一次连接被关闭或超时 |
| 查看封禁（VM 控制台） | `sudo fail2ban-client status sshd` | `Banned IP list: 10.0.2.2` |
| 解封（VM 控制台） | `sudo fail2ban-client set sshd unbanip 10.0.2.2` | 又可以 SSH 了 |

> [!WARNING]
> 在 VirtualBox NAT 下，主机过来的所有连接都显示为 `10.0.2.2`，所以封禁也会挡住评审员的 SSH。最后两步要在 VM 控制台里执行。SSH 部分的 root 登录测试也会被计为失败。

> [!TIP]
> **🎤 讲解要点：Fail2Ban（自选服务必须讲清理由）**
> 1. **工作流程（4 步）：**
>    - 读日志：从 systemd 日志里读 SSH 记录。
>    - 匹配：用 `filter` 的正则找出「登录失败」的行，记下来源 IP。
>    - 计数：同一个 IP 在 `findtime` 内失败 `maxretry` 次。
>    - 封禁：自动加一条防火墙规则，封 `bantime` 这么久，到期自动解封。
> 2. **为什么有用：** 任何连上公网的 SSH 服务器，几分钟内就会开始收到自动化的密码尝试。Fail2Ban 让每个 IP 只能试 3 次，暴力破解基本不可能成功。
> 3. **和 UFW 的区别（一句话）：** UFW 是**静态**规则，提前写好；Fail2Ban 是**动态**规则，根据行为自动添加和删除。两者互补，不是替代关系。
> 4. **配置里的两个细节：**
>    - **`port = 4242`：** 不改的话，封的是 22 端口，等于没封。
>    - **`backend = systemd`：** 较新的 Debian 默认不再写 `/var/log/auth.log`，日志都在 journald 里。
> 5. **为什么是 `10.0.2.2`：** 这是 VirtualBox NAT 网关的地址，主机的连接都经过它，所以虚拟机看到的来源都是它。

## 📚 Resources（参考资料）

- [Debian 文档](https://www.debian.org/doc/)
- [Rocky Linux 文档](https://docs.rockylinux.org/)
- [Linux man 手册](https://man7.org/linux/man-pages/)：`sudoers(5)`、`pam_pwquality(8)`、`login.defs(5)`、`crontab(5)`、`sshd_config(5)`
- [UFW 手册](https://manpages.debian.org/ufw)
- [AppArmor](https://apparmor.net/) · [SELinux 项目](https://selinuxproject.org/)
- [LVM2](https://sourceware.org/lvm2/) · [Arch Wiki：LVM、dm-crypt](https://wiki.archlinux.org/)
- [VirtualBox 手册](https://www.virtualbox.org/manual/) · [UTM 文档](https://docs.getutm.app/)
- [Fail2Ban](https://github.com/fail2ban/fail2ban)
- [NIST SP 800-63B：密码指南](https://pages.nist.gov/800-63-4/sp800-63b.html)

### 🤖 AI Usage（AI 使用说明）

AI 工具（ChatGPT、Claude）作为学习和写作的辅助，不能代替动手实践。

- **用于：** 解释概念（LVM、MAC、PAM、cron、sudo 选项）；比较 Debian/Rocky、AppArmor/SELinux、UFW/firewalld 和 VirtualBox/UTM；整理和校对 README。
- **没有用于：** 安装、配置或测试虚拟机。这些都是我自己完成的，并在机器上逐项检查过。
- 所有 AI 给出的解释，我都对照上面的 man 手册和文档核实过，确保评审时能自己讲解和复现。
