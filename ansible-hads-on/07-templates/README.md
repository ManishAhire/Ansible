# 07 · Templates (Jinja2) and `vars_files`

## Goal
Generate configuration files that are **different on every server** (hostname, IP, environment, users) from one template, and keep shared data in a separate variables file.

## Why templates?
`copy` writes the same content everywhere. Real config files differ per server: each one has its own IP, name, memory limits, environment. A **template** is a file with placeholders that Ansible fills in for each host.

> iOS comparison: like string interpolation, `"Hello \(name)"`, but for a whole file, with `if` and `for` inside it.

## `copy` vs `template`

| | `ansible.builtin.copy` | `ansible.builtin.template` |
|---|---|---|
| Content | Fixed | Filled in per host from variables and facts |
| Source | `content:` or a file | A `.j2` file (Jinja2) |
| Typical use | Static files, scripts | Config files, web pages, messages |

## How it works

```
Mac (control node)                                          target1
──────────────────                                          ───────
templates/motd.j2  +  variables + target1's facts
            │
            ▼  Jinja2 renders the file ON THE MAC
     finished text for target1  ──── SSH copy ────────────►  /etc/motd
```
The template is rendered **on the control node**, then the finished file is copied. Like `copy`, `template` compares checksums, so it is idempotent: `ok` if nothing changed.

## Jinja2 syntax (three kinds of tags)

| Tag | Purpose | Example |
|---|---|---|
| `{{ ... }}` | Print a value | `{{ inventory_hostname }}` |
| `{% ... %}` | Logic: `if`, `for` | `{% if maintenance_mode %} ... {% endif %}` |
| `{# ... #}` | Comment (not written to the file) | `{# explain something #}` |

### Filters: transform a value with `|`

| Filter | Example | Result |
|---|---|---|
| `upper` | `{{ "dev" \| upper }}` | `DEV` |
| `default` | `{{ owner \| default("nobody") }}` | Fallback value if `owner` is undefined |
| `length` | `{{ team_users \| length }}` | `3` |
| `join` | `{{ ["a","b"] \| join(", ") }}` | `a, b` |

### `ansible_managed`
Put `{{ ansible_managed }}` at the top of a generated file. It prints a line saying that Ansible manages this file, a warning to anyone tempted to edit it by hand (their edit would be overwritten on the next run).

## Example template (an app config, not the exercise)

`templates/app.conf.j2`
```jinja
# {{ ansible_managed }}
[server]
name = {{ inventory_hostname }}
listen_ip = {{ ansible_facts['default_ipv4']['address'] | default('127.0.0.1') }}
workers = {{ ansible_facts['processor_vcpus'] * 2 }}
log_level = {{ log_level | default("info") | upper }}

[allowed_users]
{% for user in app_users %}
{{ user }}
{% endfor %}
{% if debug_mode %}

[debug]
enabled = true
{% endif %}
```

The task:
```yaml
- name: Ensure app config is up to date
  ansible.builtin.template:
    src: templates/app.conf.j2      # on the Mac, relative to the playbook
    dest: /etc/myapp/app.conf       # on the target
    owner: root
    group: root
    mode: "0644"
```

## `vars_files`: shared variables in their own file
Instead of repeating `team_users` in every playbook (as in lesson 06), put it in a file:

`vars/team.yml`
```yaml
team_users:
  - name: alice
    admin: true
```
And load it in the play:
```yaml
- name: Some play
  hosts: ubuntu
  vars_files:
    - vars/team.yml
```
The file contains plain variables only: no `---` play, no `tasks:`.

## Preview changes safely: `--check --diff`
```bash
ansible-playbook motd.yml --check --diff
```
- `--check`: **dry run**. Shows what *would* change, without changing anything.
- `--diff`: shows the line-by-line difference for files (`-` removed, `+` added).

Used in real work before every risky change.

## Exercise

Folder layout to create:
```
07-templates/
├── ansible.cfg
├── motd.yml
├── templates/
│   └── motd.j2
└── vars/
    └── team.yml
```

- [x] **`vars/team.yml`**: `team_users` (alice admin, bob, carol, same as lesson 06, shell not needed), `env_name: dev`, `maintenance_mode: false`
- [x] **`templates/motd.j2`** must produce, per host:
  - line 1: the `ansible_managed` comment
  - `Welcome to <inventory_hostname> (container <hostname fact>)`
  - `OS: <distribution> <version> | RAM: <memtotal_mb> MB | CPUs: <processor_vcpus>`
  - `Environment: DEV` (use the `upper` filter)
  - `Team (<number> people):` followed by one line per user, adding ` (admin)` after admins (`for` + `if`)
  - only when `maintenance_mode` is true: `*** MAINTENANCE IN PROGRESS ***`
