#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import shutil
import subprocess
from collections.abc import Mapping
from pathlib import Path

from rex_common import executable_path, is_macos


TERN_ERRORS = (OSError, subprocess.SubprocessError, ValueError)


def find_tern_bin(env: Mapping[str, str] | None = None) -> str | None:
    if env is None:
        env = os.environ

    tern_exe = env.get("TERN_EXE")
    if tern_exe:
        found = executable_path(Path(tern_exe).expanduser())
        if found:
            return found

    found = shutil.which("tern", path=env.get("PATH"))
    if found:
        return str(Path(found).absolute())

    if is_macos():
        home = Path.home()
        for path in (
            Path("/Applications/Tern.app/Contents/MacOS/tern"),
            home / "Applications/Tern.app/Contents/MacOS/tern",
        ):
            found = executable_path(path)
            if found:
                return found
    return None


def run_tern_text(tern_bin: str, args: list[str], timeout: float = 5.0) -> str:
    return subprocess.run(
        [tern_bin, *args],
        check=True,
        capture_output=True,
        encoding="utf-8",
        timeout=timeout,
    ).stdout


def run_tern_json(
    tern_bin: str,
    args: list[str],
    append_json_flag: bool = True,
    timeout: float = 5.0,
) -> dict:
    command = [*args, "--json"] if append_json_flag else args
    data = json.loads(run_tern_text(tern_bin, command, timeout))
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object from Tern")
    return data


def run_tern(tern_bin: str, args: list[str], timeout: float = 5.0) -> None:
    run_tern_text(tern_bin, args, timeout)


def inspect_tern(tern_bin: str, timeout: float = 5.0) -> dict:
    return run_tern_json(tern_bin, ["inspect"], timeout=timeout)


def get_pane_process(tern_bin: str, pane_id: str, timeout: float = 5.0) -> dict:
    return run_tern_json(tern_bin, ["process", str(pane_id)], timeout=timeout)


def locate_tab_for_pane(inspect_data: dict, pane_id: str) -> tuple[dict | None, dict | None]:
    for session in inspect_data.get("sessions") or ():
        for tab in session.get("tabs") or ():
            for block in tab.get("blocks") or ():
                if str(block.get("id")) == str(pane_id):
                    return session, tab
    return None, None


def get_pane_info(inspect_data: dict, pane_id: str) -> dict | None:
    for pane in inspect_data.get("panes") or ():
        if str(pane.get("pane")) == str(pane_id):
            return pane
    return None
