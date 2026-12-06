import re
import subprocess


class ShellTools:
    def __init__(self, cwd: str):
        self.cwd = cwd

    def run_command(self, command: str, timeout: int = 60) -> str:
        """
        执行终端命令，带超时和防阻塞机制。
        自动截断过长的输出，防止撑爆大模型的上下文。
        """
        try:
            # stdin=subprocess.DEVNULL 防止交互式命令（如 npm init）卡死
            result = subprocess.run(
                command,
                check=False,
                shell=True,
                cwd=self.cwd,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=timeout,
                encoding="utf-8",
                errors="replace",
            )

            exit_code = result.returncode
            stdout = result.stdout.strip()
            stderr = result.stderr.strip()

            # 组合输出
            output = f"Exit code: {exit_code}\n"
            if stdout:
                output += f"--- STDOUT ---\n{self._smart_truncate(stdout)}\n"
            if stderr:
                output += f"--- STDERR ---\n{self._smart_truncate(stderr)}\n"

            return output

        except subprocess.TimeoutExpired:
            return f"ERROR: Command timed out after {timeout} seconds. Killed process."
        except Exception as e:  # noqa: BLE001
            return f"ERROR: Execution failed: {e!s}"

    def _smart_truncate(self, text: str, max_lines: int = 100) -> str:
        """智能截断：保留头尾，提取报错信息"""
        lines = text.splitlines()
        if len(lines) <= max_lines:
            return text

        # 提取包含报错关键字的行及其上下文
        error_lines = []
        for i, line in enumerate(lines):
            if re.search(
                r"(Error|Exception|FAILED|Traceback|Assertion)", line, re.IGNORECASE
            ):
                # 提取报错行及前后 5 行
                start = max(0, i - 5)
                end = min(len(lines), i + 6)
                error_lines.extend(lines[start:end])

        # 去重并保持顺序
        seen = set()
        unique_errors = []
        for line in error_lines:
            if line not in seen:
                seen.add(line)
                unique_errors.append(line)

        error_summary = ""
        if unique_errors:
            error_summary = (
                "\n--- KEY ERRORS EXTRACTED ---\n"
                + "\n".join(unique_errors[:50])
                + "\n"
            )

        # 头尾保留兜底
        head = lines[:20]
        tail = lines[-30:]
        return (
            f"{error_summary}\n"
            f"--- TRUNCATED (Total {len(lines)} lines) ---\n"
            f"[HEAD]\n" + "\n".join(head) + "\n...\n[TAIL]\n" + "\n".join(tail)
        )
