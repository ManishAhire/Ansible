# 06 · Conditionals (`when`) and loops

## Goal
Make a playbook **decide** (run a task only when a condition is true) and **repeat** (run one task for many items), so a single playbook can onboard a whole team.

## 1. Conditionals: `when`

A task with `when:` runs only if the condition is true. Otherwise Ansible **skips** it, and PLAY RECAP counts it as `skipped`.

```yaml
- name: Install extra packages on Debian-family systems only
  ansible.builtin.apt:
    name: "{{ extra_packages }}"
    state: present
  when: ansible_facts['os_family'] == "Debian"
```

**Important:** `when:` is already a Jinja2 expression, so you write **no `{{ }}`** inside it.
```yaml
when: install_extras            # ✅
when: "{{ install_extras }}"    # ❌ Ansible warns about this
```

### Writing conditions

| Need | Example |
|---|---|
| Equal / not equal | `inventory_hostname == "target1"` / `!=` |
| Boolean variable | `install_extras` · `not install_extras` |
| Several conditions, all must be true (AND) | a YAML list under `when:` (see below) |
| Either one (OR) | `a == 1 or b == 2` |
| Value in a list | `"htop" in packages` |
| Variable exists | `my_var is defined` |
| Compare numbers | `ansible_facts['distribution_major_version'] \| int >= 24` |

AND written as a list:
```yaml
when:
  - install_extras
  - ansible_facts['os_family'] == "Debian"
```

⚠️ **Many facts are text, not numbers.** `distribution_major_version` is `"26"` (a string). Use `| int` before comparing it with a number.

### `register`: use a task's result in a later condition
```yaml
- name: Check whether the README exists
  ansible.builtin.stat:
    path: /home/deploy/scripts/README.txt
  register: readme             # store this task's result in a variable called "readme"

- name: Report it
  ansible.builtin.debug:
    msg: "README is present"
  when: readme.stat.exists     # stat returns stat.exists = true/false
```
`ansible.builtin.stat` only **reads** information about a file and never changes anything. Use `debug: var: readme` once to see everything it returns.

## 2. Loops: `loop`

`loop:` runs the **same task once per item**. Inside the task, the current item is called `item`.

```yaml
- name: Ensure project folders exist
  ansible.builtin.file:
    path: "/opt/{{ item }}"
    state: directory
  loop:
    - app1
    - app2
```

### Looping over a list of dictionaries (the real-world pattern)
```yaml
vars:
  team_users:
    - name: alice
      shell: /bin/bash
    - name: bob
      shell: /bin/sh

tasks:
  - name: Ensure team users exist
    ansible.builtin.user:
      name: "{{ item.name }}"
      shell: "{{ item.shell }}"
      state: present
    loop: "{{ team_users }}"
    loop_control:
      label: "{{ item.name }}"   # show only the name in the output, not the whole dictionary
```

> iOS comparison: `for user in teamUsers { createUser(user.name, user.shell) }`. Each `item` is like one struct in an array.

### `loop` + `when` together
The condition is checked **for each item**:
```yaml
loop: "{{ team_users }}"
when: item.admin               # runs only for items where admin is true
```
Output shows `skipping: [target1] => (item=bob)` for the others.

