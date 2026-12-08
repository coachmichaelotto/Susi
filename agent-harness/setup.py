#!/usr/bin/env python3
"""setup.py for cli-anything-susi

Install with: pip install -e .
"""

from setuptools import setup, find_namespace_packages

with open("cli_anything/susi/README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="cli-anything-susi",
    version="1.0.0",
    description="CLI harness for the Susi ElevenLabs Conversational AI agent",
    long_description=long_description,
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
            "cli-anything-susi=cli_anything.susi.susi_cli:main",
        ],
    },
    package_data={"cli_anything.susi": ["skills/*.md"]},
    include_package_data=True,
    zip_safe=False,
)
