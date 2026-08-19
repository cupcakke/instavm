
---
title: "Create Session | InstaVM Documentation"

Skip to main content

On this page

```text
POST /v1/sessions/session
```

Creates a new session for a user given an API key.

Args:
api\_key: User's API key
vm\_lifetime\_seconds: How long the VM will live (in seconds) from spawn time.
Min: 20s, Max: 86400s (24h), Default: 300s (5min)
memory\_mb: VM memory in MB (128-8192). Default: uses system default.
Memory is hotplugged after VM restore if virtio-mem is configured.
vcpu\_count: VM vCPU count (1, 2, 4, 6, 8). Default: 2.
Determines which snapshot folder to use (snap1, snap2, snap4, snap6, snap8).
metadata: Optional user-defined metadata for filtering (key-value pairs).
env: Optional environment variables to set in the VM (key-value pairs).
If provided, a VM will be spawned immediately and the env vars will be configured.
Env vars persist across all executions in this session.

## Request Body ​

Required: Yes

#### application/json ​

Resolved schema:

```json
{
  "properties": {
    "api_key": {
      "type": "string",
      "title": "Api Key"
    },
    "vm_lifetime_seconds": {
      "anyOf": [\
        {\
          "type": "integer"\
        },\
          "type": "null"\
        }\
      ],
      "title": "Vm Lifetime Seconds"
    "memory_mb": {
      "title": "Memory Mb"
    "vcpu_count": {
      "title": "Vcpu Count"
    "metadata": {
          "type": "object"\
      "title": "Metadata"
    "env": {
          "additionalProperties": {\
            "type": "string"\
      "title": "Env"
    }
  "type": "object",
  "required": [\
    "api_key"\
  "title": "CreateSessionRequest"

Field details:

| Field | Type | Required | Description | Constraints |
| --- | --- | --- | --- | --- |
| `api_key` | `string` | Yes |  |  |
| `vm_lifetime_seconds` | `integer | null` | No |  | nullable |
| `memory_mb` | `integer | null` | No |  | nullable |
| `vcpu_count` | `integer | null` | No |  | nullable |
| `metadata` | `object | null` | No |  | nullable |
| `env` | `object<string, string> | null` | No |  | nullable |
| `env.*` | `string` | No |  |  |

## Responses ​

### 200 ​

Successful Response



    "session_id": {
      "format": "uuid",
      "title": "Session Id"
    "session_id"\
  "title": "CreateSessionResponse"


| `session_id` | `string` | Yes |  | format=uuid |

### 422 ​

Validation Error



    "detail": {
      "items": {
          "loc": {
              ]
            "type": "array",
            "title": "Location"
          "msg": {
            "title": "Message"
          "type": {
            "title": "Error Type"
          "loc",\
          "msg",\
          "type"\
        "title": "ValidationError"
      "title": "Detail"
  "title": "HTTPValidationError"


| `detail` | `array<object>` | No |  |  |
| `detail[]` | `object` | No |  |  |
| `detail[].loc` | `array<string | integer>` | No |  |  |
| `detail[].loc[]` | `string | integer` | No |  |  |
| `detail[].msg` | `string` | No |  |  |
| `detail[].type` | `string` | No |  |  |

- Request Body
- Responses
  - 200
  - 422
