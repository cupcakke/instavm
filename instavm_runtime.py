import inspect
import json
import random
import threading
import time
import traceback
import uuid
from typing import Any, Callable, Dict, Mapping, Optional, Sequence, Tuple

import requests

from .foundation import CapabilityUnavailableError, EventLog, HeartbeatManager, PlatformConfig, PlatformDatabase, StructuredLogger, random_id, stable_hash, stable_json, to_plain, utc_now


class InstaVMRequestError(RuntimeError):
    def __init__(self, message: str, status_code: Optional[int] = None, payload: Optional[Any] = None, retryable: bool = False) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload
        self.retryable = retryable


class ProductionInstaVMManager:
    def __init__(
        self,
        config: PlatformConfig,
        database: PlatformDatabase,
        events: EventLog,
        heartbeats: HeartbeatManager,
        logger: StructuredLogger,
    ) -> None:
        self.config = config
        self.database = database
        self.events = events
        self.heartbeats = heartbeats
        self.logger = logger
        self._client: Any = None
        self._client_lock = threading.RLock()
        self._vm_objects: Dict[str, Any] = {}
        self._browser_objects: Dict[str, Any] = {}
        self._request_session = requests.Session()
        self._request_session.headers.update(
            {
                "Authorization": f"Bearer {self.config.instavm_api_key or ''}",
                "X-API-Key": self.config.instavm_api_key or "",
                "Accept": "application/json",
                "Content-Type": "application/json",
                "User-Agent": "autonomous-agent-platform/4.0.0",
            }
        )

    def available(self) -> bool:
        return bool(self.config.instavm_api_key)

    def _build_client(self) -> Any:
        if not self.config.instavm_api_key:
            raise CapabilityUnavailableError("INSTAVM_API_KEY is required for real autonomous execution.")
        with self._client_lock:
            if self._client is not None:
                return self._client
            try:
                from instavm import InstaVM
            except ImportError as exception:
                raise CapabilityUnavailableError("The instavm Python package is required for real InstaVM execution.") from exception
            arguments: Dict[str, Any] = {
                "api_key": self.config.instavm_api_key,
                "base_url": self.config.instavm_base_url,
                "timeout": self.config.instavm_request_timeout,
                "max_retries": 0,
                "cpu_count": self.config.instavm_vcpu_count,
                "memory_mb": self.config.instavm_memory_mb,
            }
            try:
                self._client = InstaVM(**arguments)
            except TypeError:
                reduced = {key: value for key, value in arguments.items() if key in {"api_key", "base_url", "timeout"}}
                self._client = InstaVM(**reduced)
            return self._client

    def close(self) -> None:
        with self._client_lock:
            client = self._client
            self._client = None
        if client is not None:
            close_method = getattr(client, "close", None)
            if callable(close_method):
                try:
                    close_method()
                except Exception as exception:
                    self.logger.log("WARNING", "instavm_client_close_failed", error=str(exception))
        self._request_session.close()

    def _extract_identifier(self, value: Any, candidates: Sequence[str]) -> Optional[str]:
        if isinstance(value, str) and value.strip():
            return value.strip()
        if isinstance(value, Mapping):
            for name in candidates:
                candidate = value.get(name)
                if isinstance(candidate, str) and candidate.strip():
                    return candidate.strip()
            nested = value.get("data")
            if nested is not value:
                identifier = self._extract_identifier(nested, candidates)
                if identifier:
                    return identifier
        for name in candidates:
            candidate = getattr(value, name, None)
            if isinstance(candidate, str) and candidate.strip():
                return candidate.strip()
        return None

    def _extract_status(self, value: Any) -> str:
        if isinstance(value, Mapping):
            for key in ("status", "state", "phase", "vm_status"):
                candidate = value.get(key)
                if isinstance(candidate, str):
                    return candidate.strip().casefold()
            nested = value.get("data")
            if nested is not value:
                return self._extract_status(nested)
        for key in ("status", "state", "phase", "vm_status"):
            candidate = getattr(value, key, None)
            if isinstance(candidate, str):
                return candidate.strip().casefold()
        return ""

    def _invoke_compatible(self, target: Any, method_names: Sequence[str], arguments: Mapping[str, Any]) -> Any:
        failures = []
        for method_name in method_names:
            method = getattr(target, method_name, None)
            if not callable(method):
                continue
            try:
                signature = inspect.signature(method)
            except (TypeError, ValueError):
                signature = None
            accepted: Dict[str, Any] = {}
            if signature is None:
                accepted = dict(arguments)
            else:
                accepts_kwargs = any(parameter.kind == inspect.Parameter.VAR_KEYWORD for parameter in signature.parameters.values())
                for key, value in arguments.items():
                    if value is None:
                        continue
                    if accepts_kwargs or key in signature.parameters:
                        accepted[key] = value
            try:
                return method(**accepted)
            except TypeError as exception:
                failures.append(f"{method_name}: {exception}")
                continue
        raise CapabilityUnavailableError("No compatible InstaVM SDK method is available. " + "; ".join(failures))

    def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: Optional[Mapping[str, Any]] = None,
        params: Optional[Mapping[str, Any]] = None,
        idempotency_key: Optional[str] = None,
        idempotent: bool = False,
        expected: Sequence[int] = (200,),
    ) -> Any:
        if not self.config.instavm_api_key:
            raise CapabilityUnavailableError("INSTAVM_API_KEY is required for real autonomous execution.")
        url = self.config.instavm_base_url.rstrip("/") + path
        headers: Dict[str, str] = {}
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        retry_ceiling = self.config.instavm_http_retries if idempotent else 1
        attempt = 0
        while True:
            attempt += 1
            try:
                response = self._request_session.request(
                    method,
                    url,
                    params=dict(params or {}),
                    json=dict(json_body) if json_body is not None else None,
                    headers=headers,
                    timeout=self.config.instavm_request_timeout,
                    verify=self.config.tls_verify,
                )
                text = response.text
                try:
                    payload = response.json() if text else {}
                except ValueError:
                    payload = {"raw_text": text}
                if response.status_code in expected:
                    return payload
                retryable = response.status_code in {408, 409, 425, 429, 500, 502, 503, 504}
                exhausted = retry_ceiling > 0 and attempt >= retry_ceiling
                if retryable and idempotent and not exhausted:
                    retry_after = response.headers.get("Retry-After")
                    try:
                        delay = float(retry_after) if retry_after else min(30.0, 2.0 ** min(attempt - 1, 20))
                    except ValueError:
                        delay = min(30.0, 2.0 ** min(attempt - 1, 20))
                    time.sleep(delay + random.random())
                    continue
                raise InstaVMRequestError(
                    f"InstaVM {method} {path} returned HTTP {response.status_code}.",
                    response.status_code,
                    payload,
                    retryable,
                )
            except (requests.Timeout, requests.ConnectionError) as exception:
                exhausted = retry_ceiling > 0 and attempt >= retry_ceiling
                if idempotent and not exhausted:
                    time.sleep(min(30.0, 2.0 ** min(attempt - 1, 20)) + random.random())
                    continue
                raise InstaVMRequestError(f"InstaVM {method} {path} failed: {exception}", retryable=True) from exception

    def _decode_sandbox(self, row: Mapping[str, Any]) -> Dict[str, Any]:
        result = dict(row)
        for source, target in (("metadata_json", "metadata"), ("error_json", "error")):
            raw = result.pop(source, "{}")
            try:
                result[target] = json.loads(str(raw))
            except ValueError:
                result[target] = {}
        return result

    def get(self, sandbox_id: str) -> Dict[str, Any]:
        row = self.database.query_one("SELECT * FROM sandboxes WHERE sandbox_id=?", (sandbox_id,))
        if row is None:
            raise KeyError(f"Unknown sandbox: {sandbox_id}")
        return self._decode_sandbox(row)

    def _task_trace(self, task_id: str) -> str:
        row = self.database.query_one("SELECT trace_id FROM tasks WHERE task_id=?", (task_id,))
        if row is None:
            raise KeyError(f"Unknown task: {task_id}")
        return str(row["trace_id"])

    def _egress_policy(self) -> Dict[str, Any]:
        try:
            value = json.loads(self.config.instavm_egress_policy_json)
        except ValueError as exception:
            raise ValueError("INSTAVM_EGRESS_POLICY_JSON is invalid.") from exception
        if not isinstance(value, dict):
            raise ValueError("INSTAVM_EGRESS_POLICY_JSON must decode to an object.")
        return value

    def _sdk_create_vm(self, payload: Mapping[str, Any], idempotency_key: str) -> Any:
        client = self._build_client()
        manager = getattr(client, "vms", None)
        if manager is None:
            raise CapabilityUnavailableError("The installed InstaVM SDK does not expose client.vms.")
        return self._invoke_compatible(manager, ("create",), {**dict(payload), "wait": True, "idempotency_key": idempotency_key})

    def _rest_create_vm(self, payload: Mapping[str, Any], idempotency_key: str) -> Any:
        return self._request(
            "POST",
            "/v1/vms",
            json_body=payload,
            params={"wait": "true"},
            idempotency_key=idempotency_key,
            idempotent=True,
            expected=(200, 201, 202),
        )

    def _create_external_vm(self, payload: Mapping[str, Any], idempotency_key: str) -> Any:
        try:
            return self._rest_create_vm(payload, idempotency_key)
        except InstaVMRequestError as rest_exception:
            if rest_exception.status_code not in {404, 405, 501}:
                raise
            self.logger.log("WARNING", "instavm_rest_create_fallback", status_code=rest_exception.status_code, error=str(rest_exception))
        return self._sdk_create_vm(payload, idempotency_key)

    def _get_external_vm(self, external_vm_id: str) -> Any:
        try:
            client = self._build_client()
            manager = getattr(client, "vms", None)
            if manager is not None:
                return self._invoke_compatible(manager, ("get", "retrieve"), {"vm_id": external_vm_id, "id": external_vm_id})
        except Exception as exception:
            self.logger.log("WARNING", "instavm_sdk_vm_get_fallback", vm_id=external_vm_id, error=str(exception))
        return self._request("GET", f"/v1/vms/{external_vm_id}", idempotent=True, expected=(200,))

    def _wait_for_vm(self, external_vm_id: str) -> Any:
        deadline = math.inf if self.config.instavm_poll_timeout == 0 else time.monotonic() + self.config.instavm_poll_timeout
        last: Any = {}
        active = {"active", "running", "ready", "started"}
        failed = {"failed", "error", "cancelled", "canceled", "killed", "terminated"}
        while not math.isfinite(deadline) or time.monotonic() < deadline:
            last = self._get_external_vm(external_vm_id)
            status = self._extract_status(last)
            if status in active:
                return last
            if status in failed:
                raise RuntimeError(f"InstaVM VM {external_vm_id} entered terminal failure state {status}: {stable_json(to_plain(last))}")
            time.sleep(self.config.instavm_poll_interval)
        raise TimeoutError(f"InstaVM VM {external_vm_id} did not become ready before the polling deadline.")

    def _get_external_snapshot(self, external_snapshot_id: str) -> Any:
        try:
            client = self._build_client()
            manager = getattr(client, "snapshots", None)
            if manager is not None:
                return self._invoke_compatible(
                    manager,
                    ("get", "retrieve"),
                    {"snapshot_id": external_snapshot_id, "id": external_snapshot_id},
                )
        except Exception as exception:
            self.logger.log("WARNING", "instavm_sdk_snapshot_get_fallback", snapshot_id=external_snapshot_id, error=str(exception))
        return self._request(
            "GET",
            f"/v1/snapshots/{external_snapshot_id}",
            idempotent=True,
            expected=(200,),
        )

    def _wait_for_snapshot(self, external_snapshot_id: str) -> Any:
        deadline = math.inf if self.config.instavm_poll_timeout == 0 else time.monotonic() + self.config.instavm_poll_timeout
        last: Any = {}
        active = {"ready", "active", "available", "completed", "succeeded"}
        failed = {"failed", "error", "cancelled", "canceled", "deleted"}
        while not math.isfinite(deadline) or time.monotonic() < deadline:
            try:
                last = self._get_external_snapshot(external_snapshot_id)
            except InstaVMRequestError as exception:
                if exception.status_code in {404, 409, 425}:
                    time.sleep(self.config.instavm_poll_interval)
                    continue
                raise
            status = self._extract_status(last)
            if not status or status in active:
                return last
            if status in failed:
                raise RuntimeError(
                    "InstaVM snapshot entered terminal failure state "
                    + status
                    + ": "
                    + stable_json(to_plain(last))
                )
            time.sleep(self.config.instavm_poll_interval)
        raise TimeoutError(
            f"Timed out waiting for InstaVM snapshot {external_snapshot_id}: {stable_json(to_plain(last))}"
        )

    def provision(
        self,
        task_id: str,
        agent_id: str,
        snapshot_id: Optional[str] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        replacement_of: Optional[str] = None,
    ) -> Dict[str, Any]:
        trace_id = self._task_trace(task_id)
        operation_key = stable_hash(
            {
                "operation": "instavm.provision",
                "task_id": task_id,
                "agent_id": agent_id,
                "snapshot_id": snapshot_id,
                "image_variant": self.config.instavm_image_variant,
                "replacement_of": replacement_of,
            }
        )
        existing = self.database.query_one("SELECT * FROM sandboxes WHERE idempotency_key=?", (operation_key,))
        if existing is not None:
            decoded = self._decode_sandbox(existing)
            external_vm_id = str(decoded.get("external_vm_id") or "")
            if external_vm_id:
                try:
                    external = self._get_external_vm(external_vm_id)
                    status = self._extract_status(external)
                    if status in {"active", "running", "ready", "started", "suspended", "sleeping"}:
                        if status in {"suspended", "sleeping"}:
                            return self.wake(str(decoded["sandbox_id"]))
                        return decoded
                except Exception as exception:
                    self.logger.log("WARNING", "instavm_existing_vm_reconciliation_failed", sandbox_id=decoded.get("sandbox_id"), vm_id=external_vm_id, error=str(exception))
            if str(decoded.get("state")) not in {"error", "terminated", "missing"}:
                return decoded
        sandbox_id = random_id("sbx")
        now = utc_now()
        payload: Dict[str, Any] = {
            "vm_lifetime_seconds": self.config.instavm_vm_lifetime_seconds,
            "memory_mb": self.config.instavm_memory_mb,
            "vcpu_count": self.config.instavm_vcpu_count,
            "metadata": {
                "task_id": task_id,
                "agent_id": agent_id,
                "sandbox_id": sandbox_id,
                **dict(metadata or {}),
            },
            "env": {
                "AGENT_TASK_ID": task_id,
                "AGENT_ID": agent_id,
                "NIX_CONFIG": "experimental-features = nix-command flakes",
            },
            "egress_policy": self._egress_policy(),
            "snapshot_id": snapshot_id,
            "auto_suspend": True,
            "auto_resume": True,
            "image_variant": None if snapshot_id else "nix-dev",
        }
        payload = {key: value for key, value in payload.items() if value is not None}
        self.database.execute(
            "INSERT INTO sandboxes(sandbox_id, task_id, agent_id, provider, external_vm_id, image_variant, state, idempotency_key, created_at, updated_at, heartbeat_at, last_command_at, last_snapshot_id, metadata_json, error_json, trace_id) VALUES (?, ?, ?, 'instavm', NULL, 'nix-dev', 'provisioning', ?, ?, ?, ?, NULL, NULL, ?, '{}', ?)",
            (
                sandbox_id,
                task_id,
                agent_id,
                operation_key,
                now,
                now,
                time.time(),
                stable_json({"request": payload, "replacement_of": replacement_of}),
                trace_id,
            ),
        )
        self.events.append(
            task_id,
            "sandbox_provisioning",
            payload={"sandbox_id": sandbox_id, "request": payload, "replacement_of": replacement_of},
            agent_id=agent_id,
            sandbox_id=sandbox_id,
            internal_phase="recover" if replacement_of else "load_state",
        )
        try:
            external = self._create_external_vm(payload, operation_key)
            external_vm_id = self._extract_identifier(external, ("vm_id", "id", "external_vm_id"))
            if not external_vm_id:
                raise RuntimeError(f"InstaVM VM creation returned no VM identifier: {stable_json(to_plain(external))}")
            self.database.execute(
                "UPDATE sandboxes SET external_vm_id=?, state='starting', updated_at=?, heartbeat_at=?, metadata_json=? WHERE sandbox_id=?",
                (
                    external_vm_id,
                    utc_now(),
                    time.time(),
                    stable_json({"request": payload, "create_response": to_plain(external), "replacement_of": replacement_of}),
                    sandbox_id,
                ),
            )
            external_final = self._wait_for_vm(external_vm_id)
            self.database.execute(
                "UPDATE sandboxes SET state='ready', updated_at=?, heartbeat_at=?, metadata_json=? WHERE sandbox_id=?",
                (
                    utc_now(),
                    time.time(),
                    stable_json(
                        {
                            "request": payload,
                            "create_response": to_plain(external),
                            "final_response": to_plain(external_final),
                            "replacement_of": replacement_of,
                        }
                    ),
                    sandbox_id,
                ),
            )
            self._prepare_nix_guest(sandbox_id)
            self.events.append(
                task_id,
                "sandbox_ready",
                payload={"sandbox_id": sandbox_id, "external_vm_id": external_vm_id, "image_variant": "nix-dev"},
                agent_id=agent_id,
                sandbox_id=sandbox_id,
                internal_phase="inspect_todo",
            )
            return self.get(sandbox_id)
        except Exception as exception:
            stack = "".join(traceback.format_exception(type(exception), exception, exception.__traceback__))
            self.database.execute(
                "UPDATE sandboxes SET state='error', updated_at=?, error_json=? WHERE sandbox_id=?",
                (utc_now(), stable_json({"type": type(exception).__name__, "message": str(exception)}), sandbox_id),
            )
            self.events.append(
                task_id,
                "sandbox_provision_failed",
                error={"type": type(exception).__name__, "message": str(exception)},
                stack_trace=stack,
                agent_id=agent_id,
                sandbox_id=sandbox_id,
                internal_phase="recover",
            )
            raise

    def _prepare_nix_guest(self, sandbox_id: str) -> None:
        bootstrap = "\n".join(
            [
                "set -eu",
                "export NIX_CONFIG='experimental-features = nix-command flakes'",
                "export PATH=\"$HOME/.nix-profile/bin:/nix/var/nix/profiles/default/bin:$PATH\"",
                "mkdir -p /workspace/agents /workspace/shared /workspace/.agent-state",
                "nix --version",
                "nix --extra-experimental-features 'nix-command flakes' flake --help >/dev/null",
                "printf ready",
            ]
        )
        result = self.execute(
            sandbox_id,
            bootstrap,
            cwd="/workspace",
            env={},
            timeout_seconds=self.config.instavm_request_timeout,
            record_event=False,
        )
        if int(result.get("exit_code", -1)) != 0 or "ready" not in str(result.get("stdout", "")):
            raise RuntimeError(f"InstaVM nix-dev readiness failed: {stable_json(result)}")

    def _execution_payload(
        self,
        command: str,
        cwd: Optional[str],
        env: Optional[Mapping[str, str]],
        timeout_seconds: float,
        pty: bool,
    ) -> Dict[str, Any]:
        environment = {
            "PATH": "$HOME/.nix-profile/bin:/nix/var/nix/profiles/default/bin:$PATH",
            "NIX_CONFIG": "experimental-features = nix-command flakes",
            **{str(key): str(value) for key, value in dict(env or {}).items()},
        }
        shell_command = command
        if cwd:
            quoted = "'" + cwd.replace("'", "'\"'\"'") + "'"
            shell_command = f"cd {quoted} && {command}"
        prefix = "export PATH=\"$HOME/.nix-profile/bin:/nix/var/nix/profiles/default/bin:$PATH\"; export NIX_CONFIG='experimental-features = nix-command flakes'; "
        return {
            "command": prefix + shell_command,
            "language": "bash",
            "timeout_seconds": int(max(1.0, timeout_seconds)),
            "env": environment,
            "environment": environment,
            "pty": bool(pty),
        }

    def _normalize_execution_result(self, value: Any) -> Dict[str, Any]:
        plain = to_plain(value)
        mapping = plain if isinstance(plain, dict) else {"output": str(plain)}
        stdout = mapping.get("stdout")
        if stdout is None:
            stdout = mapping.get("output")
        if stdout is None:
            stdout = mapping.get("result")
        stderr = mapping.get("stderr")
        if stderr is None:
            stderr = mapping.get("error_output")
        success = mapping.get("success")
        exit_code = mapping.get("exit_code")
        if exit_code is None:
            exit_code = mapping.get("return_code")
        if exit_code is None:
            exit_code = mapping.get("code")
        if exit_code is None:
            exit_code = 0 if success is not False else 1
        try:
            exit_code_int = int(exit_code)
        except (TypeError, ValueError):
            exit_code_int = 0 if success is not False else 1
        return {
            "stdout": str(stdout or ""),
            "stderr": str(stderr or ""),
            "exit_code": exit_code_int,
            "command_id": self._extract_identifier(mapping, ("execution_id", "command_id", "id", "process_id")),
            "execution_time": mapping.get("execution_time"),
            "raw": mapping,
        }

    def _persist_process_record(
        self,
        task_id: str,
        agent_id: Optional[str],
        sandbox_id: str,
        command_id: str,
        external_process_id: Optional[str],
        state: str,
        trace_id: str,
        metadata: Mapping[str, Any],
        error: Optional[Mapping[str, Any]] = None,
    ) -> Optional[str]:
        if not external_process_id:
            return None
        existing = self.database.query_one(
            "SELECT process_id FROM sandbox_processes WHERE sandbox_id=? AND external_process_id=?",
            (sandbox_id, external_process_id),
        )
        now = utc_now()
        if existing is not None:
            process_id = str(existing["process_id"])
            self.database.execute(
                "UPDATE sandbox_processes SET state=?, command_id=?, updated_at=?, heartbeat_at=?, metadata_json=?, error_json=? WHERE process_id=?",
                (state, command_id, now, time.time(), stable_json(dict(metadata)), stable_json(dict(error or {})), process_id),
            )
            return process_id
        process_id = random_id("proc")
        self.database.execute(
            "INSERT INTO sandbox_processes(process_id, task_id, agent_id, sandbox_id, external_process_id, command_id, state, pid, created_at, updated_at, heartbeat_at, metadata_json, error_json, trace_id) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?, ?, ?, ?)",
            (process_id, task_id, agent_id, sandbox_id, external_process_id, command_id, state, now, now, time.time(), stable_json(dict(metadata)), stable_json(dict(error or {})), trace_id),
        )
        return process_id

    def _execute_external(self, external_vm_id: str, payload: Mapping[str, Any], idempotency_key: str) -> Any:
        try:
            client = self._build_client()
            manager = getattr(client, "vms", None)
            if manager is not None:
                for name in ("execute", "exec", "run"):
                    method = getattr(manager, name, None)
                    if callable(method):
                        return self._invoke_compatible(
                            manager,
                            (name,),
                            {
                                "vm_id": external_vm_id,
                                "id": external_vm_id,
                                **dict(payload),
                            },
                        )
        except Exception as sdk_exception:
            self.logger.log("WARNING", "instavm_sdk_execute_fallback", vm_id=external_vm_id, error=str(sdk_exception))
        return self._request(
            "POST",
            f"/v1/vms/{external_vm_id}/execute",
            json_body=payload,
            idempotency_key=idempotency_key,
            idempotent=False,
            expected=(200, 201, 202),
        )

    def execute(
        self,
        sandbox_id: str,
        command: str,
        cwd: Optional[str] = None,
        env: Optional[Mapping[str, str]] = None,
        timeout_seconds: Optional[float] = None,
        stream_callback: Optional[Callable[[str, str], None]] = None,
        record_event: bool = True,
        pty: bool = False,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not isinstance(command, str) or not command.strip():
            raise ValueError("InstaVM command must be a non-empty string.")
        sandbox = self.get(sandbox_id)
        if str(sandbox.get("state")) in {"suspended", "sleeping"}:
            sandbox = self.wake(sandbox_id)
        if str(sandbox.get("state")) not in {"ready", "busy", "recovering"}:
            raise RuntimeError(f"Sandbox {sandbox_id} is not executable in state {sandbox.get('state')}.")
        external_vm_id = str(sandbox.get("external_vm_id") or "")
        if not external_vm_id:
            raise RuntimeError(f"Sandbox {sandbox_id} has no external InstaVM ID.")
        task_id = str(sandbox["task_id"])
        agent_id = str(sandbox.get("agent_id") or "") or None
        trace_id = self._task_trace(task_id)
        timeout = float(timeout_seconds or self.config.instavm_request_timeout)
        if timeout <= 0:
            raise ValueError("Command timeout must be positive.")
        resolved_idempotency = idempotency_key or stable_hash(
            {
                "operation": "instavm.execute",
                "sandbox_id": sandbox_id,
                "command": command,
                "cwd": cwd,
                "env": dict(env or {}),
                "timeout": timeout,
                "pty": pty,
                "nonce": uuid.uuid4().hex,
            }
        )
        existing = self.database.query_one(
            "SELECT * FROM sandbox_commands WHERE idempotency_key=?",
            (resolved_idempotency,),
        )
        if existing is not None and str(existing["state"]) == "completed":
            raw = json.loads(str(existing["raw_response_json"]))
            return self._normalize_execution_result(raw)
        command_id = random_id("cmd")
        payload = self._execution_payload(command, cwd, env, timeout, pty)
        now = utc_now()
        self.database.execute(
            "INSERT INTO sandbox_commands(command_id, task_id, agent_id, sandbox_id, external_command_id, idempotency_key, command_text, cwd, environment_json, pty, state, created_at, started_at, completed_at, timeout_seconds, exit_code, stdout_artifact_id, stderr_artifact_id, raw_response_json, error_json, stack_trace, trace_id) VALUES (?, ?, ?, ?, NULL, ?, ?, ?, ?, ?, 'starting', ?, ?, NULL, ?, NULL, NULL, NULL, '{}', '{}', '', ?)",
            (
                command_id,
                task_id,
                agent_id,
                sandbox_id,
                resolved_idempotency,
                command,
                cwd,
                stable_json(dict(env or {})),
                1 if pty else 0,
                now,
                now,
                timeout,
                trace_id,
            ),
        )
        self.database.execute(
            "UPDATE sandboxes SET state='busy', updated_at=?, heartbeat_at=?, last_command_at=? WHERE sandbox_id=?",
            (utc_now(), time.time(), time.time(), sandbox_id),
        )
        if record_event:
            self.events.append(
                task_id,
                "sandbox_command_started",
                payload={"command_id": command_id, "command": command, "cwd": cwd, "timeout_seconds": timeout, "pty": pty},
                agent_id=agent_id,
                sandbox_id=sandbox_id,
                tool="terminal_execute",
            )
        started = time.monotonic()
        try:
            raw = self._execute_external(external_vm_id, payload, resolved_idempotency)
            result = self._normalize_execution_result(raw)
            external_command_id = result.get("command_id")
            duration = time.monotonic() - started
            process_id = self._persist_process_record(
                task_id,
                agent_id,
                sandbox_id,
                command_id,
                str(external_command_id) if external_command_id else None,
                "completed" if int(result["exit_code"]) == 0 else "failed",
                trace_id,
                {"command": command, "cwd": cwd, "pty": pty, "exit_code": result["exit_code"]},
                None if int(result["exit_code"]) == 0 else {"message": result["stderr"] or f"Exit code {result['exit_code']}"},
            )
            self.database.execute(
                "UPDATE sandbox_commands SET external_command_id=?, state='completed', completed_at=?, exit_code=?, raw_response_json=?, error_json='{}', stack_trace='' WHERE command_id=?",
                (
                    external_command_id,
                    utc_now(),
                    int(result["exit_code"]),
                    stable_json(to_plain(raw)),
                    command_id,
                ),
            )
            self.database.execute(
                "UPDATE sandboxes SET state='ready', updated_at=?, heartbeat_at=? WHERE sandbox_id=?",
                (utc_now(), time.time(), sandbox_id),
            )
            if stream_callback is not None:
                if result["stdout"]:
                    stream_callback("stdout", result["stdout"])
                if result["stderr"]:
                    stream_callback("stderr", result["stderr"])
            self.heartbeats.beat(
                "instavm",
                trace_id,
                task_id=task_id,
                agent_id=agent_id,
                sandbox_id=sandbox_id,
                sandbox_state="ready",
                current_action=command_id,
                last_progress_at=time.time(),
                next_action="agent_decision",
            )
            if record_event:
                event_type = "sandbox_command_completed" if int(result["exit_code"]) == 0 else "sandbox_command_failed"
                self.events.append(
                    task_id,
                    event_type,
                    payload={
                        "command_id": command_id,
                        "external_command_id": external_command_id,
                        "exit_code": result["exit_code"],
                        "stdout": result["stdout"],
                        "stderr": result["stderr"],
                    },
                    error={} if int(result["exit_code"]) == 0 else {"type": "CommandFailed", "message": result["stderr"] or f"Exit code {result['exit_code']}"},
                    agent_id=agent_id,
                    sandbox_id=sandbox_id,
                    tool="terminal_execute",
                    duration_seconds=duration,
                )
            return {**result, "command_id": command_id, "external_command_id": external_command_id, "process_id": process_id}
        except Exception as exception:
            duration = time.monotonic() - started
            stack = "".join(traceback.format_exception(type(exception), exception, exception.__traceback__))
            error = {"type": type(exception).__name__, "message": str(exception)}
            self.database.execute(
                "UPDATE sandbox_commands SET state='error', completed_at=?, error_json=?, stack_trace=? WHERE command_id=?",
                (utc_now(), stable_json(error), stack, command_id),
            )
            self.database.execute(
                "UPDATE sandboxes SET state='recovering', updated_at=?, heartbeat_at=?, error_json=? WHERE sandbox_id=?",
                (utc_now(), time.time(), stable_json(error), sandbox_id),
            )
            if record_event:
                self.events.append(
                    task_id,
                    "sandbox_command_failed",
                    error=error,
                    stack_trace=stack,
                    agent_id=agent_id,
                    sandbox_id=sandbox_id,
                    tool="terminal_execute",
                    duration_seconds=duration,
                )
            raise

    def terminate_process(self, process_id: str) -> Dict[str, Any]:
        row = self.database.query_one("SELECT * FROM sandbox_processes WHERE process_id=?", (process_id,))
        if row is None:
            raise KeyError(f"Unknown sandbox process: {process_id}")
        record = dict(row)
        if str(record["state"]) in {"completed", "failed", "terminated"}:
            record["metadata"] = json.loads(str(record.pop("metadata_json")))
            record["error"] = json.loads(str(record.pop("error_json")))
            return record
        sandbox = self.get(str(record["sandbox_id"]))
        external_vm_id = str(sandbox.get("external_vm_id") or "")
        external_process_id = str(record.get("external_process_id") or "")
        if not external_vm_id or not external_process_id:
            raise RuntimeError("The sandbox process does not have an external process identifier.")
        terminated = False
        last_error: Optional[BaseException] = None
        try:
            client = self._build_client()
            manager = getattr(client, "vms", None)
            if manager is not None:
                for name in ("terminate_process", "kill_process", "stop_process"):
                    method = getattr(manager, name, None)
                    if callable(method):
                        self._invoke_compatible(manager, (name,), {"vm_id": external_vm_id, "id": external_vm_id, "process_id": external_process_id, "execution_id": external_process_id})
                        terminated = True
                        break
        except Exception as exception:
            last_error = exception
        if not terminated:
            try:
                response = self._request(
                    "POST",
                    f"/v1/vms/{external_vm_id}/processes/{quote(external_process_id)}/terminate",
                    idempotency_key=stable_hash({"operation": "instavm.terminate_process", "process_id": process_id}),
                    idempotent=False,
                    expected=(200, 202, 204, 404, 409),
                )
                terminated = True
                record["external_response"] = to_plain(response)
            except Exception as exception:
                last_error = exception
        if not terminated:
            error = {"type": type(last_error).__name__ if last_error else "RuntimeError", "message": str(last_error or "Process termination failed.")}
            self.database.execute("UPDATE sandbox_processes SET state='error', updated_at=?, error_json=? WHERE process_id=?", (utc_now(), stable_json(error), process_id))
            raise RuntimeError(error["message"])
        self.database.execute("UPDATE sandbox_processes SET state='terminated', updated_at=?, heartbeat_at=?, error_json='{}' WHERE process_id=?", (utc_now(), time.time(), process_id))
        self.events.append(str(record["task_id"]), "sandbox_process_terminated", payload={"process_id": process_id, "external_process_id": external_process_id}, agent_id=record.get("agent_id"), sandbox_id=record.get("sandbox_id"), tool="terminal_process_stop")
        updated = self.database.query_one("SELECT * FROM sandbox_processes WHERE process_id=?", (process_id,))
        if updated is None:
            raise RuntimeError("Sandbox process termination did not persist.")
        output = dict(updated)
        output["metadata"] = json.loads(str(output.pop("metadata_json")))
        output["error"] = json.loads(str(output.pop("error_json")))
        return output

    def _vm_object(self, sandbox: Mapping[str, Any]) -> Any:
        sandbox_id = str(sandbox["sandbox_id"])
        cached = self._vm_objects.get(sandbox_id)
        if cached is not None:
            return cached
        external_vm_id = str(sandbox.get("external_vm_id") or "")
        if not external_vm_id:
            return None
        try:
            client = self._build_client()
            manager = getattr(client, "vms", None)
            if manager is not None:
                vm = self._invoke_compatible(manager, ("get", "retrieve", "connect"), {"vm_id": external_vm_id, "id": external_vm_id})
                self._vm_objects[sandbox_id] = vm
                return vm
        except Exception:
            return None
        return None

    def external_state(self, sandbox_id: str) -> Dict[str, Any]:
        sandbox = self.get(sandbox_id)
        external_vm_id = str(sandbox.get("external_vm_id") or "")
        if not external_vm_id:
            return {"state": "missing", "raw": {}}
        try:
            raw = self._get_external_vm(external_vm_id)
            status = self._extract_status(raw)
            return {"state": status or "unknown", "raw": to_plain(raw)}
        except InstaVMRequestError as exception:
            if exception.status_code == 404:
                return {"state": "missing", "raw": to_plain(exception.payload)}
            raise

    def snapshot(self, sandbox_id: str, name: str, kind: str) -> Dict[str, Any]:
        sandbox = self.get(sandbox_id)
        task_id = str(sandbox["task_id"])
        agent_id = str(sandbox.get("agent_id") or "") or None
        external_vm_id = str(sandbox.get("external_vm_id") or "")
        if not external_vm_id:
            raise RuntimeError("Cannot snapshot a sandbox without an external VM ID.")
        snapshot_id = random_id("snap")
        trace_id = self._task_trace(task_id)
        self.database.execute(
            "INSERT INTO snapshots(snapshot_id, task_id, agent_id, sandbox_id, external_snapshot_id, name, kind, state, created_at, metadata_json, error_json, trace_id) VALUES (?, ?, ?, ?, NULL, ?, ?, 'creating', ?, '{}', '{}', ?)",
            (snapshot_id, task_id, agent_id, sandbox_id, name, kind, utc_now(), trace_id),
        )
        self.events.append(
            task_id,
            "snapshot_creating",
            payload={"snapshot_id": snapshot_id, "name": name, "kind": kind},
            agent_id=agent_id,
            sandbox_id=sandbox_id,
        )
        try:
            raw: Any
            try:
                client = self._build_client()
                manager = getattr(client, "vms", None)
                if manager is None:
                    raise CapabilityUnavailableError("The InstaVM SDK does not expose client.vms.")
                raw = self._invoke_compatible(
                    manager,
                    ("snapshot",),
                    {"vm_id": external_vm_id, "id": external_vm_id, "name": name, "wait": True},
                )
            except Exception as sdk_exception:
                self.logger.log("WARNING", "instavm_sdk_snapshot_fallback", vm_id=external_vm_id, error=str(sdk_exception))
                try:
                    raw = self._request(
                        "POST",
                        f"/v1/vms/{external_vm_id}/snapshot",
                        params={"wait": "true"},
                        json_body={"name": name},
                        idempotency_key=stable_hash({"sandbox_id": sandbox_id, "name": name, "kind": kind, "route": "vm_snapshot"}),
                        idempotent=False,
                        expected=(200, 201, 202),
                    )
                except Exception as vm_snapshot_exception:
                    self.logger.log(
                        "WARNING",
                        "instavm_vm_snapshot_route_fallback",
                        vm_id=external_vm_id,
                        error=str(vm_snapshot_exception),
                    )
                    raw = self._request(
                        "POST",
                        "/v1/snapshots",
                        params={"wait": "true"},
                        json_body={"vm_id": external_vm_id, "source_vm_id": external_vm_id, "name": name},
                        idempotency_key=stable_hash({"sandbox_id": sandbox_id, "name": name, "kind": kind, "route": "snapshots"}),
                        idempotent=False,
                        expected=(200, 201, 202),
                    )
            external_snapshot_id = self._extract_identifier(raw, ("snapshot_id", "id"))
            if not external_snapshot_id:
                raise RuntimeError(f"InstaVM snapshot response did not contain an ID: {stable_json(to_plain(raw))}")
            final_snapshot = self._wait_for_snapshot(external_snapshot_id)
            self.database.execute(
                "UPDATE snapshots SET external_snapshot_id=?, state='ready', metadata_json=?, error_json='{}' WHERE snapshot_id=?",
                (
                    external_snapshot_id,
                    stable_json({"create_response": to_plain(raw), "final_response": to_plain(final_snapshot)}),
                    snapshot_id,
                ),
            )
            previous = sandbox.get("last_snapshot_id")
            self.database.execute(
                "UPDATE sandboxes SET last_snapshot_id=?, updated_at=? WHERE sandbox_id=?",
                (snapshot_id, utc_now(), sandbox_id),
            )
            self.database.execute(
                "INSERT INTO snapshot_lineage(lineage_id, task_id, agent_id, sandbox_id, snapshot_id, parent_snapshot_id, purpose, verified, created_at, metadata_json, trace_id) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?)",
                (
                    random_id("lineage"),
                    task_id,
                    agent_id,
                    sandbox_id,
                    snapshot_id,
                    previous,
                    kind,
                    utc_now(),
                    stable_json({"external_snapshot_id": external_snapshot_id, "name": name}),
                    trace_id,
                ),
            )
            self.events.append(
                task_id,
                "snapshot_ready",
                payload={"snapshot_id": snapshot_id, "external_snapshot_id": external_snapshot_id, "name": name, "kind": kind},
                agent_id=agent_id,
                sandbox_id=sandbox_id,
            )
            return self.snapshot_record(snapshot_id)
        except Exception as exception:
            stack = "".join(traceback.format_exception(type(exception), exception, exception.__traceback__))
            error = {"type": type(exception).__name__, "message": str(exception)}
            self.database.execute(
                "UPDATE snapshots SET state='error', error_json=? WHERE snapshot_id=?",
                (stable_json(error), snapshot_id),
            )
            self.events.append(
                task_id,
                "snapshot_failed",
                error=error,
                stack_trace=stack,
                agent_id=agent_id,
                sandbox_id=sandbox_id,
            )
            raise

    def snapshot_record(self, snapshot_id: str) -> Dict[str, Any]:
        row = self.database.query_one("SELECT * FROM snapshots WHERE snapshot_id=?", (snapshot_id,))
        if row is None:
            raise KeyError(f"Unknown snapshot: {snapshot_id}")
        result = dict(row)
        result["metadata"] = json.loads(str(result.pop("metadata_json")))
        result["error"] = json.loads(str(result.pop("error_json")))
        return result

    def clone(
        self,
        sandbox_id: str,
        task_id: Optional[str] = None,
        agent_id: Optional[str] = None,
        name: Optional[str] = None,
        metadata: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        source = self.get(sandbox_id)
        external_vm_id = str(source.get("external_vm_id") or "")
        if not external_vm_id:
            raise RuntimeError("Cannot clone a sandbox without an external VM ID.")
        resolved_task_id = str(task_id or source["task_id"])
        resolved_agent_id = str(agent_id or source.get("agent_id") or "")
        resolved_name = str(name or ("fork-" + sandbox_id + "-" + str(time.time_ns())))
        raw: Any
        try:
            client = self._build_client()
            manager = getattr(client, "vms", None)
            if manager is None:
                raise CapabilityUnavailableError("The InstaVM SDK does not expose client.vms.")
            raw = self._invoke_compatible(
                manager,
                ("clone",),
                {
                    "vm_id": external_vm_id,
                    "id": external_vm_id,
                    "wait": True,
                    "snapshot_name": resolved_name,
                    "name": resolved_name,
                    "metadata": dict(metadata or {}),
                },
            )
        except Exception as sdk_exception:
            self.logger.log(
                "WARNING",
                "instavm_sdk_clone_fallback",
                vm_id=external_vm_id,
                error=str(sdk_exception),
            )
            raw = self._request(
                "POST",
                f"/v1/vms/{external_vm_id}/clone",
                params={"wait": "true"},
                json_body={"snapshot_name": resolved_name, "name": resolved_name, "metadata": dict(metadata or {})},
                idempotency_key=stable_hash(
                    {
                        "operation": "clone",
                        "sandbox_id": sandbox_id,
                        "task_id": resolved_task_id,
                        "agent_id": resolved_agent_id,
                        "name": resolved_name,
                    }
                ),
                idempotent=False,
                expected=(200, 201, 202),
            )
        cloned_vm_id = self._extract_identifier(raw, ("vm_id", "id"))
        if not cloned_vm_id:
            raise RuntimeError(
                f"InstaVM clone response did not contain a VM ID: {stable_json(to_plain(raw))}"
            )
        final = self._wait_for_vm(cloned_vm_id)
        trace_id = self._task_trace(resolved_task_id)
        new_sandbox_id = random_id("sbx")
        now = utc_now()
        self.database.execute(
            "INSERT INTO sandboxes(sandbox_id, task_id, agent_id, provider, external_vm_id, image_variant, state, idempotency_key, created_at, updated_at, heartbeat_at, last_command_at, last_snapshot_id, metadata_json, error_json, trace_id) VALUES (?, ?, ?, 'instavm', ?, 'nix-dev', 'ready', ?, ?, ?, ?, NULL, ?, ?, '{}', ?)",
            (
                new_sandbox_id,
                resolved_task_id,
                resolved_agent_id or None,
                cloned_vm_id,
                stable_hash(
                    {
                        "operation": "clone_result",
                        "source": sandbox_id,
                        "task_id": resolved_task_id,
                        "agent_id": resolved_agent_id,
                        "name": resolved_name,
                    }
                ),
                now,
                now,
                time.time(),
                source.get("last_snapshot_id"),
                stable_json(
                    {
                        "clone_response": to_plain(raw),
                        "final_response": to_plain(final),
                        "source_sandbox_id": sandbox_id,
                        "name": resolved_name,
                        **dict(metadata or {}),
                    }
                ),
                trace_id,
            ),
        )
        self._prepare_nix_guest(new_sandbox_id)
        self.events.append(
            resolved_task_id,
            "sandbox_forked",
            payload={
                "source_sandbox_id": sandbox_id,
                "sandbox_id": new_sandbox_id,
                "external_vm_id": cloned_vm_id,
                "name": resolved_name,
                "metadata": dict(metadata or {}),
            },
            agent_id=resolved_agent_id or None,
            sandbox_id=new_sandbox_id,
            internal_phase="execute",
        )
        return self.get(new_sandbox_id)

    def wake(self, sandbox_id: str) -> Dict[str, Any]:
        sandbox = self.get(sandbox_id)
        external_vm_id = str(sandbox.get("external_vm_id") or "")
        if not external_vm_id:
            raise RuntimeError("Cannot wake a sandbox without an external VM ID.")
        try:
            client = self._build_client()
            manager = getattr(client, "vms", None)
            if manager is None:
                raise CapabilityUnavailableError("The InstaVM SDK does not expose client.vms.")
            raw = self._invoke_compatible(manager, ("resume", "wake"), {"vm_id": external_vm_id, "id": external_vm_id, "wait": True})
        except Exception:
            raw = self._request(
                "POST",
                f"/v1/vms/{external_vm_id}/resume",
                params={"wait": "true"},
                idempotency_key=stable_hash({"operation": "resume", "sandbox_id": sandbox_id}),
                idempotent=True,
                expected=(200, 201, 202, 204),
            )
        self._wait_for_vm(external_vm_id)
        self.database.execute(
            "UPDATE sandboxes SET state='ready', updated_at=?, heartbeat_at=?, error_json='{}' WHERE sandbox_id=?",
            (utc_now(), time.time(), sandbox_id),
        )
        self.events.append(
            str(sandbox["task_id"]),
            "sandbox_woken",
            payload={"sandbox_id": sandbox_id, "response": to_plain(raw)},
            agent_id=sandbox.get("agent_id"),
            sandbox_id=sandbox_id,
        )
        return self.get(sandbox_id)

    def suspend(self, sandbox_id: str) -> Dict[str, Any]:
        sandbox = self.get(sandbox_id)
        external_vm_id = str(sandbox.get("external_vm_id") or "")
        if not external_vm_id:
            raise RuntimeError("Cannot suspend a sandbox without an external VM ID.")
        try:
            client = self._build_client()
            manager = getattr(client, "vms", None)
            if manager is None:
                raise CapabilityUnavailableError("The InstaVM SDK does not expose client.vms.")
            raw = self._invoke_compatible(manager, ("suspend", "sleep"), {"vm_id": external_vm_id, "id": external_vm_id})
        except Exception:
            raw = self._request(
                "POST",
                f"/v1/vms/{external_vm_id}/suspend",
                idempotency_key=stable_hash({"operation": "suspend", "sandbox_id": sandbox_id}),
                idempotent=True,
                expected=(200, 201, 202, 204),
            )
        self.database.execute(
            "UPDATE sandboxes SET state='sleeping', updated_at=?, heartbeat_at=? WHERE sandbox_id=?",
            (utc_now(), time.time(), sandbox_id),
        )
        self.events.append(
            str(sandbox["task_id"]),
            "sandbox_sleeping",
            payload={"sandbox_id": sandbox_id, "response": to_plain(raw)},
            agent_id=sandbox.get("agent_id"),
            sandbox_id=sandbox_id,
        )
        return self.get(sandbox_id)

    def terminate(self, sandbox_id: str) -> Dict[str, Any]:
        sandbox = self.get(sandbox_id)
        external_vm_id = str(sandbox.get("external_vm_id") or "")
        raw: Any = {}
        if external_vm_id:
            try:
                client = self._build_client()
                manager = getattr(client, "vms", None)
                if manager is None:
                    raise CapabilityUnavailableError("The InstaVM SDK does not expose client.vms.")
                raw = self._invoke_compatible(manager, ("delete", "terminate", "kill"), {"vm_id": external_vm_id, "id": external_vm_id})
            except Exception:
                raw = self._request(
                    "DELETE",
                    f"/v1/vms/{external_vm_id}",
                    idempotency_key=stable_hash({"operation": "terminate", "sandbox_id": sandbox_id}),
                    idempotent=True,
                    expected=(200, 202, 204, 404),
                )
        self.database.execute(
            "UPDATE sandboxes SET state='terminated', updated_at=?, heartbeat_at=? WHERE sandbox_id=?",
            (utc_now(), time.time(), sandbox_id),
        )
        self.events.append(
            str(sandbox["task_id"]),
            "sandbox_terminated",
            payload={"sandbox_id": sandbox_id, "response": to_plain(raw)},
            agent_id=sandbox.get("agent_id"),
            sandbox_id=sandbox_id,
        )
        return self.get(sandbox_id)

    def restore_or_replace(self, sandbox_id: str) -> Dict[str, Any]:
        sandbox = self.get(sandbox_id)
        state = self.external_state(sandbox_id)
        if state["state"] in {"active", "running", "ready", "started"}:
            self.database.execute(
                "UPDATE sandboxes SET state='ready', updated_at=?, heartbeat_at=?, metadata_json=? WHERE sandbox_id=?",
                (
                    utc_now(),
                    time.time(),
                    stable_json({**dict(sandbox.get("metadata", {})), "last_reconciliation": state}),
                    sandbox_id,
                ),
            )
            return self.get(sandbox_id)
        if state["state"] in {"suspended", "sleeping", "paused"}:
            return self.wake(sandbox_id)
        snapshot_external_id: Optional[str] = None
        last_snapshot_id = sandbox.get("last_snapshot_id")
        if last_snapshot_id:
            snapshot = self.database.query_one("SELECT external_snapshot_id FROM snapshots WHERE snapshot_id=? AND state='ready'", (last_snapshot_id,))
            if snapshot is not None and snapshot.get("external_snapshot_id"):
                snapshot_external_id = str(snapshot["external_snapshot_id"])
        replacement = self.provision(
            str(sandbox["task_id"]),
            str(sandbox.get("agent_id") or ""),
            snapshot_id=snapshot_external_id,
            metadata={"recovery_from": sandbox_id, "external_state": state},
            replacement_of=sandbox_id + ":" + str(time.time_ns()),
        )
        self.database.execute(
            "UPDATE sandboxes SET state='replaced', updated_at=?, error_json=? WHERE sandbox_id=?",
            (utc_now(), stable_json({"replacement_sandbox_id": replacement["sandbox_id"], "external_state": state}), sandbox_id),
        )
        return replacement

    def health(self) -> Dict[str, Any]:
        if not self.available():
            return {"healthy": False, "configured": False, "error": "INSTAVM_API_KEY is missing."}
        started = time.monotonic()
        try:
            try:
                client = self._build_client()
                manager = getattr(client, "vms", None)
                if manager is None:
                    raise CapabilityUnavailableError("The InstaVM SDK does not expose client.vms.")
                raw = self._invoke_compatible(manager, ("list",), {})
            except Exception:
                raw = self._request("GET", "/v1/vms", idempotent=True, expected=(200,))
            return {
                "healthy": True,
                "configured": True,
                "latency_seconds": time.monotonic() - started,
                "vm_count": len(raw) if isinstance(raw, list) else None,
            }
        except Exception as exception:
            return {
                "healthy": False,
                "configured": True,
                "latency_seconds": time.monotonic() - started,
                "error": str(exception),
            }
