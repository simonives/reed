# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Simon Ives and contributors

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import yaml

RELEASE_WORKFLOW = Path(__file__).parent.parent / ".github" / "workflows" / "release.yml"
COMPOSE_FILE = Path(__file__).parent.parent / "docker-compose.yml"
REPO_ROOT = Path(__file__).parent.parent
SHA_PIN_RE = re.compile(r"^[^@]+@[0-9a-f]{40}$")


def _load_release_workflow() -> dict[str, Any]:
    return yaml.safe_load(RELEASE_WORKFLOW.read_text())


def _get_on_block(workflow: dict[str, Any]) -> dict[str, Any]:
    """PyYAML's default (YAML 1.1) resolver parses the bare key `on` as the
    boolean True, not the string "on" — verified against this exact file.
    Every test needing the trigger block must go through this helper."""
    return workflow.get("on", workflow.get(True, {}))


def _find_step(workflow: dict[str, Any], job_name: str, step_name: str) -> dict[str, Any]:
    steps = workflow["jobs"][job_name]["steps"]
    for step in steps:
        if step.get("name") == step_name:
            return step
    raise AssertionError(f"No step named {step_name!r} found in job {job_name!r}")


def _all_steps(workflow: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    return [
        (job_name, step)
        for job_name, job in workflow["jobs"].items()
        for step in job.get("steps", [])
    ]


class TestLeastPrivilegeAndPinning:
    def test_top_level_permissions_are_empty_and_scoped_per_job(self):
        """#254: workflow-level permissions stay empty; build holds contents:read
        and only the tag-gated publish job holds contents:write."""
        workflow = _load_release_workflow()
        assert workflow["permissions"] == {}
        assert workflow["jobs"]["build"]["permissions"] == {"contents": "read"}
        assert workflow["jobs"]["publish"]["permissions"] == {"contents": "write"}

    def test_all_actions_are_pinned_by_full_commit_sha(self):
        """#253: no mutable tag refs in release.yml."""
        workflow = _load_release_workflow()
        uses_refs = [(job, step["uses"]) for job, step in _all_steps(workflow) if "uses" in step]
        assert uses_refs
        for job, ref in uses_refs:
            assert SHA_PIN_RE.match(ref), f"Action {ref!r} in job {job!r} is not SHA-pinned"

    def test_github_only_distribution_has_no_ghcr_or_pypi_steps(self):
        """#269: v1.0.0 distributes via GitHub Releases only (no GHCR or PyPI)."""
        raw = RELEASE_WORKFLOW.read_text()
        assert "ghcr.io" not in raw
        assert "gh-action-pypi-publish" not in raw
        assert "docker/build-push-action" not in raw


class TestDockerComposeRequiredApiKey:
    def test_compose_config_fails_loudly_without_api_key(self):
        env = {k: v for k, v in os.environ.items() if k != "REED_API_KEY"}
        result = subprocess.run(
            ["docker", "compose", "-f", str(COMPOSE_FILE), "--env-file", "/dev/null", "config"],
            capture_output=True,
            text=True,
            env=env,
        )
        assert result.returncode != 0
        assert "REED_API_KEY" in result.stderr

    def test_compose_config_succeeds_with_api_key_set(self):
        env = {**os.environ, "REED_API_KEY": "test-key-123"}
        result = subprocess.run(
            ["docker", "compose", "-f", str(COMPOSE_FILE), "config"],
            capture_output=True,
            text=True,
            env=env,
        )
        assert result.returncode == 0
        assert "test-key-123" in result.stdout
        assert "ghcr.io" not in result.stdout


class TestPythonVersionConsistency:
    def test_release_workflow_python_version_matches_mypy_target(self):
        workflow = _load_release_workflow()
        step = _find_step(workflow, "build", "Set up Python")
        assert step["with"]["python-version"] == "3.11"


class TestReleaseTriggersAndGuards:
    def test_workflow_dispatch_trigger_has_dry_run_input_defaulting_true(self):
        workflow = _load_release_workflow()
        on_block = _get_on_block(workflow)
        assert "workflow_dispatch" in on_block
        dry_run_input = on_block["workflow_dispatch"]["inputs"]["dry_run"]
        assert dry_run_input["type"] == "boolean"
        assert dry_run_input["default"] is True

    def test_tag_push_trigger_is_unchanged(self):
        workflow = _load_release_workflow()
        on_block = _get_on_block(workflow)
        assert on_block["push"]["tags"] == ["v*.*.*"]

    def test_publish_job_is_gated_on_real_tag_push_only(self):
        workflow = _load_release_workflow()
        publish = workflow["jobs"]["publish"]
        assert publish["needs"] == "build"
        assert (
            publish.get("if", "").strip()
            == "github.event_name == 'push' && startsWith(github.ref, 'refs/tags/v')"
        )

    def test_tag_matches_pyproject_version_step_exists(self):
        """#250: pushed v*.*.* tag must match pyproject.toml [project].version."""
        workflow = _load_release_workflow()
        step = _find_step(workflow, "build", "Verify tag matches pyproject.toml version")
        assert step.get("env", {}).get("TAG_NAME") == "${{ github.ref_name }}"
        assert "pyproject.toml" in step["run"]

    def test_release_artifacts_uploaded_on_every_run_including_dry_runs(self):
        """#252: upload-artifact runs unconditionally in build so dry runs verify SBOM."""
        workflow = _load_release_workflow()
        step = _find_step(workflow, "build", "Upload release artifacts (including dry runs)")
        assert "if" not in step
        assert step["with"]["if-no-files-found"] == "error"
        assert "sbom.json" in step["with"]["path"]


class TestApplicationSbomGeneration:
    def test_sbom_step_uses_locked_runtime_requirements_not_dev_environment(self, tmp_path):
        """#251: SBOM must describe locked runtime dependencies only, never dev tools."""
        workflow = _load_release_workflow()
        step = _find_step(workflow, "build", "Generate runtime-only application SBOM")
        run_script = step["run"]
        assert "--outfile" not in run_script
        assert "cyclonedx-py environment" not in run_script
        assert "uv export --frozen --no-dev" in run_script
        assert "cyclonedx-py requirements" in run_script

        req_file = tmp_path / "requirements.prod.txt"
        sbom_file = tmp_path / "sbom.json"
        if shutil.which("uv"):
            export = subprocess.run(
                [
                    "uv",
                    "export",
                    "--frozen",
                    "--no-dev",
                    "--no-emit-project",
                    "--quiet",
                    "-o",
                    str(req_file),
                ],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
            )
            assert export.returncode == 0, export.stderr
        else:
            # ci.yml runs without setup-uv; exercise the exact cyclonedx-py
            # requirements invocation against runtime-only specifiers.
            req_file.write_text("fastapi==0.139.0\nkuzu==0.11.3\nhttpx==0.29.0\n")

        gen = subprocess.run(
            [
                "cyclonedx-py",
                "requirements",
                str(req_file),
                "--output-format",
                "JSON",
                "--output-file",
                str(sbom_file),
            ],
            capture_output=True,
            text=True,
        )
        assert gen.returncode == 0, gen.stderr
        sbom = json.loads(sbom_file.read_text())
        assert sbom["bomFormat"] == "CycloneDX"
        names = {c["name"].lower() for c in sbom.get("components", [])}
        assert {"fastapi", "kuzu", "httpx"}.issubset(names)
        assert not ({"pytest", "mypy", "ruff", "pytest-cov"} & names)


class TestRefNameSanitization:
    def test_sbom_filenames_do_not_interpolate_raw_ref_name(self):
        workflow = _load_release_workflow()
        for job_name, step in _all_steps(workflow):
            run_script = step.get("run", "")
            assert "${{ github.ref_name }}" not in run_script, (
                f"step {step.get('name')!r} in {job_name!r} interpolates raw github.ref_name"
            )
            with_block = step.get("with") or {}
            for key, value in with_block.items():
                if isinstance(value, str):
                    assert "${{ github.ref_name }}" not in value, (
                        f"step {step.get('name')!r}'s {key!r} in {job_name!r} "
                        "interpolates raw github.ref_name"
                    )

    def test_sanitize_ref_step_receives_ref_via_env_and_replaces_slashes(self):
        workflow = _load_release_workflow()
        for job_name in ("build", "publish"):
            step = _find_step(workflow, job_name, "Compute safe ref name")
            assert step["id"] == "ref"
            assert step.get("env", {}).get("REF_NAME") == "${{ github.ref_name }}"
            assert r"${REF_NAME//\//-}" in step["run"]
