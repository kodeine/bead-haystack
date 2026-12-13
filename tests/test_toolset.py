# SPDX-License-Identifier: Apache-2.0

from unittest.mock import Mock, patch

import pytest
from haystack import Pipeline
from haystack.components.agents import Agent
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.core.errors import SerializationError
from haystack.utils import Secret

from haystack_integrations.tools.bead import BeadToolset


def test_tools_share_one_bead_sandbox(monkeypatch):
    monkeypatch.setenv("BEAD_API_KEY", "bead-test-only")
    monkeypatch.setenv("E2B_API_KEY", "e2b-test-only")
    monkeypatch.setenv("E2B_DOMAIN", "other.invalid")
    monkeypatch.setenv("E2B_API_URL", "https://other.invalid")
    toolset = BeadToolset(sandbox_template="custom", timeout=90, metadata={"project": "test"})

    with patch("haystack_integrations.tools.bead.Sandbox.create") as create:
        sandbox = create.return_value
        sandbox.commands.run.return_value = Mock(exit_code=0, stdout="hello", stderr="")
        sandbox.files.read.return_value = "hello"
        tools = {tool.name: tool for tool in toolset}

        assert "/tmp/demo" in tools["write_file"].invoke(path="/tmp/demo", content="hello")
        assert "hello" in tools["run_bash_command"].invoke(command="cat /tmp/demo")
        assert tools["read_file"].invoke(path="/tmp/demo") == "hello"
        toolset.close()

    create.assert_called_once_with(
        api_key="bead-test-only",
        domain="bead.run",
        api_url="https://api.bead.run",
        debug=False,
        template="custom",
        timeout=90,
        metadata={"project": "test"},
    )
    sandbox.files.write.assert_called_once_with("/tmp/demo", "hello")
    sandbox.commands.run.assert_called_once_with("cat /tmp/demo", timeout=60)
    sandbox.files.read.assert_called_once_with("/tmp/demo")
    sandbox.kill.assert_called_once_with()


def test_agent_pipeline_round_trip(monkeypatch):
    monkeypatch.setenv("BEAD_API_KEY", "bead-test-only")
    toolset = BeadToolset(sandbox_template="custom", timeout=90, metadata={"project": "test"})
    monkeypatch.setenv("OPENAI_API_KEY", "openai-test-only")
    agent = Agent(chat_generator=OpenAIChatGenerator(), tools=toolset)
    pipeline = Pipeline()
    pipeline.add_component("agent", agent)

    with patch("haystack_integrations.tools.bead.Sandbox.create") as create:
        serialized = pipeline.dumps()
        restored = Pipeline.loads(serialized).get_component("agent").tools

    create.assert_not_called()
    assert "bead-test-only" not in serialized
    assert isinstance(restored, BeadToolset)
    assert restored.to_dict() == toolset.to_dict()
    assert {tool.name for tool in restored} == {"run_bash_command", "read_file", "write_file", "list_directory"}


def test_literal_secret_cannot_be_serialized():
    toolset = BeadToolset(api_key=Secret.from_token("bead-test-only"))
    with pytest.raises(ValueError):
        toolset.to_dict()


def test_individual_tools_require_serializing_the_toolset():
    for tool in BeadToolset():
        with pytest.raises(SerializationError):
            tool.to_dict()


def test_sandbox_url_override_is_rejected(monkeypatch):
    monkeypatch.setenv("E2B_SANDBOX_URL", "https://other.invalid")
    with patch("haystack_integrations.tools.bead.Sandbox.create") as create:
        with pytest.raises(ValueError, match="Unset E2B_SANDBOX_URL"):
            BeadToolset().warm_up()
    create.assert_not_called()
