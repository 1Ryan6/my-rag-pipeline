"""
FileSystem MCP Client
=====================
Spawns the official @modelcontextprotocol/server-filesystem Node.js server
as a subprocess over stdio, discovers its tools, and proxies tool calls.

Sandboxed directories are configured in Settings.MCP_ALLOWED_DIRS.
"""

from __future__ import annotations

import logging
from contextlib import AsyncExitStack, asynccontextmanager

from core.config import settings
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

logger = logging.getLogger(__name__)


class FileSystemMCPClient:
    """
    Async client that manages a single long-lived connection to the
    @modelcontextprotocol/server-filesystem MCP server.

    Usage (managed by FastAPI lifespan — do not instantiate directly):
        client = FileSystemMCPClient()
        await client.start()
        tools = await client.get_tools()
        result = await client.call_tool("read_file", {"path": "/..."})
        await client.stop()
    """

    def __init__(self) -> None:
        self._session: ClientSession | None = None
        self._exit_stack: AsyncExitStack | None = None
        self._tools: list[dict] | None = None

    async def start(self) -> None:
        """Launch the MCP server subprocess and initialise the session."""
        server_params = StdioServerParameters(
            command="npx",
            args=[
                "-y",
                "@modelcontextprotocol/server-filesystem",
                *settings.MCP_ALLOWED_DIRS,
            ],
            env=None,
        )

        self._exit_stack = AsyncExitStack()
        read_stream, write_stream = await self._exit_stack.enter_async_context(
            stdio_client(server_params)
        )
        self._session = await self._exit_stack.enter_async_context(
            ClientSession(read_stream, write_stream)
        )
        await self._session.initialize()
        logger.info(
            "FileSystem MCP server started. Allowed dirs: %s", settings.MCP_ALLOWED_DIRS
        )

    async def stop(self) -> None:
        """Shut down the MCP server subprocess gracefully."""
        if self._exit_stack:
            await self._exit_stack.aclose()
            self._session = None
            self._tools = None
            logger.info("FileSystem MCP server stopped.")

    async def get_tools(self) -> list[dict]:
        """
        Return MCP tools formatted as Ollama tool dicts so they can be passed
        directly into ollama.chat(tools=...).

        Result is cached after the first call.
        """
        if self._tools is not None:
            return self._tools

        if self._session is None:
            raise RuntimeError("MCP client is not started.")

        response = await self._session.list_tools()
        self._tools = [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description or "",
                    "parameters": tool.inputSchema if tool.inputSchema else {},
                },
            }
            for tool in response.tools
        ]
        logger.info("Discovered %d MCP tools.", len(self._tools))
        return self._tools

    async def call_tool(self, name: str, arguments: dict) -> str:
        """
        Forward a tool call to the MCP server and return the text result.

        Args:
            name: The tool name (e.g. "read_file").
            arguments: The arguments dict from Ollama's tool_call.

        Returns:
            A plain-text string representation of the MCP tool result.
        """
        if self._session is None:
            raise RuntimeError("MCP client is not started.")

        result = await self._session.call_tool(name, arguments)

        # MCP returns a list of content blocks; concatenate text blocks.
        text_parts = [
            block.text
            for block in result.content
            if hasattr(block, "text") and block.text
        ]
        return "\n".join(text_parts) if text_parts else "(no content returned)"


# Module-level singleton — set by the FastAPI lifespan hook in main.py
mcp_client: FileSystemMCPClient | None = None


@asynccontextmanager
async def lifespan_mcp():
    """
    FastAPI-compatible async context manager that starts and stops the
    FileSystem MCP client for the duration of the application's lifetime.

    Attach this inside the main lifespan in main.py.
    """
    global mcp_client
    mcp_client = FileSystemMCPClient()
    try:
        await mcp_client.start()
        yield
    finally:
        await mcp_client.stop()
        mcp_client = None
