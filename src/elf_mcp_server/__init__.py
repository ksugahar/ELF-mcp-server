"""MCP server for working with the ELF/MAGIC electromagnetic analysis product."""

__version__ = "4.0.1"

from .python_client import ElfClient, ElfRunResult, IEmeshBuilder, MaiBuilder, doctor, suggest_mei_mai_example

__all__ = ["ElfClient", "ElfRunResult", "IEmeshBuilder", "MaiBuilder", "__version__", "doctor", "suggest_mei_mai_example"]
