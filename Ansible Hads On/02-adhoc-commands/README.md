# 02 · Ad-hoc commands, modules and idempotency

## Goal
Understand what happens when Ansible runs a module, what `ok` vs `changed` means, when to use `command` vs `shell`, and how become (sudo) works.

## Anatomy of an ad-hoc command

```
ansible  all      -m ansible.builtin.file   -a "path=/tmp/x state=directory"   -b
         │         │                         │                                   │
       which     which tool                 that tool's                     run it
       hosts     (module)                   settings (arguments)            with sudo
```

Always write the full module name (FQCN, *Fully Qualified Collection Name*), e.g. `ansible.builtin.file` instead of `file`. The short name works, but the FQCN is the standard and avoids confusion between collections.

## What happens behind the scenes

```
Mac (control node)                                   target (managed node)
───────────────────                                  ─────────────────────
1. Reads ansible.cfg → inventory
2. Builds the module (a small Python program)
3. Connects over SSH ──────────────────────────────►  4. Copies the module to a temporary folder
                                                     5. Runs it with /usr/bin/python3 (via sudo if become is on)
                                                     6. Module checks: "Is it already in the state I was asked for?"
                                                        If not → it makes the change
7. Prints the result ◄──────────── JSON result ─────  8. Deletes the temporary folder
```

This is why managed nodes need Python, and why Ansible is called **agentless**: nothing stays installed or running on the target.

## Result statuses

| Status | Meaning |
|---|---|
| `SUCCESS` / `"changed": false` (green) | Already correct, nothing done |
| `CHANGED` / `"changed": true` (yellow) | Something was changed |
| `FAILED` (red) | The module ran but couldn't do the job |
| `UNREACHABLE` | SSH didn't work, so the module never ran |

## Idempotency
Running the same thing many times gives the same end result; only the first run changes something.
- `view.isHidden = true` → idempotent
- `counter += 1` → not idempotent

Good modules (`file`, `apt`, `user`, `copy`…) check the current state first, so they are idempotent.

## `command` vs `shell`

| Module | Runs through a shell? | Pipes, `>`, `&&`, `$VAR` | Idempotent? |
|---|---|---|---|
| `ansible.builtin.command` | No | ❌ | No, always reports `CHANGED` |
| `ansible.builtin.shell` | Yes (`/bin/sh`) | ✅ | No, always reports `CHANGED` |

Rule: use a purpose-built module whenever one exists → `command` when none fits → `shell` only when you need shell features.

## Commands and results

**1. Create a directory with the `file` module**
```bash
ansible target1 -m ansible.builtin.file -a "path=/tmp/ansible_demo state=directory"
```
```
target1 | CHANGED => {
    "changed": true,
    "owner": "root",
    "path": "/tmp/ansible_demo",
    "state": "directory",
    ...
}
```
The owner was `root` because, at that time, the inventory had `ansible_become=true` (fixed in lesson 03). A second run reports `SUCCESS` with `"changed": false`, because the directory already exists.

Clean up:
```bash
ansible target1 -m ansible.builtin.file -a "path=/tmp/ansible_demo state=absent"
```

**2. A pipe with `command` fails**
```bash
ansible target1 -m ansible.builtin.command -a 'ls /etc | wc -l'
```
```
target1 | FAILED | rc=2 >>
... (long directory listing) ...
ls: cannot access '|': No such file or directory
ls: cannot access 'wc': No such file or directory
```
Without a shell, `|` is plain text, so `ls` received four arguments:

```
ls   /etc   |   wc   -l
     │      │   │    └─ "-l" became ls's own option "long format" (that's why the listing was detailed)
     │      │   └────── looked for a file called "wc"  → not found
     │      └────────── looked for a file called "|"   → not found
     └───────────────── listed normally
```
Two "files" were missing, so `ls` exited with code 2, and Ansible marked the task `FAILED`.

The `shell` version works, because `/bin/sh` understands the pipe:
```bash
ansible target1 -m ansible.builtin.shell -a 'ls /etc | wc -l'
```
> Use **single quotes** around the arguments, so the Mac's own shell doesn't change them before Ansible sees them.

**3. Who am I on the target?**
```bash
ansible target1 -m ansible.builtin.command -a whoami
```
```
target1 | CHANGED | rc=0 >>
root
```
`root` even without `-b`, because the inventory forced become for every task. Lesson 03 fixes this.

## Questions

**Why does `file` report green on its second run, while `command` reports `CHANGED` every time?**
`file` checks the current state before acting; the directory already existed, so it did nothing. `command` can't know what the command did, so it always assumes something changed.

**Which module counts the error lines in a log with `grep error /var/log/app.log | wc -l`?**
`shell`, because the pipe is a shell feature. In playbooks, `changed_when: false` stops read-only commands from reporting `CHANGED`.

## What I learned
- A module is a small Python program that Ansible copies to the target, runs and then deletes.
- Prefer modules that describe a **state** (`file`, `apt`, `user`) over raw commands.
- `command` doesn't understand shell syntax; `shell` does. Both always report `CHANGED`.
- Read the error lines, not only the final status.
