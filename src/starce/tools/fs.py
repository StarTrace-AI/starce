from pathlib import Path


class FsTools:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self._read: set[Path] = set()
        self._read_lines_count: dict[Path, int] = {}
        self.MAX_CUMULATIVE_LINES = 300

    def read_file(self, path: str, start_line: int | None = None, end_line: int | None = None) -> str:
        p = self._resolve(path)
        if not p.is_file():
            raise FileNotFoundError(path)
        
        lines = p.read_text(encoding="utf-8").splitlines()
        total_lines = len(lines)

        if start_line is None:
            if total_lines > 300:
                raise PermissionError(f"File '{path}' has {total_lines} lines. Blind read forbidden. Use start_line/end_line.")
            start_line = 1
            end_line = total_lines
        else:
            # 修复 1：参数校验
            if start_line < 1:
                raise ValueError("start_line must be >= 1")
            if start_line > total_lines:
                raise ValueError(f"start_line {start_line} is greater than total lines {total_lines}")
            if end_line is None:
                end_line = start_line + 99

        if end_line < start_line:
            raise ValueError("end_line must be >= start_line")
        if end_line - start_line > 150:
            raise ValueError("Cannot read more than 150 lines at once.")

        lines_fetched = min(end_line, total_lines) - start_line + 1
        prev_read = self._read_lines_count.get(p, 0)
        
        if prev_read + lines_fetched > self.MAX_CUMULATIVE_LINES:
            raise PermissionError(f"Cumulative read limit exceeded for '{path}'. Stop reading the whole file in chunks!")
        
        self._read_lines_count[p] = prev_read + lines_fetched
        self._read.add(p)

        actual_end = min(end_line, total_lines)
        return "\n".join(f"{i+1:4d} | {lines[i]}" for i in range(start_line-1, actual_end))

    def write_file(self, path: str, content: str) -> str:
        p = self._resolve(path)
        # 修复 2：如果文件不存在，允许直接创建（不需要先 read）
        if p.exists() and p not in self._read:
            raise PermissionError(f"Read before write violated: {path}. Call read_file first.")
        
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        self._read.add(p) # 写完之后默认已读
        return f"Wrote {p.relative_to(self.root)} ({len(content)} chars)"

    def _resolve(self, path: str) -> Path:
        p = (self.root / path).resolve()
        if not p.is_relative_to(self.root):
            raise PermissionError(f"Path outside sandbox: {path}")
        return p
