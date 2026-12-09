"""Execute the terminal launcher; doubles cover routing, real Pi covers hardware."""
import json
import os
from pathlib import Path
import select
import shutil
import signal
import subprocess
import sys

import pytest


LAUNCHER = Path(__file__).resolve().parents[1] / "scripts/run-app.sh"


@pytest.fixture
def product(tmp_path):
    root = tmp_path / "repo with spaces"
    (root / "scripts").mkdir(parents=True)
    package = root / "src/sbd"
    package.mkdir(parents=True)
    launcher = root / "scripts/run-app.sh"
    shutil.copy2(LAUNCHER, launcher)
    (package / "__init__.py").write_text("")
    (package / "main.py").write_text('''
import asyncio, json, os, signal
from pathlib import Path
def bootstrap_logging():
    pass
async def run_app(config_path, *, on_ready=None):
    config = json.loads(Path(config_path).read_text())
    if config.get("wait"):
        stopped = asyncio.Event()
        asyncio.get_running_loop().add_signal_handler(signal.SIGINT, stopped.set)
    if on_ready is not None:
        on_ready()
    print(json.dumps({"pid": os.getpid(), "config": config_path,
                      "cwd": os.getcwd()}), flush=True)
    if config.get("wait"):
        await stopped.wait()
        print("graceful stop", flush=True)
    return config.get("exit_code", 0)
''')
    config = root / "config.local.yaml"
    config.write_text("{}")
    return root, launcher, config


def invoke(launcher, *args, cwd=None, env=None):
    return subprocess.run(["sh", str(launcher), *args], cwd=cwd, env=env,
                          capture_output=True, text=True, timeout=10)


def test_help_does_not_require_product_environment():
    result = invoke(LAUNCHER, "--help")
    assert result.returncode == 0
    assert "Ctrl+C" in result.stdout and "--config" in result.stdout
    assert str(LAUNCHER.parents[1] / "run.sh") in result.stdout
    assert str(LAUNCHER.parents[1] / "logs/application.log") in result.stdout
    assert "stderr" in result.stdout and "OLED standby" in result.stdout


def test_experiment_uses_packaged_instrumentation_through_formal_launcher(product, tmp_path):
    from sbd.core.config.env import overlay_env
    root, launcher, config = product
    (root / "scripts/alpha_product.py").write_text('''
import json
async def launch_installed(config, experiment):
    print(json.dumps({"config": config, "experiment": experiment}))
    return 23
''')
    experiment = tmp_path / "experiment with spaces.json"
    experiment.write_text("{}")
    env = dict(os.environ, ALPHA_EXPERIMENT=str(experiment))
    assert overlay_env({"ALPHA_EXPERIMENT": str(experiment), "ALPHA_TIMING_DIRECTORY": str(tmp_path)}) == {}
    result = invoke(launcher, "--python", sys.executable, cwd=tmp_path, env=env)
    assert result.returncode == 23
    assert json.loads(result.stdout) == {"config": str(config), "experiment": str(experiment)}


def test_debug_routes_through_same_entry_without_reusing_an_old_experiment(product, tmp_path):
    root, launcher, config = product
    (root / "scripts/run-manual-debug.py").write_text('''
import json, os, sys
print(json.dumps({"args": sys.argv[1:], "experiment": os.environ.get("ALPHA_EXPERIMENT"),
                  "timing": os.environ.get("ALPHA_TIMING_DIRECTORY")}))
raise SystemExit(4)
''')
    env = dict(os.environ, ALPHA_EXPERIMENT="stale", ALPHA_TIMING_DIRECTORY="stale")
    result = invoke(launcher, "--debug", "--python", sys.executable, cwd=tmp_path, env=env)
    assert result.returncode == 4
    assert json.loads(result.stdout) == {"args": ["--config", str(config), "--python", sys.executable],
                                         "experiment": None, "timing": None}


@pytest.mark.parametrize("args", [("--config",), ("--python",), ("--unexpected",)])
def test_invalid_arguments_fail_without_launch(args):
    result = invoke(LAUNCHER, *args)
    assert result.returncode == 2 and "ERROR:" in result.stderr


def test_default_config_and_repository_imports_from_other_directory(product, tmp_path):
    root, launcher, config = product
    hostile = tmp_path / "wrong modules/sbd"
    hostile.mkdir(parents=True)
    (hostile / "__init__.py").write_text('raise RuntimeError("wrong repository")')
    env = dict(os.environ, PYTHONPATH=str(hostile.parent))
    result = invoke(launcher, "--python", sys.executable, cwd=tmp_path, env=env)
    assert result.returncode == 0, result.stderr
    row = json.loads(result.stdout)
    assert row["config"] == str(config) and row["cwd"] == str(root)


def test_relative_config_python_paths_and_exit_code(product, tmp_path):
    _, launcher, _ = product
    config = tmp_path / "chosen config.json"
    config.write_text('{"exit_code": 7}')
    python = tmp_path / "chosen python"
    python.symlink_to(sys.executable)
    result = invoke(launcher, "--python", "./chosen python", "--config", config.name, cwd=tmp_path)
    assert result.returncode == 7
    assert json.loads(result.stdout)["config"] == str(config)


def test_missing_config_never_falls_back_to_mock(product):
    _, launcher, config = product
    config.unlink()
    result = invoke(launcher, "--python", sys.executable)
    assert result.returncode == 2 and "config file is missing" in result.stderr
    assert not result.stdout


def test_missing_python_has_actionable_error(product):
    _, launcher, _ = product
    result = invoke(launcher, "--python", "/nonexistent/product-python")
    assert result.returncode == 2 and "Python is unavailable" in result.stderr


def test_exec_delivers_sigint_to_app_and_preserves_graceful_exit(product):
    _, launcher, config = product
    config.write_text('{"wait": true}')
    process = subprocess.Popen(["sh", str(launcher), "--python", sys.executable],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        assert select.select([process.stdout], [], [], 5)[0], "App did not start"
        row = json.loads(process.stdout.readline())
        assert row["pid"] == process.pid  # exec leaves no shell between terminal and App.
        process.send_signal(signal.SIGINT)
        stdout, stderr = process.communicate(timeout=5)
        assert process.returncode == 0, stderr
        assert "graceful stop" in stdout
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate(timeout=5)


def test_managed_launcher_writes_and_closes_ready_fd(product):
    _, launcher, config = product
    config.write_text('{"wait": true}')
    read_fd, write_fd = os.pipe()
    try:
        try:
            process = subprocess.Popen(
                ["sh", str(launcher), "--python", sys.executable, "--ready-fd", str(write_fd)],
                pass_fds=(write_fd,), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                env=dict(os.environ, ALPHA_EXPERIMENT="stale"),
            )
        finally:
            os.close(write_fd)
        try:
            assert select.select([read_fd], [], [], 5)[0], "ready pipe did not become readable"
            assert os.read(read_fd, 64) == b"READY\n"
            assert select.select([read_fd], [], [], 5)[0], "App kept the ready pipe open"
            assert os.read(read_fd, 1) == b""
            assert process.poll() is None
            process.send_signal(signal.SIGINT)
            stdout, stderr = process.communicate(timeout=5)
            assert process.returncode == 0, stderr
            assert "graceful stop" in stdout
        finally:
            if process.poll() is None:
                process.kill()
                process.communicate(timeout=5)
    finally:
        os.close(read_fd)
