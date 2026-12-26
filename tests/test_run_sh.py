import json
import os
import shlex
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "run.sh"


def _write_executable(path, text):
    path.write_text(text)
    path.chmod(0o755)
    return path


def _fake_python(tmp, name, log):
    return _write_executable(
        Path(tmp, name),
        f"""#!/bin/sh
if [ "$1" = "-c" ]; then
  exec {shlex.quote(sys.executable)} "$@"
fi
printf '%s\\n' "$*" >> {shlex.quote(str(log))}
exit 0
""",
    )


class RunShTests(unittest.TestCase):
    @staticmethod
    def _write_old_version_sitecustomize(tmp):
        Path(tmp, "sitecustomize.py").write_text(
            "import sys\n"
            "from collections import namedtuple\n"
            "VersionInfo = namedtuple('version_info', 'major minor micro releaselevel serial')\n"
            "sys.version_info = VersionInfo(3, 10, 0, 'final', 0)\n"
        )

    def test_check_branch_rejects_unsupported_python_even_when_optimized(self):
        with TemporaryDirectory() as tmp:
            self._write_old_version_sitecustomize(tmp)
            log = Path(tmp, "calls.log")
            interpreter = _fake_python(tmp, "python", log)
            env = os.environ.copy()
            env.update(PYTHON=str(interpreter), PYTHONOPTIMIZE="1", PYTHONPATH=tmp)
            result = subprocess.run(
                [str(RUN), "check"], cwd=ROOT, env=env, capture_output=True, text=True, check=False
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("gnn-models requires Python 3.14 or 3.15", result.stderr)
            self.assertIn("; set PYTHON to a supported interpreter", result.stderr)
            self.assertFalse(log.exists(), "the check command should not run with an unsupported interpreter")

    def test_check_branch_dispatches_to_selected_python(self):
        with TemporaryDirectory() as tmp:
            log = Path(tmp, "calls.log")
            interpreter = _fake_python(tmp, "python", log)
            unused = _write_executable(Path(tmp, "paper-python"), "#!/bin/sh\nexit 97\n")
            env = os.environ.copy()
            env.update(PYTHON=str(interpreter), PAPER_PYTHON=str(unused))
            env.pop("PYTHONOPTIMIZE", None)
            result = subprocess.run(
                [str(RUN), "check"], cwd=ROOT, env=env, capture_output=True, text=True, check=False
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                log.read_text().splitlines(),
                ["-m unittest discover -s tests -v", "scripts/study.py"],
            )

    def test_paper_commands_validate_and_use_paper_python(self):
        with TemporaryDirectory() as tmp:
            ambient = _write_executable(
                Path(tmp, "ambient-python"),
                f"#!/bin/sh\nprintf '%s\\n' \"$*\" >> {shlex.quote(str(Path(tmp, 'ambient.log')))}\nexit 97\n",
            )
            tool_log = Path(tmp, "paper-tool.json")
            tool = Path(tmp, "paper_tool.py")
            tool.write_text(
                "import json, pathlib, sys\n"
                f"pathlib.Path({str(tool_log)!r}).write_text(json.dumps(sys.argv[1:]))\n"
            )
            env = os.environ.copy()
            env.update(
                PYTHON=str(ambient),
                PAPER_PYTHON=sys.executable,
                GNN_PAPER_TOOL=str(tool),
            )
            env.pop("PYTHONOPTIMIZE", None)
            expected = {
                "paper-check": ["check", "--repo", str(ROOT)],
                "paper": ["build", "--out", str(ROOT / "output/manuscript"), "--repo", str(ROOT)],
            }
            for command, arguments in expected.items():
                with self.subTest(command=command):
                    result = subprocess.run(
                        [str(RUN), command], cwd=ROOT, env=env, capture_output=True, text=True, check=False
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(tool_log.read_text()), arguments)
                    self.assertFalse(Path(tmp, "ambient.log").exists())
                    tool_log.unlink()

    def test_paper_commands_name_the_rejected_interpreter_variable(self):
        with TemporaryDirectory() as tmp:
            self._write_old_version_sitecustomize(tmp)
            ambient = _write_executable(Path(tmp, "ambient-python"), "#!/bin/sh\nexit 97\n")
            tool = Path(tmp, "paper_tool.py")
            tool_log = Path(tmp, "paper-tool.log")
            tool.write_text(f"import pathlib\npathlib.Path({str(tool_log)!r}).write_text('ran')\n")
            env = os.environ.copy()
            env.update(GNN_PAPER_TOOL=str(tool), PYTHONPATH=tmp, PYTHONOPTIMIZE="1")
            for override, variable in ((None, "PYTHON"), ("", "PYTHON"), (sys.executable, "PAPER_PYTHON")):
                env["PYTHON"] = str(ambient) if override else sys.executable
                if override is None:
                    env.pop("PAPER_PYTHON", None)
                else:
                    env["PAPER_PYTHON"] = override
                for command in ("paper-check", "paper"):
                    with self.subTest(command=command, override=override):
                        result = subprocess.run(
                            [str(RUN), command], cwd=ROOT, env=env, capture_output=True, text=True, check=False
                        )
                        self.assertNotEqual(result.returncode, 0)
                        self.assertIn("gnn-models requires Python 3.14 or 3.15", result.stderr)
                        self.assertIn(f"; set {variable} to a supported interpreter", result.stderr)
                        self.assertFalse(tool_log.exists(), "the paper tool should not run with an unsupported interpreter")


if __name__ == "__main__":
    unittest.main()
