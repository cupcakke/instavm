
---
title: "Volumes | InstaVM Documentation"

Skip to main content

On this page

The `volumes` manager handles persistent storage: lifecycle, files, checkpoints, and VM mounts.

## Create volume ​

```python
from instavm import InstaVM

client = InstaVM("your_api_key")

volume = client.volumes.create(
    name="project-data",
    quota_bytes=10 * 1024 * 1024 * 1024,
)
print(volume["id"])
```

## List and get ​

Use `refresh_usage=True` when you need up-to-date `used_bytes`.

volumes = client.volumes.list(refresh_usage=True)
for v in volumes:
    print(v["id"], v["name"], v["used_bytes"], v["quota_bytes"])

volume = client.volumes.get(
    volume_id="vol_abc123",
    refresh_usage=True,
print(volume)

## Update and delete ​

updated = client.volumes.update(
    name="project-data-v2",
    quota_bytes=20 * 1024 * 1024 * 1024,
print(updated["name"])

client.volumes.delete(volume_id="vol_abc123")

## File operations ​

### upload\_file(volume\_id, file\_path, path, overwrite=False) ​")

client.volumes.upload_file(
    file_path="./README.md",
    path="docs/README.md",
    overwrite=True,

### list\_files(volume\_id, prefix="", recursive=True, limit=1000) ​")

files = client.volumes.list_files(
    prefix="docs/",
    recursive=True,
    limit=1000,

for f in files:
    print(f["path"], f["size"])

### download\_file(volume\_id, path, local\_path=None, decode\_base64=True) ​")

payload = client.volumes.download_file(
print(payload["filename"], payload["size"])

Save directly to disk:

saved = client.volumes.download_file(
    local_path="./README.copy.md",
print(saved["local_path"], saved["saved_bytes"])

### delete\_file(volume\_id, path) ​")

client.volumes.delete_file(

## Checkpoints ​

### create\_checkpoint(volume\_id, name=None) ​")

checkpoint = client.volumes.create_checkpoint(
    name="pre-release",
print(checkpoint["id"], checkpoint["status"])

### list\_checkpoints(volume\_id) ​")

checkpoints = client.volumes.list_checkpoints(volume_id="vol_abc123")
for cp in checkpoints:
    print(cp["id"], cp.get("name"), cp["status"])

### delete\_checkpoint(volume\_id, checkpoint\_id) ​")

client.volumes.delete_checkpoint(
    checkpoint_id="cp_123",

## VM volume attachments ​

### mount\_volume(vm\_id, volume\_id, mount\_path, mode="rw", checkpoint\_id=None, wait=True) ​")

mount = client.vms.mount_volume(
    vm_id="vm_abc123",
    mount_path="/data",
    mode="rw",
    checkpoint_id=None,
    wait=True,
print(mount)

### list\_volumes(vm\_id) ​")

mounted = client.vms.list_volumes(vm_id="vm_abc123")
for m in mounted:
    print(m["volume_id"], m["mount_path"], m["mode"], m["status"])

### unmount\_volume(vm\_id, volume\_id, mount\_path, wait=True) ​")

`mount_path` is required by the API.

client.vms.unmount_volume(

## Typical flow ​


vol = client.volumes.create("dataset", 5 * 1024 * 1024 * 1024)
vol_id = vol["id"]

client.volumes.upload_file(vol_id, "./train.csv", "datasets/train.csv", overwrite=True)
cp = client.volumes.create_checkpoint(vol_id, "before-training")

vm = client.vms.create(wait=True)
vm_id = vm["vm_id"]

client.vms.mount_volume(vm_id, vol_id, "/data", mode="rw", checkpoint_id=cp["id"], wait=True)
# run workload...
client.vms.unmount_volume(vm_id, vol_id, "/data", wait=True)

## Next steps ​

- VM Management \-\- VM lifecycle operations
- Concepts: Volumes \-\- storage model and limitations
- REST API Reference \-\- endpoint-level schema reference

- Create volume
- List and get
- Update and delete
- File operations
  - upload\_file(volume\_id, file\_path, path, overwrite=False)
  - list\_files(volume\_id, prefix="", recursive=True, limit=1000)
  - download\_file(volume\_id, path, local\_path=None, decode\_base64=True)
  - delete\_file(volume\_id, path)
- Checkpoints
  - create\_checkpoint(volume\_id, name=None)
  - list\_checkpoints(volume\_id)
  - delete\_checkpoint(volume\_id, checkpoint\_id)
- VM volume attachments
  - mount\_volume(vm\_id, volume\_id, mount\_path, mode="rw", checkpoint\_id=None, wait=True)
  - list\_volumes(vm\_id)
  - unmount\_volume(vm\_id, volume\_id, mount\_path, wait=True)
- Typical flow
- Next steps
