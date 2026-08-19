
---
title: "SSH Workflows | InstaVM"

# SSH into any VM with account-level keys

add\_ssh\_key() registers your public key once. Every VM returns ssh\_host, ssh\_user, and ssh\_port in the creation response. Connect directly, run commands, manage state — no SDK required after setup.

Start Free Read Docs

Account-level

Key scope

ssh\_host + ssh\_port

Per VM

add/list/delete

Key management

ssh workflows

$client.add\_ssh\_key('ssh-ed25519 AAAAC3...')

↳key registered \| fingerprint: SHA256:x4f2...

$vm = client.vms.create(wait=True)

↳ssh\_host: vm-abc123.instavm.io \| ssh\_port: 22

$ssh root@vm-abc123.instavm.io

↳connected \| Linux 5.10 \| python 3.11 \| node 20

$pip install eval-harness && python eval.py

↳eval complete \| results in /tmp/output.json

$

Capabilities

### Account-level SSH keys

add\_ssh\_key(public\_key) registers a key to your account. All VMs accept it. list\_ssh\_keys() and delete\_ssh\_key(key\_id) for rotation.

### Connection info in VM response

vms.create() returns ssh\_host, ssh\_user, and ssh\_port. Connect with standard ssh -i ~/.ssh/id\_rsa user@host -p port.

### Full terminal access

Once connected, you have a full Linux shell. Install packages, run scripts, inspect state. Same VM as the API operates on.

### Script-friendly

Combine with shell loops and cron. ssh user@host 'instavm vm snapshot ...' works. No SDK dependency for operational tasks.

SDK reference

ssh-instavm-dev.py

Key setupSSH session

pythonKey setup

```
1from instavm import InstaVM
2
3client = InstaVM(api_key="sk_instavm_...")
4
5# Register SSH key (account-level, works on all VMs)
6client.add_ssh_key("ssh-ed25519 AAAAC3Nza... user@laptop")
7
8# Create VM and get SSH connection info
9vm = client.vms.create(wait=True)
10print(f"ssh {vm['ssh_user']}@{vm['ssh_host']} -p {vm['ssh_port']}")
11
12# List and manage keys
13keys = client.list_ssh_keys()
14# client.delete_ssh_key(key_id=keys[0]["id"])

How it works

## Register key, create VM, connect

01

### Register your SSH key

client.add\_ssh\_key('ssh-ed25519 AAAA...') adds your public key. It applies to all VMs on the account. Do this once.

02

### Create a VM

vms.create() returns ssh\_host, ssh\_user, ssh\_port. Or use the session-backed client — same VM, same SSH access.

03

### Connect and work

ssh -i ~/.ssh/id\_rsa user@host -p 22. Full shell access. Snapshot, clone, and manage from the terminal.

## Get started with InstaVM

Free tier available. No credit card required. VMs provision in under 200ms.

Start Free All Solutions

We use cookies to improve your experience. See our cookie policy.

DeclineAccept