### When NOT to loop
If a module accepts a list (like `apt`'s `name:`), give it the list. That's one run instead of many (lesson 05). Use `loop` for modules that handle one thing per call: `user`, `file`, `copy`…

> You may see `with_items:` in older tutorials. `loop:` is the modern form.

## Exercise

Write `team_onboarding.yml` (one play, `hosts: ubuntu`, `become: true`) with these variables:

```yaml
team_users:
  - name: alice
    shell: /bin/bash
    admin: true
  - name: bob
    shell: /bin/sh
    admin: false
  - name: carol
    shell: /bin/bash
    admin: false
extra_packages:
  - curl
  - jq
install_extras: true
```

Tasks:
- [x] **1.** Create every user in `team_users` with their shell (loop over the dictionaries, with `loop_control` label)
- [x] **2.** Add **only admins** to the `sudo` group (`user` module with `groups: sudo` and `append: true`, plus `when`)
- [x] **3.** Make sure `/home/<user>/projects` exists for every user, owned by that user, mode `"0750"`
- [x] **4.** Install `extra_packages` only when `install_extras` is true **and** the OS family is Debian (two conditions as a list)
- [x] **5.** Print `I am the first server` **only on target1**
- [x] **6.** Use `stat` + `register` to check whether `/home/deploy/scripts/README.txt` exists, and print a message only if it does

⚠️ `append: true` matters. Without it, `groups:` **replaces** all of the user's extra groups instead of adding one.

Runs:
- [x] `--syntax-check`, then run. **Predict first:** how many `skipped` per host?
- [x] Run again. Expect `changed=0`
- [x] Run with `-e '{"install_extras": false}'`. Predict which task is skipped
- [x] Run with `-e "install_extras=false"`. **Predict, then observe.** Is the result the same as the JSON version? Why?
- [x] Verify: `ansible all -m ansible.builtin.command -a "id alice"` and `id bob`
- [x] Clean up: write a small `cleanup.yml` that removes the three users (`state: absent`, `remove: true`) using a loop


## Results

**Run (second run, users already existed)**
```
TASK [Ensure only admin added to sudo group]
ok: [target1] => (item=alice)
skipping: [target1] => (item=bob)
skipping: [target1] => (item=carol)

TASK [Print target1]
skipping: [target2]
ok: [target1] => { "msg": "I am the first server" }

PLAY RECAP
target1 : ok=7  changed=0  skipped=0
target2 : ok=6  changed=0  skipped=1
```
My prediction was "3 skipped per host". Wrong, because **PLAY RECAP counts tasks, not loop items**:
- A loop task where **some** items ran counts as `ok` (the sudo task on both hosts).
- A task counts as `skipped` only when **every** item / the whole task was skipped.
- target2's one skip is "Print target1".

**With `-e '{"install_extras": false}'`** (JSON = real boolean): the package task was skipped → target1 `skipped=1`, target2 `skipped=2`.

**Verify**
```
target1 | uid=1003(alice) gid=1003(alice) groups=1003(alice),27(sudo)
target1 | uid=1004(bob) gid=1004(bob) groups=1004(bob)
```
Only alice is in `sudo`, and `append: true` kept her own group.

**Cleanup (`cleanup.yml`)**: `changed=1` per host even though 3 users were removed. Again, one task = one count.

## The `-e "install_extras=false"` surprise

This run **also skipped** the package task, but for a dangerous reason.

`key=value` always passes **text**, so `install_extras` became the string `"false"`. My condition was `install_extras == true`:

```
"false" == true   →  false   (a string is never equal to a boolean)  → skipped
"true"  == true   →  false   → ALSO skipped!
```

So `-e "install_extras=true"` would silently skip the install too. The condition looks like it works, but it can never be true for text input. I tested both forms:

| `-e` value | `when: install_extras == true` | `when: install_extras` | `when: install_extras \| bool` |
|---|---|---|---|
| `install_extras=true` (text) | skipped ❌ silent bug | **error**: "Conditionals must have a boolean result" | runs ✅ |
| `install_extras=false` (text) | skipped | **error** | skipped ✅ |
| `{"install_extras": true}` (JSON) | runs | runs | runs ✅ |

Newer Ansible versions (2.19+) refuse a condition that gives text instead of true/false. That loud error is better than a silent skip.

**Industry fix:** for variables that may come from `-e` or AWX surveys, write `when: install_extras | bool`. The `bool` filter turns `"true"`, `"yes"`, `"1"` into true and `"false"`, `"no"`, `"0"` into false.

## Review notes
- `== true` is not needed: write `when: item.admin`, `when: readme.stat.exists`. Linters flag `== true`.
- Task 3 (`/home/<user>/projects`) and the second condition on task 4 (`os_family == "Debian"`) were missing.
- `user:` works because it's an alias of `name:` in the user module, but `name:` is the documented, standard form.
- Add `loop_control: label` to every loop, or the output prints the whole dictionary.
- `cleanup.yml` repeats the user list. Lesson 07 moves shared data into a `vars_files` file.

## Questions
1. **`ok` vs `skipped`:** `ok` = the task ran successfully and changed nothing. `skipped` = its `when` was false, so it never ran on that host.
2. **Why run 4 differed:** see above. Text vs boolean.

## What I learned
- `when` = if, `loop` = for. Conditions are checked per item inside a loop.
- `register` + `stat` lets a playbook react to the current state of a file.
- PLAY RECAP counts tasks, not loop items.
- `-e key=value` passes text. Use JSON, or `| bool`, for true/false values.
- `groups:` without `append: true` replaces a user's groups.