- [x] **`motd.yml`**: one play, `hosts: ubuntu`, `become: true`, `vars_files`, one `template` task writing `/etc/motd` (`root:root`, `"0644"`)

Runs:
- [x] `--syntax-check`, then run. Then run again → `changed=0`
- [x] Look at the result: `ansible all -m ansible.builtin.command -a "cat /etc/motd"`
- [x] Preview turning maintenance on: `--check --diff -e '{"maintenance_mode": true}'`. **Predict first:** will `/etc/motd` change on the server?
- [x] Apply it for real (same `-e`, without `--check`), then run normally again to switch it off
- [x] Optional: SSH into target1 (`ssh -i ~/.ssh/ansible_lab_ed25519 -p 2222 ansible@127.0.0.1`) and see if the message appears at login

## Results

**Final `templates/motd.j2`**
```jinja
# {{ ansible_managed }}
Welcome to {{ inventory_hostname }} (container {{ ansible_facts['hostname'] }})
OS: {{ ansible_facts['distribution'] }} {{ ansible_facts['distribution_version'] }} | RAM: {{ ansible_facts['memtotal_mb'] }} MB | CPUs: {{ ansible_facts['processor_vcpus'] }}
Environment: {{ env_name | upper }}

Team ({{ team_users | length }} people):
{% for user in team_users %}
  - {{ user.name }}{{ ' (admin)' if user.admin else '' }}
{% endfor %}

{% if maintenance_mode %}
*** MAINTENANCE IN PROGRESS ***
{% endif %}
```

**`cat /etc/motd` on target1**
```
# Ansible managed
Welcome to target1 (container 9fb87e0b7546)
OS: Ubuntu 26.04 | RAM: 7840 MB | CPUs: 4
Environment: DEV

Team (3 people):
  - alice (admin)
  - bob
  - carol
```
Same template, different result on target2 (`container 540bbd2e9440`).

**`--check --diff -e '{"maintenance_mode": true}'`**
```
--- before: /etc/motd
+++ after: /Users/<me>/.ansible/tmp/ansible-local-.../motd.j2
@@ ... @@
+*** MAINTENANCE IN PROGRESS ***
changed: [target1]
```

## Mistakes I made (and fixed)
1. **`dest: /etc/motd.j2`**: `.j2` belongs only to the template on the Mac. The server file should have its real name (`/etc/motd`). Cleaned up the wrong file with `file: state=absent`.
2. **`{{ user.name | length }}` printed `5 3 5`**: `length` counted the letters in each name. The list length is `team_users | length`.
3. **Old-style facts** (`ansible_distribution`) caused a deprecation warning: *INJECT_FACTS_AS_VARS ... will be removed from ansible-core version 2.24*. Use `ansible_facts['distribution']`.
4. **Line breaks**: a template prints exactly what you write. One line in the template = one line in the file.

## The whitespace trap (tested)
The template module removes the line break right after a `{% ... %}` tag. So this:
```jinja
  - {{ user.name }}{% if user.admin %} (admin){% endif %}
```
renders as `  - alice (admin)  - bob  - carol` (all on one line). Use the inline form `{{ ' (admin)' if user.admin else '' }}` inside a line, and keep `{% if %}` / `{% for %}` on lines of their own.

## Questions
1. **Where is the template rendered?** On the **Mac**. The `--diff` header shows `after: /Users/<me>/.ansible/tmp/...`, a temporary file on the control node. Facts still work because they were collected from each target during Gathering Facts. Ansible then copies the finished file.
2. **Did `--check --diff` change the file?** No. Proof: the real run right after it showed the same change and `changed=1` again. If check mode had written the file, the real run would have been `ok`.

## What I learned
- `template` = `copy` + Jinja2: one template, a different file per host.
- `{{ }}` prints, `{% %}` is logic, filters (`upper`, `length`, `default`) transform values.
- `vars_files` keeps shared data in one place.
- `--check --diff` previews changes safely, and comparing it with the real run proves what happened.
- Watch line breaks around `{% %}` tags.
