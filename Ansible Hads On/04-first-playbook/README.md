# 04 · My first playbook

## Goal
Turn one-off ad-hoc commands into a repeatable, reviewable YAML file (a **playbook**) and learn to read its output.

## Why playbooks?
Ad-hoc commands are quick, but you can't reliably repeat them, review them or keep them in Git. A playbook describes the **desired state** step by step. Run it 100 times and the result is the same.

> iOS comparison: an ad-hoc command is like trying a line in a Playground; a playbook is code committed to the project.

## From ad-hoc command to playbook

```
ansible  ubuntu  -b  -m ansible.builtin.file  -a "path=/opt/demo state=directory mode=0755"
           │      │        │                        │
           ▼      ▼        ▼                        ▼
         hosts: become:  module name           module arguments (as YAML key: value)
```

## The playbook: [`setup_basics.yml`](setup_basics.yml)

| Part | Meaning |
|---|---|
| `---` | Start of the YAML document |
| `- name: ...` | The play. The `-` is there because a playbook is a **list of plays** |
| `hosts: ubuntu` | Run on the `[ubuntu]` group from the inventory |
| `become: true` | Play level: every task runs with sudo (all four tasks need root) |
| `tasks:` | Steps, run **top to bottom**; each task finishes on all hosts before the next starts |

### The four tasks

1. **`ansible.builtin.apt`**: installs `tree` and `htop` in **one** task, using a YAML list for `name:` (one cache check, one apt run).
2. **`ansible.builtin.user`**: makes sure user `deploy` exists with `/bin/bash`. It creates `/home/deploy` by default, and Ubuntu also creates a group called `deploy`.
3. **`ansible.builtin.file`**: makes sure `/home/deploy/scripts` is a directory owned by `deploy:deploy` with mode `"0750"`.
4. **`ansible.builtin.copy`**: writes `README.txt` with the text `Managed by Ansible`, owner `deploy:deploy`, mode `"0640"`.

> **Always quote file modes** (`"0750"`). Unquoted, YAML can read `0750` as a number in another base, and the permissions come out wrong.

## Commands and results

```bash
ansible-playbook setup_basics.yml --syntax-check
```
```
playbook: setup_basics.yml
```

**Run 1**
```bash
ansible-playbook setup_basics.yml
```
```
TASK [Gathering Facts] ...... ok
TASK [apt] .................. changed
TASK [user] ................. changed
TASK [file] ................. changed
TASK [copy] ................. changed

PLAY RECAP
target1 : ok=5  changed=4  unreachable=0  failed=0  skipped=0  rescued=0  ignored=0
target2 : ok=5  changed=4  unreachable=0  failed=0  skipped=0  rescued=0  ignored=0
```

**Run 2 (idempotency check)**
```
PLAY RECAP
target1 : ok=5  changed=0  unreachable=0  failed=0  skipped=0  rescued=0  ignored=0
target2 : ok=5  changed=0  unreachable=0  failed=0  skipped=0  rescued=0  ignored=0
```

**Verify**
```bash
ansible all -b -m ansible.builtin.command -a "ls -l /home/deploy/scripts"
```
```
target1 | CHANGED | rc=0 >>
total 4
-rw-r----- 1 deploy deploy 18 Dec 19 16:50 README.txt
```
(`-b` is needed because a user's home folder isn't readable by other users.)

### How to read PLAY RECAP
`ok` counts **every successful task, including the changed ones**. `ok=5 changed=4` = 5 tasks succeeded, 4 of them changed something. A good playbook shows `changed=0` on the second run.

## Improvements applied after review
- Task names describe a **state**, not an action (`Ensure README.txt exists...` instead of `Copy README.txt file`), and the typo `Insure ... is install` is fixed. Task names appear in logs and AWX job output, so they matter.
- `content: |` (YAML block scalar) adds the newline at the end of the file. The first version wrote 18 bytes with no final newline. After this change the copy task reports `changed` once, then `ok` again.
- `copy` decides green or yellow by comparing a **checksum** of the wanted content with the existing file, then checking owner and mode.

## Question

**What if the directory task ran before the user task?**
The `file` module would try to set owner `deploy`, which doesn't exist yet, and fail (`chown failed: failed to look up user deploy`). When a task fails on a host, Ansible stops the remaining tasks **on that host**, and the recap shows `failed=1`. Order matters: create the user first.

## What I learned
- A playbook is a list of plays; a play maps hosts to a list of tasks.
- Indentation is the structure in YAML.
- Run `--syntax-check` before running a playbook.
- Check PLAY RECAP first, and expect `changed=0` on the second run.
- Read module docs with `ansible-doc <module>` (`=` marks required options, `-` optional ones; the EXAMPLES section is the quickest way in).
