#!/usr/bin/env python3
"""Standard read-only verification entrypoint for mindmap_drive.

Usage:
    python scripts/verify.py [--quick] [--json] [--repo-root PATH]

Exit codes:
    0: all checks passed
    1: one or more checks failed
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

TAIL_LINES = 20


@dataclass
class CheckResult:
    name: str
    status: str  # "PASS" or "FAIL"
    duration_s: float
    detail: str
    tail: str = ""


def _tail(text: str, max_lines: int = TAIL_LINES) -> str:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    return "\n".join(lines[-max_lines:])


def _last_line(text: str) -> str:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return lines[-1] if lines else ""


def _which_tool(name: str) -> str | None:
    return shutil.which(f"{name}.cmd") or shutil.which(name)


def _run_subprocess(cmd: Sequence[str], cwd: Path, timeout: int) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            list(cmd),
            cwd=str(cwd),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
        combined = (proc.stdout or "") + (("\n" + proc.stderr) if proc.stderr else "")
        return proc.returncode, combined.strip()
    except subprocess.TimeoutExpired:
        return 124, f"timeout after {timeout}s"
    except Exception as exc:
        return 1, f"{type(exc).__name__}: {exc}"


def check_package_json(repo_root: Path) -> CheckResult:
    t0 = time.perf_counter()
    pkg = repo_root / "package.json"
    if not pkg.is_file():
        return CheckResult("package_json", "FAIL", round(time.perf_counter() - t0, 2), "package.json missing")
    try:
        data = json.loads(pkg.read_text(encoding="utf-8-sig"))
        name = data.get("name", "unknown")
        scripts = len(data.get("scripts") or {})
    except Exception as exc:
        return CheckResult("package_json", "FAIL", round(time.perf_counter() - t0, 2), f"invalid JSON: {exc}")
    return CheckResult("package_json", "PASS", round(time.perf_counter() - t0, 2), f"{name} ({scripts} scripts)")


def check_lint(repo_root: Path) -> CheckResult:
    t0 = time.perf_counter()
    npm = _which_tool("npm")
    if not npm:
        return CheckResult("lint", "FAIL", round(time.perf_counter() - t0, 2), "npm not found in PATH")
    code, output = _run_subprocess([npm, "run", "lint"], repo_root, 60)
    elapsed = round(time.perf_counter() - t0, 2)
    detail = _last_line(output) or f"exit={code}"
    if code == 0:
        return CheckResult("lint", "PASS", elapsed, detail)
    return CheckResult("lint", "FAIL", elapsed, f"exit={code}: {detail}", _tail(output))


def check_test(repo_root: Path) -> CheckResult:
    t0 = time.perf_counter()
    npm = _which_tool("npm")
    if not npm:
        return CheckResult("test", "FAIL", round(time.perf_counter() - t0, 2), "npm not found in PATH")
    code, output = _run_subprocess([npm, "run", "test"], repo_root, 60)
    elapsed = round(time.perf_counter() - t0, 2)
    detail = "vitest passed" if code == 0 else (_last_line(output) or f"exit={code}")
    for ln in output.splitlines():
        if "Tests " in ln and "passed" in ln:
            detail = ln.strip()
            break
    if code == 0:
        return CheckResult("test", "PASS", elapsed, detail)
    return CheckResult("test", "FAIL", elapsed, f"exit={code}: {detail}", _tail(output))


def check_typecheck(repo_root: Path) -> CheckResult:
    t0 = time.perf_counter()
    npx = _which_tool("npx")
    if not npx:
        return CheckResult("typecheck", "FAIL", round(time.perf_counter() - t0, 2), "npx not found in PATH")
    code, output = _run_subprocess([npx, "tsc", "-p", "tsconfig.app.json", "--noEmit"], repo_root, 120)
    elapsed = round(time.perf_counter() - t0, 2)
    if code == 0:
        return CheckResult("typecheck", "PASS", elapsed, "tsc --noEmit OK")
    return CheckResult("typecheck", "FAIL", elapsed, f"exit={code}", _tail(output))


def run_checks(repo_root: Path, quick: bool) -> list[CheckResult]:
    results = [
        check_package_json(repo_root),
        check_lint(repo_root),
        check_test(repo_root),
    ]
    if not quick:
        results.append(check_typecheck(repo_root))
    return results


def render_markdown(mode: str, results: Sequence[CheckResult]) -> str:
    lines = [
        f"## verify (mindmap_drive, mode={mode})",
        "",
        "| Check | Status | Time | Detail |",
        "| --- | --- | --- | --- |",
    ]
    for r in results:
        detail = r.detail.replace("|", "\\|")
        lines.append(f"| {r.name} | {r.status} | {r.duration_s:.2f}s | {detail} |")
    for r in results:
        if r.status != "PASS" and r.tail:
            lines.append("")
            lines.append(f"### Failure tail: {r.name}")
            lines.append("```text")
            lines.append(r.tail)
            lines.append("```")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Read-only verification entrypoint for mindmap_drive")
    parser.add_argument("--quick", action="store_true", help="Run package.json, lint, and unit tests")
    parser.add_argument("--json", action="store_true", help="Output structured JSON instead of Markdown")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Override mindmap_drive root directory",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    mode = "quick" if args.quick else "full"
    results = run_checks(args.repo_root.resolve(), quick=args.quick)
    ok = all(r.status == "PASS" for r in results)

    if args.json:
        payload = {
            "repo": "mindmap_drive",
            "mode": mode,
            "ok": ok,
            "results": [asdict(r) for r in results],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(mode, results))

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
