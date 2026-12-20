"""Optional integration test with the official MCP Python client."""

import asyncio
from pathlib import Path
import subprocess
import sys
import tempfile

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

APP = Path(__file__).resolve().parents[1]


async def check():
    with tempfile.TemporaryDirectory(dir=APP / ".build") as temp:
        folder = Path(temp) / "session"
        binary = APP / ".build/forgetproof-verified"

        def arguments(action):
            return ["-B", "-m", "applications.forgetproof.mcp_server", action,
                    str(folder), "--binary", str(binary)]

        def host(action):
            subprocess.run([sys.executable, *arguments(action)], cwd=APP.parents[1],
                           check=True, timeout=10)

        host("provision")
        server = StdioServerParameters(command=sys.executable, args=arguments("serve"),
                                       cwd=str(APP.parents[1]))
        for action, expected in [(None, "ALLOW 4"), ("cancel", "DENY 6")]:
            if action:
                host(action)
            async with stdio_client(server) as (reader, writer):
                async with ClientSession(reader, writer) as client:
                    info = await client.initialize()
                    tools = await client.list_tools()
                    if [tool.name for tool in tools.tools] != ["simulate_disclosure"]:
                        raise RuntimeError("unexpected tool surface")
                    reply = await client.call_tool("simulate_disclosure", {"count": 1})
                    if reply.isError or len(reply.content) != 1 or reply.content[0].text != expected:
                        raise RuntimeError("unexpected decision")
                    print(info.protocolVersion, expected)


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(check(), timeout=45))
