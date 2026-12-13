# bead-haystack

Give a Haystack Agent a bead sandbox for running Bash commands and working with files. The tools share one Linux environment, so a command can use a file written by another tool.

## Installation

Requires Python 3.11 or later.

```sh
pip install bead-haystack
```

Set `BEAD_API_KEY` in the environment that runs your Python application. See the [bead API key guide](https://docs.bead.run/api-key) for how to get a key.

## Usage

`BeadToolset` includes four tools:

- `run_bash_command` runs Bash commands and returns their exit code and output.
- `write_file` writes text to a file.
- `read_file` returns a file's text.
- `list_directory` lists files and directories.

Run the tools directly:

```python
from haystack_integrations.tools.bead import BeadToolset

toolset = BeadToolset(timeout=120)
tools = {tool.name: tool for tool in toolset}
path = "/tmp/hello.txt"

try:
    tools["write_file"].invoke(path=path, content="Hello from bead\n")
    print(tools["run_bash_command"].invoke(command="cat /tmp/hello.txt"))
    print(tools["read_file"].invoke(path=path))
finally:
    toolset.close()
```

Pass `tools=BeadToolset()` to a Haystack `Agent` to let the Agent call the tools. Close the toolset when you're finished. Save the toolset as a bundle in serialized Agents to preserve its shared sandbox configuration.

## License

Apache-2.0. See [LICENSE.txt](LICENSE.txt).
