import subprocess
import sys
from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py


class BuildPyWithNltkData(build_py):
    def run(self) -> None:
        script = Path(__file__).resolve().parent / "admin-tools" / "download-data.py"
        subprocess.run([sys.executable, str(script)], check=True)
        super().run()


setup(cmdclass={"build_py": BuildPyWithNltkData})
