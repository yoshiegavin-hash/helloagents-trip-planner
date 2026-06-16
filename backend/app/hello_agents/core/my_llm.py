"""MyLLM - 独立的 LLM 封装模块

支持 OpenAI 兼容接口、DashScope (通义千问)、ModelScope、Ollama 等后端。
不依赖 base-agent 项目，完全独立。
"""

import os
import requests
from typing import Optional, List, Dict, Iterator


class _OllamaChunk:
    """模拟 OpenAI 流式响应的 chunk 对象"""
    def __init__(self, content: str):
        self.choices = [type('obj', (), {'delta': type('obj', (), {'content': content})()})()]


class OllamaClient:
    """用 requests 替代 OpenAI SDK，解决 Windows 上 httpx 与 Ollama 不兼容的问题"""
    def __init__(self, base_url: str, timeout: int = 60):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout

    class ChatCompletions:
        def __init__(self, client):
            self._client = client

        def create(self, model: str, messages: List[Dict[str, str]], temperature: float = 0, stream: bool = True, **kw):
            url = f"{self._client.base_url}/chat/completions"
            payload = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "stream": False,
            }
            resp = requests.post(url, json=payload, timeout=self._client.timeout)
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            for char in content:
                yield _OllamaChunk(char)

    @property
    def chat(self):
        return type('obj', (), {'completions': self.ChatCompletions(self)})()


class MyLLM:
    """LLM 封装 - 支持 OpenAI 兼容接口"""

    def __init__(
        self,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        provider: Optional[str] = "auto",
        **kwargs
    ):
        self.provider = provider or "auto"

        # Ollama provider
        if provider == "ollama":
            print("正在使用 Ollama Provider (本地模型)")
            self.provider = "ollama"
            self.base_url = base_url or "http://localhost:11434/v1"
            self.model = model or os.getenv("LLM_MODEL_ID") or "llama3.2:1b"
            self.temperature = kwargs.get('temperature', 0.7)
            self.max_tokens = kwargs.get('max_tokens')
            self.timeout = kwargs.get('timeout', 60)
            self.client = OllamaClient(base_url=self.base_url, timeout=self.timeout)
            return

        # ModelScope provider
        if provider == "modelscope":
            api_key_resolved = api_key or os.getenv("MODELSCOPE_API_KEY")
            if api_key_resolved:
                print("正在使用自定义的 ModelScope Provider")
                self.provider = "modelscope"
                self.api_key = api_key_resolved
                self.base_url = base_url or "https://api-inference.modelscope.cn/v1/"
                self.model = model or os.getenv("LLM_MODEL_ID") or "Qwen/Qwen2.5-VL-72B-Instruct"
                self.temperature = kwargs.get('temperature', 0.7)
                self.max_tokens = kwargs.get('max_tokens')
                self.timeout = kwargs.get('timeout', 60)
                self.client = self._create_openai_client(self.api_key, self.base_url, self.timeout)
                return

        # Default: OpenAI-compatible (DashScope, etc.)
        self.provider = "openai_compatible"
        self.api_key = api_key or os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or ""
        self.base_url = base_url or os.getenv("LLM_BASE_URL") or "https://dashscope.aliyuncs.com/compatible-mode/v1"
        self.model = model or os.getenv("LLM_MODEL_ID") or "qwen-plus"
        self.temperature = kwargs.get('temperature', 0.7)
        self.max_tokens = kwargs.get('max_tokens')
        self.timeout = kwargs.get('timeout', 120)
        self.client = self._create_openai_client(self.api_key, self.base_url, self.timeout)

    def _create_openai_client(self, api_key: str, base_url: str, timeout: int):
        """创建 OpenAI 兼容客户端"""
        from openai import OpenAI
        return OpenAI(api_key=api_key, base_url=base_url, timeout=timeout)

    def invoke(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """非流式调用，返回完整响应文本"""
        temperature = kwargs.get('temperature', getattr(self, 'temperature', 0.7))
        print(f"🧠 正在调用 {self.model} 模型...")
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                stream=False,
            )
            content = response.choices[0].message.content or ""
            return content
        except Exception as e:
            print(f"❌ 调用LLM API时发生错误: {e}")
            return ""

    def stream_invoke(self, messages: List[Dict[str, str]], **kwargs) -> Iterator[str]:
        """流式调用，逐字符生成响应"""
        temperature = kwargs.get('temperature', getattr(self, 'temperature', 0.7))
        print(f"🧠 正在调用 {self.model} 模型...")
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                stream=True,
            )
            for chunk in response:
                content = chunk.choices[0].delta.content or ""
                if content:
                    yield content
        except Exception as e:
            print(f"❌ 调用LLM API时发生错误: {e}")
