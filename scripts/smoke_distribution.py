"""Install each built artifact in an isolated venv, outside the source tree."""

import os
import subprocess
import sys
import tempfile
import venv
from pathlib import Path

import tomli

SMOKE = """
import sys
from importlib.metadata import version
from importlib.resources import files
from promptir import Compiler, check_candidate, build_project, init_project
from pathlib import Path

assert version("promptir") == sys.argv[1]
assert files("promptir").joinpath("py.typed").is_file()
assert Compiler().compile("  Summarize   this. ").prompt == "Summarize this."
assert not check_candidate("Wait 10 minutes.", "Wait 10 seconds.").checks_passed
init_project()
Path("prompt.txt").write_text("Explain this.", encoding="utf-8")
assert build_project().passed
"""


def main():
    expected = tomli.loads(Path("pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    artifacts = sorted(Path("dist").resolve().glob("*.whl"))
    artifacts += sorted(Path("dist").resolve().glob("*.tar.gz"))
    if len(artifacts) != 2:
        raise RuntimeError("Expected exactly one wheel and one source distribution")
    for artifact in artifacts:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            env = root / "venv"
            venv.EnvBuilder(with_pip=True).create(env)
            scripts = env / ("Scripts" if os.name == "nt" else "bin")
            python = scripts / ("python.exe" if os.name == "nt" else "python")
            cli = scripts / ("promptir.exe" if os.name == "nt" else "promptir")
            clean_env = dict(os.environ)
            clean_env.pop("PYTHONPATH", None)
            for args in (
                [python, "-m", "pip", "install", str(artifact)],
                [python, "-m", "pip", "check"],
                [python, "-I", "-c", SMOKE, expected],
                [cli, "--version"],
                [cli, "doctor"],
            ):
                subprocess.run(args, cwd=root, env=clean_env, check=True)
            print(f"Installed and verified {artifact.name}", flush=True)


if __name__ == "__main__":
    main()
