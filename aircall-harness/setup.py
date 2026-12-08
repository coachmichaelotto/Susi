#!/usr/bin/env python3
"""setup.py for cli-anything-aircall

Install with: pip install -e .
"""

from setuptools import setup, find_namespace_packages

with open("cli_anything/aircall/README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="cli-anything-aircall",
    version="1.0.0",
    description="CLI harness for the Aircall telephony REST API",
    long_description="CLI harness for the Aircall telephony REST API",
    long_description_content_type="text/markdown",
    packages=find_namespace_packages(include=["cli_anything.*"]),
    python_requires=">=3.10",
    install_requires=[
        "click>=8.0.0",
        "prompt-toolkit>=3.0.0",
    ],
    extras_require={"dev": ["pytest>=7.0.0"]},
    entry_points={
        "console_scripts": [
            "cli-anything-aircall=cli_anything.aircall.aircall_cli:main",
        ],
    },
    package_data={"cli_anything.aircall": ["skills/*.md"]},
    include_package_data=True,
    zip_safe=False,
)
