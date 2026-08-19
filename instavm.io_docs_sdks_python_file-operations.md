
---
title: "File Operations | InstaVM Documentation"

Skip to main content

On this page

Upload files to a sandbox and download results back to your local machine.

## upload\_file(file\_path, remote\_path, recursive=False) ​")

Upload a local file to the VM:

```python
from instavm import InstaVM

with InstaVM('your_api_key') as vm:
    result = vm.upload_file(
        file_path='/path/to/local/file.txt',
        remote_path='/app/file.txt'
    )
    print(f"Uploaded {result['filename']}, {result['size']} bytes")

    # Use the file in code
    vm.execute("with open('/app/file.txt') as f: print(f.read())")
```

## download\_file(filename, local\_path=None) ​")

Download a file from the VM:

    # Create a file on the VM
    vm.execute("with open('/app/output.txt', 'w') as f: f.write('Hello World')")

    # Download to local path
    result = vm.download_file(
        filename='/app/output.txt',
        local_path='/path/to/local/output.txt'
    print(f"Downloaded {result['filename']}, {result['size']} bytes")

### Get content without saving ​

result = vm.download_file(filename='/app/output.txt')
print(f"Content: {result['content']}")

## Handling binary files ​

For images, PDFs, and other binary outputs:

import os

    vm.execute("""
import matplotlib.pyplot as plt
import numpy as np

x = np.linspace(0, 10, 100)
plt.plot(x, np.sin(x))
plt.savefig('/app/plot.png', dpi=150)
print("Plot saved")
    """)

    vm.download_file(
        filename='/app/plot.png',
        local_path='plot.png'
    print(f"Downloaded {os.path.getsize('plot.png')} bytes")

## File paths ​

Files in the sandbox use standard Linux paths. The default working directory is `/app`.

| Path | Description |
| --- | --- |
| `/app` | Default working directory |
| `/tmp` | Writable temporary directory |
| `/root` | Home directory in root-based images |

## Next steps ​

- Guide: File Operations \-\- end-to-end file workflow examples
- Code Execution \-\- running code that produces files

- upload\_file(file\_path, remote\_path, recursive=False)
- download\_file(filename, local\_path=None)
  - Get content without saving
- Handling binary files
- File paths
- Next steps
