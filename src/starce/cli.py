import os

os.environ["PYDANTIC_AI_NO_BANNER"] = "1"

import asyncio
import time
from pathlib import Path

from pydantic_ai import AgentRunResultEvent
from pydantic_ai.messages import (
    FunctionToolCallEvent,
    FunctionToolResultEvent,
    PartDeltaEvent,
    PartStartEvent,
    TextPartDelta,
    ThinkingPartDelta,
)
from rich.live import Live

from starce.core.agent import AgentDeps, agent
from starce.tools.fs import FsTools
from starce.tools.shell import ShellTools
from starce.tui import console


async def cli():
    root = Path.cwd()
    deps = AgentDeps(
        fs=FsTools(root),
        shell=ShellTools(str(root))
    )
    
    console.print(f"[bold cyan]StarTrace-AI | starce[/bold cyan] [dim](cwd: {root})[/dim]")
    console.print("[dim]Type /help for commands. Type /exit to quit.[/dim]")
    
    history = []

    while True:
        try:
            user_input = console.input("\n[bold green]❯ [/bold green]").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Session ended.[/dim]")
            break

        if not user_input:
            continue

        if user_input.startswith("/"):
            cmd = user_input.lower()
            if cmd in ("/exit", "/quit", "/q"):
                console.print("[dim]Session ended.[/dim]")
                break
            elif cmd == "/help":
                console.print("[bold cyan]Available commands:[/bold cyan]")
                console.print("  /exit, /quit, /q  - End the session")
                console.print("  /clear            - Clear conversation history")
                console.print("  /help             - Show this help menu")
                continue
            elif cmd == "/clear":
                history = []
                console.clear()
                console.print(f"[bold cyan]StarTrace-AI | starce[/bold cyan] [dim](cwd: {root})[/dim]")
                console.print("[dim]History cleared.[/dim]")
                continue
            else:
                console.print(f"[bold red]Unknown command: {user_input}[/bold red]")
                continue

        is_texting = False
        final_result = None
        
        thinking_start_time = 0.0
        thinking_content = ""
        live_display = None

        async with agent.run_stream_events(user_input, deps=deps, message_history=history) as events:
            async for event in events:
                
                # 1. 处理 Start 事件 (包含思考的第一段和回答的第一段)
                if isinstance(event, PartStartEvent):
                    # 如果开始思考
                    if event.part.part_kind == 'thinking':
                        thinking_start_time = time.time()
                        thinking_content = event.part.content or ""
                        if not live_display:
                            live_display = Live("", refresh_per_second=10, console=console, transient=True)
                            live_display.start()
                        
                        # 修复 Python 3.10 的 f-string 反斜杠问题
                        display_text = "\n".join(thinking_content.splitlines()[-3:])
                        live_display.update(f"[dim]{display_text}[/dim]")
                        
                    # 如果直接开始输出文本
                    elif event.part.part_kind == 'text':
                        if live_display:
                            live_display.stop()
                            live_display = None
                            duration = time.time() - thinking_start_time
                            console.print(f"[dim]✓ Thought in {duration:.1f}s[/dim]")
                            
                        if not is_texting:
                            console.print("\n[bold green]🤖 Answer:[/bold green]")
                            is_texting = True
                            
                        if event.part.content:
                            console.print(event.part.content, end="", highlight=False, soft_wrap=True)

                # 2. 处理 Delta 增量事件
                elif isinstance(event, PartDeltaEvent):
                    # 后续思考增量
                    if isinstance(event.delta, ThinkingPartDelta) and event.delta.content_delta:
                        thinking_content += event.delta.content_delta
                        if live_display:
                            # 修复 Python 3.10 的 f-string 反斜杠问题
                            display_text = "\n".join(thinking_content.splitlines()[-3:])
                            live_display.update(f"[dim]{display_text}[/dim]")
                            
                    # 后续文本增量
                    elif isinstance(event.delta, TextPartDelta) and event.delta.content_delta:
                        if live_display:
                            live_display.stop()
                            live_display = None
                            duration = time.time() - thinking_start_time
                            console.print(f"[dim]✓ Thought in {duration:.1f}s[/dim]")
                            
                        if not is_texting:
                            console.print("\n[bold green]🤖 Answer:[/bold green]")
                            is_texting = True
                        console.print(event.delta.content_delta, end="", highlight=False, soft_wrap=True)

                # 3. 工具调用
                elif isinstance(event, FunctionToolCallEvent):
                    if live_display:
                        live_display.stop()
                        live_display = None
                        duration = time.time() - thinking_start_time
                        console.print(f"\n[dim]✓ Thought in {duration:.1f}s[/dim]")
                        
                    if is_texting:
                        console.print()
                        is_texting = False
                        
                    tool_name = getattr(event.part, 'tool_name', 'unknown_tool')
                    console.print(f"\n[bold yellow]⚙️ Tool Call:[/bold yellow] [cyan]{tool_name}[/cyan]")
                    args_str = str(getattr(event.part, 'args', {}))
                    if len(args_str) > 150:
                        args_str = args_str[:150] + "..."
                    console.print(f"[dim]   Args: {args_str}[/dim]")

                # 4. 工具结果
                elif isinstance(event, FunctionToolResultEvent):
                    res_content = getattr(event, 'result', None)
                    res_str = str(getattr(res_content, 'content', res_content)) if res_content else "No result"
                    if len(res_str) > 200:
                        res_str = res_str[:200] + "\n   ... (truncated)"
                    console.print(f"[dim]   Result: {res_str}[/dim]")
                
                # 5. 运行结束
                elif isinstance(event, AgentRunResultEvent):
                    final_result = event.result

        if final_result:
            history = final_result.all_messages()
            
        console.print()

def main():
    try:
        asyncio.run(cli())
    except KeyboardInterrupt:
        pass

if __name__ == "__main__":
    main()