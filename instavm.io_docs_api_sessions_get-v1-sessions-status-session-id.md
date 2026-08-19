
---
title: "Get Session Status | InstaVM Documentation"

Skip to main content

On this page

```text
GET /v1/sessions/status/{session_id}
```

Check if a session and its VM are alive.

This endpoint provides a simple aliveness check for a session, including:

- Whether the session exists
- Whether a VM is assigned
- Whether the VM is alive (active status)
- VM uptime and remaining lifetime

Args:
session\_id: Your session UUID

Returns:

- exists: True if session exists
- vm\_assigned: True if VM is assigned to this session
- vm\_alive: True if VM exists and status is 'active'
- vm\_status: Current VM status ('active', 'killed', etc.)
- vm\_id: The VM identifier (if assigned)
- uptime\_seconds: How long VM has been running (if alive)
- expires\_in\_seconds: Time until VM expires (if alive)
- created\_at: When the session was created

Example:
GET /v1/sessions/status/550e8400-e29b-41d4-a716-446655440000

Response (VM alive):
{
"session\_id": "550e8400-e29b-41d4-a716-446655440000",
"exists": true,
"vm\_assigned": true,
"vm\_status": "active",
"vm\_id": "vmid-abc-15",
"vm\_alive": true,
"uptime\_seconds": 123.45,
"expires\_in\_seconds": 176.55,
"created\_at": "2025-01-10T12:34:56"
}

Response (no VM assigned yet):
"vm\_assigned": false,
"vm\_alive": false,
"vm\_status": null,
"vm\_id": null,
"uptime\_seconds": null,
"expires\_in\_seconds": null,

Response (VM dead):
"vm\_status": "killed",
"expires\_in\_seconds": 0,

## Authentication ​

Requires authentication via: `OAuth2PasswordBearer`.

## Parameters ​

| Name | In | Type | Required | Description | Constraints |
| --- | --- | --- | --- | --- | --- |
| `session_id` | `path` | `string` | Yes |  |  |
| `X-API-Key` | `header` | `string | null` | No |  | nullable |

## Responses ​

### 200 ​

Successful Response

#### application/json ​

Resolved schema:

```json
  "properties": {
    "session_id": {
      "type": "string",
      "title": "Session Id"
    },
    "exists": {
      "type": "boolean",
      "title": "Exists"
    "vm_assigned": {
      "title": "Vm Assigned"
    "vm_status": {
      "anyOf": [\
        {\
          "type": "string"\
        },\
          "type": "null"\
        }\
      ],
      "title": "Vm Status"
    "vm_id": {
      "title": "Vm Id"
    "vm_alive": {
      "title": "Vm Alive",
      "default": false
    "uptime_seconds": {
          "type": "number"\
      "title": "Uptime Seconds"
    "expires_in_seconds": {
      "title": "Expires In Seconds"
    "created_at": {
          "type": "string",\
          "format": "date-time"\
      "title": "Created At"
    "env_status": {
      "title": "Env Status",
      "default": "none"
    "env_error": {
      "title": "Env Error"
  "type": "object",
  "required": [\
    "session_id",\
    "exists",\
    "vm_assigned"\
  "title": "SessionStatusResponse",
  "description": "Response model for session status check."

Field details:

| Field | Type | Required | Description | Constraints |
| --- | --- | --- | --- | --- |
| `session_id` | `string` | Yes |  |  |
| `exists` | `boolean` | Yes |  |  |
| `vm_assigned` | `boolean` | Yes |  |  |
| `vm_status` | `string | null` | No |  | nullable |
| `vm_id` | `string | null` | No |  | nullable |
| `vm_alive` | `boolean` | No |  | default=false |
| `uptime_seconds` | `number | null` | No |  | nullable |
| `expires_in_seconds` | `number | null` | No |  | nullable |
| `created_at` | `string | null` | No |  | format=date-time, nullable |
| `env_status` | `string` | No |  | default="none" |
| `env_error` | `string | null` | No |  | nullable |

### 422 ​

Validation Error



    "detail": {
      "items": {
          "loc": {
                  "type": "integer"\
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
- Responses
  - 200
  - 422
