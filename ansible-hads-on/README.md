# Ansible Hands-On

My hands-on notes, commands and playbooks from learning Ansible step by step: from the first `ping` to production-style automation, and later AWX / Ansible Automation Platform.

Every lesson folder has a short explanation of the concept, the commands I ran, the real output, and what I learned (including my mistakes).

---

## Lab setup

```
MacBook Pro (Ansible control node, Ansible in a Python venv)
        │
        │  SSH, key-based authentication, user: ansible
        │
        ├── 127.0.0.1:2222 ──► target1  (Ubuntu container, SSH on port 22)
        └── 127.0.0.1:2223 ──► target2  (Ubuntu container, SSH on port 22)
```

| Component | Details |
|---|---|
| Control node | macOS, `ansible-core` 2.21.5 in a Python virtual environment |
| Managed nodes | `target1`, `target2`: Docker containers from `ubuntu:latest` (Ubuntu 26.04) with OpenSSH server, Python 3 and sudo |
| SSH user | `ansible`, with passwordless sudo (lab only, not for production) |
| Authentication | SSH key `~/.ssh/ansible_lab_ed25519`. The private key stays on the Mac and is **never** committed |
| Port mapping | Both containers listen on port 22 inside. The Mac reaches them through ports 2222 and 2223 |

> **Lab note:** the containers run `sleep infinity` as their main process, so the SSH server does not start by itself after a container or Docker restart. If Ansible reports `UNREACHABLE ... Connection refused`, start it again:
> ```bash
> docker exec target1 service ssh start
> docker exec target2 service ssh start
> ```

---

## How to run a lesson

```bash
# 1. Activate the Python virtual environment that has Ansible installed
source ~/Documents/Work/Ansible/.venv/bin/activate

# 2. Go into a lesson folder (each one has its own ansible.cfg)
cd 05-variables-and-facts

# 3. Check connectivity
ansible all -m ansible.builtin.ping
```

Always run commands **from inside the lesson folder**. Ansible reads the `ansible.cfg` in the current folder, and that file points to the shared inventory in `../inventory/hosts.ini`.

---

## Lessons

| # | Lesson | Topics | Status |
|---|---|---|---|
| 01 | [The ansible.cfg file](01-ansible-cfg/) | Config file, search order, `ansible-config` | ✅ Done |
| 02 | [Ad-hoc commands](02-adhoc-commands/) | Modules, `ok` vs `changed`, idempotency, `command` vs `shell`, become | ✅ Done |
| 03 | [Packages and users](03-packages-and-users/) | `apt`, `user`, privilege escalation | ✅ Done |
| 04 | [First playbook](04-first-playbook/) | Plays, tasks, `ansible-playbook`, PLAY RECAP | ✅ Done |
| 05 | [Variables and facts](05-variables-and-facts/) | `vars`, Jinja2 `{{ }}`, extra vars, facts, `debug` | ✅ Done |
| 06 | [Conditionals and loops](06-conditionals-and-loops/) | `when`, `register`, `stat`, `loop`, `loop_control` | ✅ Done |
| 07 | [Templates](07-templates/) | `template`, Jinja2 `if`/`for`/filters, `vars_files`, `--check --diff` | ✅ Done |
| 08 | [Handlers](08-handlers/) | `notify`, `handlers`, validate + reload, `changed_when` | 🚧 In progress |

### Coming next
Ansible Vault · Roles and collections · Mini project · AWX

---

## Repository structure

```
ansible-hands-on/
├── README.md
├── .gitignore
├── inventory/
│   └── hosts.ini              # one inventory shared by all lessons
├── 01-ansible-cfg/
├── 02-adhoc-commands/
├── 03-packages-and-users/
├── 04-first-playbook/
├── 05-variables-and-facts/
├── 06-conditionals-and-loops/
├── 07-templates/
└── 08-handlers/
```

## Security notes

- No private keys, passwords or vault password files are stored in this repo (see `.gitignore`).
- The inventory only holds the **path** to the SSH key, written as `~/.ssh/...`.
- Passwordless sudo is used only because this is an isolated local lab.
