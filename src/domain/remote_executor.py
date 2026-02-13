"""Remote command execution service via PsExec."""

import os
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable, Iterable, List, Optional, Tuple, Union

from src.config.constants import PSEXEC_ENCODING, PSEXEC_ERROR_MARKERS, PSEXEC_SUCCESS_MARKERS
from src.domain.protocols import ConsoleLogger, ILogger


class RemoteExecutor:
    """Executes commands on remote Windows machines via PsExec."""

    def __init__(self, logger: Optional[ILogger] = None) -> None:
        self._logger = logger or ConsoleLogger()

    def log(self, message: str, level: str = "info") -> None:
        self._logger.log(message, level)

    # ── PsExec discovery ─────────────────────────────────────────────────

    def _find_psexec(self, prefer_64: bool = True, forced: Optional[str] = None) -> str:
        if forced == "psexec64":
            candidates = ["PsExec64.exe", "psexec64.exe"]
        elif forced == "psexec":
            candidates = ["PsExec.exe", "psexec.exe"]
        else:
            candidates = (
                ["PsExec64.exe", "PsExec.exe", "psexec64.exe", "psexec.exe"]
                if prefer_64
                else ["PsExec.exe", "PsExec64.exe", "psexec.exe", "psexec64.exe"]
            )

        root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
        data_dir = root / "data"
        for name in candidates:
            candidate_path = data_dir / name
            if candidate_path.exists():
                return str(candidate_path)

        for name in candidates:
            path = shutil.which(name)
            if path:
                return path
        raise FileNotFoundError("PsExec.exe / PsExec64.exe not found in data or PATH")

    # ── Command building ─────────────────────────────────────────────────

    def _normalize_host(self, host: str) -> str:
        return (host or "").strip().lstrip("\\")

    def _build_base_command(
        self,
        psexec_path: str,
        host: str,
        run_as_system: bool,
        detach: bool,
        username: Optional[str] = None,
        password: Optional[str] = None,
        working_dir: Optional[str] = None,
        interactive: bool = False,
        elevated: bool = False,
        copy_executable: bool = False,
        force_copy: bool = False,
        timeout_seconds: Optional[int] = None,
        session_id: Optional[int] = None,
    ) -> List[str]:
        command = [psexec_path, f"\\\\{host}", "-accepteula", "-nobanner"]

        if interactive:
            if session_id is not None:
                command.extend(["-i", str(session_id)])
            else:
                command.append("-i")

        if run_as_system or elevated:
            command.append("-s")

        if username and password:
            command.extend(["-u", username, "-p", password])

        if working_dir:
            command.extend(["-w", working_dir])

        if copy_executable:
            command.append("-c")
            if force_copy:
                command.append("-f")

        if timeout_seconds:
            command.extend(["-n", str(timeout_seconds)])

        if detach:
            command.append("-d")

        return command

    def _build_command_parts(
        self, command: str, args: Union[str, List[str], None]
    ) -> List[str]:
        parts = [command]
        if args:
            if isinstance(args, list):
                parts.extend(args)
            else:
                parts.extend(shlex.split(str(args), posix=False))
        return parts

    # ── Result evaluation ────────────────────────────────────────────────

    def _is_success(
        self, returncode: Optional[int], stdout: str, stderr: str, detach: bool
    ) -> bool:
        if returncode == 0:
            return True
        if returncode is None:
            return False
        combined_l = f"{(stdout or '').lower()} {(stderr or '').lower()}".strip()
        started_with_pid = "started" in combined_l and (
            "process id" in combined_l or "procces id" in combined_l or "pid" in combined_l
        )
        if started_with_pid or any(m in combined_l for m in PSEXEC_SUCCESS_MARKERS):
            return True
        if any(m in (stderr or "").lower() for m in PSEXEC_ERROR_MARKERS):
            return False
        if detach and returncode in (0, 1) and not (stderr or "").strip():
            return True
        return False

    def _filter_psexec_stderr(self, stderr: str) -> str:
        if not stderr:
            return ""
        filtered = []
        for line in stderr.splitlines():
            line_l = line.strip().lower()
            if not line_l:
                continue
            if line_l.startswith("connecting to"):
                continue
            if line_l.startswith("starting psexesvc service"):
                continue
            if line_l.startswith("copying authentication key"):
                continue
            if line_l.startswith("connecting with psexec service"):
                continue
            if line_l.startswith("starting") and " on " in line_l:
                continue
            if "exited on" in line_l and "with error code" in line_l:
                continue
            filtered.append(line)
        return "\n".join(filtered)

    # ── Logging helpers ──────────────────────────────────────────────────

    def _log_flags(self, **kwargs) -> str:
        flags = []
        if kwargs.get("interactive"):
            sid = kwargs.get("session_id")
            flags.append(f"-i {sid}" if sid is not None else "-i (auto)")
        if kwargs.get("run_as_admin") or kwargs.get("elevated"):
            flags.append("-s")
        if kwargs.get("detach"):
            flags.append("-d")
        if kwargs.get("username"):
            flags.append(f"-u {kwargs['username']}")
        if kwargs.get("working_dir"):
            flags.append(f"-w {kwargs['working_dir']}")
        if kwargs.get("copy_executable"):
            flags.append("-c")
        if kwargs.get("timeout_seconds"):
            flags.append(f"-n {kwargs['timeout_seconds']}")
        return " ".join(flags) if flags else "нет флагов"

    def _log_result(
        self,
        host: str,
        returncode: Optional[int],
        stdout: str,
        stderr: str,
        detach: bool,
        return_output: bool,
    ) -> bool:
        if return_output:
            if stdout and stdout.strip():
                self.log(f"═══ Результат от {host} ═══", "blue")
                self.log(stdout.strip(), "grey")
                self.log("═══ Конец результата ═══", "blue")
            filtered_stderr = self._filter_psexec_stderr(stderr)
            if filtered_stderr:
                self.log(f"[{host}] STDERR:", "orange")
                self.log(filtered_stderr, "orange")

        if self._is_success(returncode, stdout, stderr, detach):
            self.log(f"Success on {host}", "green")
            return True

        filtered_stderr = self._filter_psexec_stderr(stderr)
        details = filtered_stderr.strip() or (stdout or "").strip() or f"Exit code {returncode}"
        self.log(f"Error on {host}: {details}", "red")
        if stdout and stdout.strip() and not return_output:
            self.log(f"  └─ STDOUT: {stdout.strip()}", "grey")
        if filtered_stderr and not return_output:
            self.log(f"  └─ STDERR: {filtered_stderr.strip()}", "grey")
        if returncode is not None:
            self.log(f"  └─ Exit Code: {returncode}", "grey")
        return False

    # ── Execution ────────────────────────────────────────────────────────

    def _run_process(
        self,
        full_cmd: List[str],
        detach: bool,
        stop_event: Optional[object],
        host: str,
    ) -> Tuple[Optional[int], str, str]:
        process = subprocess.Popen(
            full_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding=PSEXEC_ENCODING,
            errors="replace",
        )
        if detach:
            returncode = process.wait()
        else:
            while True:
                if stop_event is not None and stop_event.is_set():
                    process.terminate()
                    try:
                        process.wait(timeout=3)
                    except Exception:
                        process.kill()
                    self.log(f"Stopped on {host}", "orange")
                    break
                returncode = process.poll()
                if returncode is not None:
                    break
                time.sleep(0.2)
        stdout, stderr = process.communicate()
        if returncode is None:
            returncode = process.returncode
        return returncode, stdout, stderr

    def execute(
        self,
        computers: Iterable[str],
        command: str,
        args: Union[str, List[str], None] = None,
        run_as_admin: bool = False,
        detach: bool = False,
        prefer_64: bool = True,
        psexec_choice: str = "auto",
        stop_event: Optional[object] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        working_dir: Optional[str] = None,
        interactive: bool = False,
        elevated: bool = False,
        copy_executable: bool = False,
        force_copy: bool = False,
        timeout_seconds: Optional[int] = None,
        session_id: Optional[int] = None,
        return_output: bool = False,
    ) -> int:
        if os.name != "nt":
            raise RuntimeError("Running remote commands is only supported on Windows")
        if not command:
            raise ValueError("No command provided")

        forced = (
            "psexec64" if psexec_choice == "psexec64"
            else "psexec" if psexec_choice == "psexec"
            else None
        )
        psexec_path = self._find_psexec(prefer_64, forced=forced)

        real_detach = detach
        real_command = command
        real_args = args

        if interactive and detach:
            real_detach = False
            cmd_part = command
            if " " in command and not (command.startswith('"') and command.endswith('"')):
                cmd_part = f'"{command}"'
            arg_part = args if args else ""
            wrapper_args_str = f'/c start "RemoteRun" {cmd_part} {arg_part}'
            real_command = "cmd.exe"
            real_args = wrapper_args_str
            self.log(f"DEBUG: Using cmd /c start wrapper for interactive detach: {real_args}", "grey")

        command_parts = self._build_command_parts(real_command, real_args)
        flags_str = self._log_flags(
            interactive=interactive, session_id=session_id,
            run_as_admin=run_as_admin, elevated=elevated,
            detach=real_detach, username=username,
            working_dir=working_dir, copy_executable=copy_executable,
            timeout_seconds=timeout_seconds,
        )

        total_ok = 0
        for host_raw in computers:
            host = self._normalize_host(host_raw)
            if not host:
                continue
            base_cmd = self._build_base_command(
                psexec_path, host,
                run_as_system=run_as_admin, detach=real_detach,
                username=username, password=password,
                working_dir=working_dir, interactive=interactive,
                elevated=elevated, copy_executable=copy_executable,
                force_copy=force_copy, timeout_seconds=timeout_seconds,
                session_id=session_id,
            )
            full_cmd = base_cmd + command_parts

            self.log(f"Запуск программы на ПК: {host} ({flags_str})", "blue")
            self.log(f"  └─ Команда: {' '.join(command_parts)}", "grey")
            self.log(f"  └─ DEBUG PsExec: {' '.join(full_cmd)}", "grey")

            try:
                if stop_event is not None and stop_event.is_set():
                    self.log("Stop requested. Aborting further execution.", "orange")
                    break

                returncode, stdout, stderr = self._run_process(
                    full_cmd, real_detach, stop_event, host
                )

                if self._log_result(host, returncode, stdout, stderr, real_detach, return_output):
                    total_ok += 1
            except Exception as e:
                self.log(f"Error running command on {host}: {e}", "red")

        return total_ok

    def execute_commands(
        self,
        host_commands: Iterable[Tuple[str, List[str]]],
        run_as_admin: bool = False,
        detach: bool = False,
        prefer_64: bool = True,
        psexec_choice: str = "auto",
        stop_event: Optional[object] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        working_dir: Optional[str] = None,
        interactive: bool = False,
        elevated: bool = False,
        timeout_seconds: Optional[int] = None,
        session_id: Optional[int] = None,
        return_output: bool = False,
    ) -> int:
        if os.name != "nt":
            raise RuntimeError("Running remote commands is only supported on Windows")

        forced = (
            "psexec64" if psexec_choice == "psexec64"
            else "psexec" if psexec_choice == "psexec"
            else None
        )
        psexec_path = self._find_psexec(prefer_64, forced=forced)
        real_detach = detach

        flags_str = self._log_flags(
            interactive=interactive, session_id=session_id,
            run_as_admin=run_as_admin, elevated=elevated,
            detach=real_detach, username=username,
            working_dir=working_dir, timeout_seconds=timeout_seconds,
        )

        total_ok = 0
        for host_raw, command_parts in host_commands:
            host = self._normalize_host(host_raw)
            if not host or not command_parts:
                continue

            current_detach = real_detach
            current_parts = command_parts

            if interactive and detach:
                current_detach = False
                reconstructed = []
                for part in command_parts:
                    if " " in part and not (part.startswith('"') and part.endswith('"')):
                        reconstructed.append(f'"{part}"')
                    else:
                        reconstructed.append(part)
                cmd_str = reconstructed[0]
                wrapper = ["cmd.exe", "/c", "start", '"RemoteRun"', cmd_str]
                wrapper.extend(reconstructed[1:])
                current_parts = wrapper

            base_cmd = self._build_base_command(
                psexec_path, host,
                run_as_system=run_as_admin, detach=current_detach,
                username=username, password=password,
                working_dir=working_dir, interactive=interactive,
                elevated=elevated, timeout_seconds=timeout_seconds,
                session_id=session_id,
            )
            full_cmd = base_cmd + current_parts

            self.log(f"Запуск программы на ПК: {host} ({flags_str})", "blue")
            self.log(f"  └─ Команда: {' '.join(current_parts)}", "grey")
            self.log(f"  └─ DEBUG PsExec: {' '.join(full_cmd)}", "grey")

            try:
                if stop_event is not None and stop_event.is_set():
                    self.log("Stop requested. Aborting further execution.", "orange")
                    break

                returncode, stdout, stderr = self._run_process(
                    full_cmd, current_detach, stop_event, host
                )

                if self._log_result(host, returncode, stdout, stderr, current_detach, return_output):
                    total_ok += 1
            except Exception as e:
                self.log(f"Error running command on {host}: {e}", "red")

        return total_ok
