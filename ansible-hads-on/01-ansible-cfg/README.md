# 01 · The Ansible configuration file (`ansible.cfg`)

## Goal
Stop typing `-i inventory/hosts.ini` in every command by letting Ansible read its settings from a project config file.

## Concepts

**What is it?** `ansible.cfg` is a small settings file (INI format: `[section]` + `key = value`) that controls how Ansible behaves when you run it from a project folder.

**Why use it?**
- Less typing, and no risk of pointing at the wrong inventory.
- The whole team gets the same behaviour, because the file lives in Git with the project.
- Almost every real Ansible project has one in its root folder.

**How Ansible finds it** (the first file found wins; the files are **not** merged):

```
1. ANSIBLE_CONFIG environment variable (if set)
2. ./ansible.cfg        ← in the CURRENT folder of the terminal
3. ~/.ansible.cfg       ← in the home folder
4. /etc/ansible/ansible.cfg
```

Two details that matter:
- "Current folder" means where your terminal **is** when you run the command, not where the inventory is.
- Relative paths inside `ansible.cfg` count from the **config file's location**.

## File in this lesson

`ansible.cfg`
```ini
[defaults]
inventory = ../inventory/hosts.ini
```

> In the original lesson the inventory sat next to the config (`inventory = ./inventory/hosts.ini`). In this repo, one inventory is shared by all lessons, so the path goes one folder up.

## Commands and results

**1. Which config file is Ansible using?**
```bash
ansible --version
```
```
ansible [core 2.21.5]
  config file = .../01-ansible-cfg/ansible.cfg
  ...
```

**2. Which settings did I change, and where did each value come from?**
```bash
ansible-config dump --only-changed
```
```
CONFIG_FILE() = .../ansible.cfg
DEFAULT_HOST_LIST(.../ansible.cfg) = ['.../inventory/hosts.ini']
```
The part in brackets is where the value came from. This is the first thing to check when a setting doesn't behave as expected.

**3. Ping without `-i`**
```bash
ansible all -m ansible.builtin.ping
```
```
target1 | SUCCESS => { "changed": false, "ping": "pong" }
target2 | SUCCESS => { "changed": false, "ping": "pong" }
```

**4. Running from a folder that has no `ansible.cfg`** (I tested this from inside the `inventory/` folder)
```
[WARNING]: No inventory was parsed, only implicit localhost is available
[WARNING]: provided hosts list is empty, only localhost is available. Note that the implicit localhost does not match 'all'
```
Ansible itself was found, but it found no `ansible.cfg`, so it had no inventory to read.

## What I learned
- Ansible picks **one** config file using a fixed search order. The project's `./ansible.cfg` beats `~/.ansible.cfg`, and only the `ANSIBLE_CONFIG` variable beats both.
- `ansible --version` and `ansible-config dump --only-changed` show exactly which config file and which values are in use.
- Always run Ansible from the folder that contains the project's `ansible.cfg`.

## Common mistakes

| Symptom | Cause |
|---|---|
| `config file = None` | The file was saved as `ansible.cfg.txt`, or in the wrong folder |
| `provided hosts list is empty` | Running from the wrong folder, or a typo such as `[default]` instead of `[defaults]` |
| `command not found: ansible` | The virtual environment is not active |
