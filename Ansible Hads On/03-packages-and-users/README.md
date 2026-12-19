# 03 · Packages and users (`apt`, `user`) with become

## Goal
Install packages and manage Linux users with Ansible, and use privilege escalation (become / sudo) only when a task actually needs root.

## Step 0: Least privilege (fixing the inventory)

The inventory originally had `ansible_become=true` in `[ubuntu:vars]`, so **every** task ran as root. In production, teams connect as a normal user and use root only where needed (the **principle of least privilege**). I removed that line and kept `ansible_become_method=sudo`.

```bash
ansible all -m ansible.builtin.command -a whoami
```
```
target1 | CHANGED | rc=0 >>
ansible
target2 | CHANGED | rc=0 >>
ansible
```
```bash
ansible all -b -m ansible.builtin.command -a whoami
```
```
target1 | CHANGED | rc=0 >>
root
target2 | CHANGED | rc=0 >>
root
```
Without `-b` the task runs as `ansible`; with `-b` it runs as `root` through sudo.

## `ansible.builtin.apt`: packages on Ubuntu/Debian

| Argument | Meaning |
|---|---|
| `name=tree` | Which package (can also be a list) |
| `state=present` | Install if missing, otherwise leave it alone |
| `state=latest` | Also upgrade whenever a newer version exists (can change servers without warning, so production usually uses `present`) |
| `state=absent` | Remove |
| `update_cache=true` | Run `apt update` first |
| `cache_valid_time=3600` | Skip that update if it happened in the last hour |

### Commands and results

**Run 1: without `-b`**
```bash
ansible all -m ansible.builtin.apt -a "name=tree state=present update_cache=true cache_valid_time=3600"
```
```
target1 | FAILED! => {
    "changed": false,
    "msg": "Failed to lock apt for exclusive operation: Failed to lock directory /var/lib/apt/lists/: E:Could not open lock file /var/lib/apt/lists/lock - open (13: Permission denied)"
}
```
apt must take a **lock** so that two installs can't run at once, and only root can take it. `Permission denied` on a system path → check become first.

**Run 2: with `-b`**
```bash
ansible all -b -m ansible.builtin.apt -a "name=tree state=present update_cache=true cache_valid_time=3600"
```
```
target1 | CHANGED => {
    "cache_updated": true,
    "changed": true,
    "stdout_lines": [
        "The following NEW packages will be installed:",
        "  tree",
        "0 upgraded, 1 newly installed, 0 to remove and 26 not upgraded.",
        ...
    ]
}
```
`0 upgraded ... 26 not upgraded`: `state=present` touched only `tree`, nothing else.

**Run 3: with `-b` again (idempotency)**
```
target1 | SUCCESS => {
    "cache_updated": false,
    "changed": false
}
```
The cache was less than an hour old (skipped), and `tree` was already installed.

## `ansible.builtin.user`: Linux users

| Argument | Meaning |
|---|---|
| `name=deploy` | Username |
| `shell=/bin/bash` | Login shell |
| `state=present` / `absent` | Create / delete |
| `remove=true` | With `absent`, also delete the home folder |

### Commands and results

```bash
ansible all -b -m ansible.builtin.user -a "name=deploy shell=/bin/bash state=present"
```
Run 1 → `CHANGED` (`"home": "/home/deploy"`, `"uid": 1002`). Run 2 → `SUCCESS`, `"changed": false`.

Check it (reading user info doesn't need root, so no `-b`):
```bash
ansible all -m ansible.builtin.command -a "id deploy"
```
```
target1 | CHANGED | rc=0 >>
uid=1002(deploy) gid=1002(deploy) groups=1002(deploy)
```

Clean up:
```bash
ansible all -b -m ansible.builtin.user -a "name=deploy shell=/bin/bash state=absent remove=true"
```
```
target1 | CHANGED => {
    "changed": true,
    "stderr": "userdel: deploy mail spool (/var/mail/deploy) not found\n",
    ...
}
```
**stderr does not mean failure.** Ansible decides success from the module's result (exit code). This is a harmless warning: the user never had a mailbox.

## Question

**I run the `apt` command on 50 servers: 48 green, 2 yellow. What does that tell me?**
Ansible keeps **no history**; every run checks each server's **current state**. The 48 already had the package (it doesn't matter who installed it). The 2 were missing it, so Ansible installed it. In real work this is called **drift**: a server that no longer matches the desired state. Worth investigating why.

## What I learned
- Use `-b` only for tasks that need root (installing packages, managing users); read-only checks work without it.
- `state=present` is safer than `state=latest` for production.
- Ansible is stateless: green/yellow describes the server **now**, not past runs.
- stderr text alone does not mean a task failed.
