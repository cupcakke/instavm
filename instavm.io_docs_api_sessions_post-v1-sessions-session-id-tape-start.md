
---
title: "Start Session Tape | InstaVM Documentation"

Skip to main content

On this page

```text
POST /v1/sessions/{session_id}/tape/start
```

## Authentication ​

Requires authentication via: `OAuth2PasswordBearer`.

## Parameters ​

| Name | In | Type | Required | Description | Constraints |
| --- | --- | --- | --- | --- | --- |
| `session_id` | `path` | `string` | Yes |  |  |
| `X-API-Key` | `header` | `string | null` | No |  | nullable |

## Request Body ​

Required: Yes

#### application/json ​

Resolved schema:

```json
{
  "properties": {
    "record_egress_content": {
      "type": "boolean",
      "title": "Record Egress Content",
      "default": false
    },
    "record_fs": {
      "title": "Record Fs",
      "default": true
    "retention_days": {
      "type": "integer",
      "maximum": 365,
      "minimum": 0,
      "title": "Retention Days",
      "default": 7
    }
  "type": "object",
  "title": "TapeStartRequest"

Field details:

| Field | Type | Required | Description | Constraints |
| --- | --- | --- | --- | --- |
| `record_egress_content` | `boolean` | No |  | default=false |
| `record_fs` | `boolean` | No |  | default=true |
| `retention_days` | `integer` | No |  | default=7, min=0, max=365 |

## Responses ​

### 200 ​

Successful Response



    "id": {
      "type": "string",
      "title": "Id"
    "session_id": {
      "anyOf": [\
        {\
          "type": "string"\
        },\
          "type": "null"\
        }\
      ],
      "title": "Session Id"
    "vm_id": {
      "title": "Vm Id"
    "parent_tape_id": {
      "title": "Parent Tape Id"
    "parent_step_id": {
          "type": "integer"\
      "title": "Parent Step Id"
    "status": {
      "title": "Status"
    "started_at": {
      "title": "Started At"
    "stopped_at": {
      "title": "Stopped At"
    "total_steps": {
      "title": "Total Steps",
      "default": 0
    "total_size_bytes": {
      "title": "Total Size Bytes",
    "retention_until": {
      "title": "Retention Until"
    "s3_prefix": {
      "title": "S3 Prefix"
    "workspace_volume_id": {
      "title": "Workspace Volume Id"
  "required": [\
    "id",\
    "status",\
    "started_at"\
  "title": "TapeInfo"


| `id` | `string` | Yes |  |  |
| `session_id` | `string | null` | No |  | nullable |
| `vm_id` | `string | null` | No |  | nullable |
| `parent_tape_id` | `string | null` | No |  | nullable |
| `parent_step_id` | `integer | null` | No |  | nullable |
| `status` | `string` | Yes |  |  |
| `started_at` | `string` | Yes |  |  |
| `stopped_at` | `string | null` | No |  | nullable |
| `total_steps` | `integer` | No |  | default=0 |
| `total_size_bytes` | `integer` | No |  | default=0 |
| `retention_until` | `string | null` | No |  | nullable |
| `s3_prefix` | `string | null` | No |  | nullable |
| `workspace_volume_id` | `string | null` | No |  | nullable |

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

- Authentication
- Parameters
- Request Body
- Responses
  - 200
  - 422
