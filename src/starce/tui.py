from rich.console import Console

console = Console()


async def render_stream(stream_generator):
    # 开启 Thinking 状态圈
    status = console.status("[dim]> Thinking...[/dim]", spinner="dots")
    status.start()

    content = ""
    first_chunk = True

    # 遍历流（接收 delta 增量）
    async for chunk in stream_generator:
        if first_chunk:
            status.stop()  # 收到第一个字，关掉 Thinking
            first_chunk = False

        content += chunk
        # 直接打印原始流，不强行实时渲染 Markdown
        console.print(chunk, end="", highlight=False, soft_wrap=True)

    if first_chunk:
        status.stop()  # 如果一直没出字就结束了，也要关掉

    console.print("\n")  # 最后补个换行
    return content
