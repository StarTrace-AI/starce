from pathlib import Path

import pytest
from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart

from starce.core.agent import AgentDeps, agent
from starce.tools.fs import FsTools
from starce.tools.shell import ShellTools

from .scriped_model import ScriptedModel


@pytest.fixture
def deps(tmp_path: Path):
    return AgentDeps(
        fs=FsTools(tmp_path),
        shell=ShellTools(str(tmp_path)),
    )


def test_full_cycle_read_then_write(deps, tmp_path: Path):
    (tmp_path / "hello.txt").write_text("original", encoding="utf-8")

    script = [
        # 第一步：读文件
        ModelResponse(
            parts=[ToolCallPart("read_file", {"path": "hello.txt"}, "call_1")]
        ),
        # 第二步：写文件
        ModelResponse(
            parts=[
                ToolCallPart(
                    "write_file", {"path": "hello.txt", "content": "changed"}, "call_2"
                )
            ]
        ),
        # 第三步：结束
        ModelResponse(parts=[TextPart("Done.")]),
    ]

    with agent.override(model=ScriptedModel(script)):
        result = agent.run_sync("modify hello.txt", deps=deps)

    assert "Done." in str(result.output)
    assert (tmp_path / "hello.txt").read_text(encoding="utf-8") == "changed"


def test_write_without_read_gets_retried(deps, tmp_path: Path):
    script = [
        # 第一步：直接写，应该被拦截
        ModelResponse(
            parts=[
                ToolCallPart(
                    "write_file", {"path": "bad.txt", "content": "x"}, "call_1"
                )
            ]
        ),
        # 第二步：模型吃瘪后，乖乖去读（虽然文件不存在）
        ModelResponse(parts=[ToolCallPart("read_file", {"path": "bad.txt"}, "call_2")]),
        # 第三步：放弃
        ModelResponse(parts=[TextPart("I cannot do this.")]),
    ]

    with agent.override(model=ScriptedModel(script)):
        result = agent.run_sync("write bad.txt", deps=deps)

    assert "cannot" in str(result.output).lower()
