"""LLM服务模块"""

from hello_agents.core.my_llm import MyLLM
from ..config import get_settings

# 全局LLM实例
_llm_instance = None


def get_llm() -> MyLLM:
    """
    获取LLM实例(单例模式)

    Returns:
        MyLLM实例（本地 hello-agents 版本，支持 Ollama / ModelScope）
    """
    global _llm_instance

    if _llm_instance is None:
        settings = get_settings()

        # MyLLM 会自动从环境变量读取配置
        # 包括 OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL 等
        # provider 默认 "auto"，可切换为 "ollama" / "modelscope"
        _llm_instance = MyLLM()

        print(f"✅ LLM服务初始化成功（本地 MyLLM）")
        print(f"   提供商: {getattr(_llm_instance, 'provider', 'auto')}")
        print(f"   模型: {_llm_instance.model}")

    return _llm_instance


def reset_llm():
    """重置LLM实例(用于测试或重新配置)"""
    global _llm_instance
    _llm_instance = None

