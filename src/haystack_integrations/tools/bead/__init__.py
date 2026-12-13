# SPDX-License-Identifier: Apache-2.0

import os
from typing import Any

from e2b import Sandbox
from haystack.core.errors import SerializationError
from haystack.core.serialization import generate_qualified_class_name
from haystack.tools import Toolset
from haystack.utils import Secret, deserialize_secrets_inplace
from haystack_integrations.tools.e2b import (
    E2BSandbox,
    ListDirectoryTool,
    ReadFileTool,
    RunBashCommandTool,
    WriteFileTool,
)

__all__ = ["BeadToolset"]


class _BeadSandbox(E2BSandbox):
    def __init__(self, api_key: Secret, sandbox_template: str, timeout: int, metadata: dict[str, str] | None) -> None:
        super().__init__(api_key=api_key, sandbox_template=sandbox_template, timeout=timeout)
        self.metadata = metadata

    def warm_up(self) -> None:
        """Start the shared bead sandbox on first use."""
        if self._sandbox is None:
            if os.environ.get("E2B_SANDBOX_URL"):
                raise ValueError("Unset E2B_SANDBOX_URL to use bead sandbox endpoints.")
            api_key = self.api_key.resolve_value()
            if not api_key:
                raise ValueError("Set BEAD_API_KEY to your bead API key.")
            self._sandbox = Sandbox.create(
                api_key=api_key,
                domain="bead.run",
                api_url="https://api.bead.run",
                debug=False,
                template=self.sandbox_template,
                timeout=self.timeout,
                metadata=self.metadata,
            )

    def to_dict(self) -> dict[str, Any]:
        # Upstream individual tools deserialize the sandbox as E2BSandbox.
        raise SerializationError("Serialize BeadToolset as a bundle to preserve bead routing.")


class BeadToolset(Toolset):
    """Run commands and manage files in one bead sandbox from a Haystack Agent."""

    def __init__(
        self,
        *,
        api_key: Secret = Secret.from_env_var("BEAD_API_KEY"),
        sandbox_template: str = "base",
        timeout: int = 120,
        metadata: dict[str, str] | None = None,
    ) -> None:
        """
        Configure the shared sandbox.

        :param api_key: bead key, read from BEAD_API_KEY by default.
        :param sandbox_template: Template name or ID.
        :param timeout: Sandbox lifetime in seconds.
        :param metadata: Optional labels attached when the sandbox is created.
        """
        self._sandbox_owner = _BeadSandbox(api_key, sandbox_template, timeout, metadata)
        super().__init__(
            tools=[
                RunBashCommandTool(sandbox=self._sandbox_owner),
                WriteFileTool(sandbox=self._sandbox_owner),
                ReadFileTool(sandbox=self._sandbox_owner),
                ListDirectoryTool(sandbox=self._sandbox_owner),
            ]
        )

    def warm_up(self) -> None:
        """Start the shared sandbox."""
        self._sandbox_owner.warm_up()

    def close(self) -> None:
        """Delete the shared sandbox."""
        self._sandbox_owner.close()

    def to_dict(self) -> dict[str, Any]:
        """Serialize the sandbox configuration."""
        sandbox = self._sandbox_owner
        return {
            "type": generate_qualified_class_name(type(self)),
            "data": {
                "api_key": sandbox.api_key.to_dict(),
                "sandbox_template": sandbox.sandbox_template,
                "timeout": sandbox.timeout,
                "metadata": sandbox.metadata,
            },
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BeadToolset":
        """Restore the toolset and its shared sandbox configuration."""
        settings = dict(data["data"])
        deserialize_secrets_inplace(settings, keys=["api_key"])
        return cls(**settings)
