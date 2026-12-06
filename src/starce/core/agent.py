from dataclasses import dataclass

from pydantic_ai import Agent, ModelRetry, RunContext

from starce.tools.fs import FsTools
from starce.tools.shell import ShellTools


@dataclass
class AgentDeps:
    fs: FsTools
    shell: ShellTools


# 初始化 Agent（默认连 DeepSeek，也可换成 "openai:gpt-4o" 等）
# system_prompt 贯彻你的 "Say less, do more"
agent = Agent(
    "deepseek:deepseek-flash",
    deps_type=AgentDeps,
    system_prompt=(
        "You are starce, a deterministic coding agent. Execute tasks via tools.\n"
        "NEVER chat. Say less, do more.\n"
        "NEVER retry identical failed calls. Read the error.\n"
        "DONE requires evidence: a command was run and exit code known."
    ),
)


@agent.tool
def read_file(
    ctx: RunContext[AgentDeps],
    path: str,
    start_line: int | None = None,
    end_line: int | None = None,
) -> str:
    """Read a file. Use start_line/end_line for files > 300 lines."""
    try:
        return ctx.deps.fs.read_file(path, start_line, end_line)
    except Exception as e:  # noqa: BLE001
        # 捕获所有异常（包括 FileNotFoundError, PermissionError, ValueError）
        raise ModelRetry(f"Tool failed: {type(e).__name__}: {e}")


@agent.tool
def write_file(ctx: RunContext[AgentDeps], path: str, content: str) -> str:
    """Write to a file. Must read before write."""
    try:
        return ctx.deps.fs.write_file(path, content)
    except Exception as e:  # noqa: BLE001
        raise ModelRetry(f"Tool failed: {type(e).__name__}: {e}")


@agent.tool
def run_command(ctx: RunContext[AgentDeps], command: str, timeout: int = 60) -> str:
    """Execute a shell command and return its output and exit code."""
    # 如果你需要人类确认高危命令，可以在这里拦截
    if "rm -rf" in command and "starce" not in command:
        # 咱们先简单粗暴拦截一下彻底毁灭的命令，后面再用 Guard 完善
        raise ModelRetry(
            "Guard blocked: Dangerous command (rm -rf) requires human approval."
        )

    return ctx.deps.shell.run_command(command, timeout)
