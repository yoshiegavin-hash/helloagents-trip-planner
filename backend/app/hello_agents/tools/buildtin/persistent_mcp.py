"""持久化 MCP 工具 — 避免每次调用都启动 uvx 子进程"""

import asyncio
import threading
from typing import Dict, Any, Optional, List

from hello_agents.tools.buildtin.protocol_tools import MCPTool


class _PersistentClient:
    """持久化的 fastmcp Client，进程启动时创建，复用所有调用"""

    def __init__(self, server_command: List[str], env: Dict[str, str]):
        self.server_command = server_command
        self.env = env
        self._client = None
        self._lock = threading.Lock()

    def _ensure_client(self):
        if self._client is not None:
            return self._client
        from fastmcp import Client
        from fastmcp.client.transports import PythonStdioTransport
        transport = PythonStdioTransport(
            command=self.server_command[0],
            args=self.server_command[1:],
            env=self.env,
        )
        self._client = Client(transport)
        return self._client

    def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """同步调用（内部处理异步）"""
        client = self._ensure_client()
        loop = None
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            pass

        if loop and loop.is_running():
            # 已有运行中的事件循环（在 ThreadPoolExecutor 中）
            import concurrent.futures
            import threading

            def _run_in_thread():
                new_loop = asyncio.new_event_loop()
                asyncio.set_event_loop(new_loop)
                try:
                    return new_loop.run_until_complete(
                        client.call_tool(tool_name, arguments)
                    )
                finally:
                    new_loop.close()

            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(_run_in_thread)
                result = future.result()
        else:
            result = asyncio.run(client.call_tool(tool_name, arguments))

        # fastmcp Client.call_tool 返回 CallToolResult
        if hasattr(result, 'content') and result.content:
            # content 是列表，取第一个的 text
            for item in result.content:
                if hasattr(item, 'text') and item.text:
                    return item.text
            return str(result.content)
        return str(result)

    def close(self):
        if self._client:
            try:
                asyncio.get_event_loop().run_until_complete(
                    self._client.__aexit__(None, None, None)
                )
            except Exception:
                pass
            self._client = None


class PersistentMCPTool(MCPTool):
    """使用持久化连接的 MCP 工具，避免每次调用都启动 uvx 子进程"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # 如果有 server_command（外部 MCP 服务器），创建持久化客户端
        self._persistent_client = None
        if self.server_command:
            self._persistent_client = _PersistentClient(
                server_command=self.server_command,
                env=self.env,
            )

    def run(self, parameters: Dict[str, Any]) -> str:
        """执行 MCP 操作 — 使用持久化连接"""
        action = parameters.get("action", "").lower()
        if not action and "tool_name" in parameters:
            action = "call_tool"
            parameters["action"] = action

        # call_tool 且有持久化客户端 → 直接调用，不启动新进程
        if action == "call_tool" and self._persistent_client:
            tool_name = parameters.get("tool_name")
            arguments = parameters.get("arguments", {})
            if not tool_name:
                return "错误：必须指定 tool_name 参数"
            try:
                return self._persistent_client.call_tool(tool_name, arguments)
            except Exception as e:
                return f"MCP 调用失败: {str(e)}"

        # 其他操作（list_tools 等）仍走原来的路径
        return super().run(parameters)
