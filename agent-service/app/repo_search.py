# 远程 GitHub 源码的下载、缓存和检索层。缓存文件来自远程仓库，不是本地开发目录。
# 先确保快照可用，再进行关键词查找或指定行区间读取；搜索结果提供路径、行号和片段。
# 新手阅读配套：docs/agent/python-reading.md 与 backend-walkthrough.md。

import asyncio
import io
import os
import re
import shutil
import tarfile
import time
from pathlib import Path, PurePosixPath
from typing import Any, Dict, List, Optional

import httpx

from .config import settings


class RepoError(Exception):
    pass


def _origin_matches(value: str) -> bool:
    def normalize(url: str) -> str:
        return url.strip().rstrip("/").removesuffix(".git")

    return normalize(value) == normalize(settings.github_repo_url)


# 只接受仓库内相对路径，拒绝目录穿越及 .git；archive 读文件时还会校验 resolve 后路径。
def _safe_relative_path(path: str) -> str:
    cleaned = path.strip().lstrip("/")
    pure = PurePosixPath(cleaned)
    if not cleaned or ".." in pure.parts or ".git" in pure.parts:
        raise RepoError("非法的仓库文件路径")
    return str(pure)


def _archive_url() -> str:
    repo = settings.github_repo_url.removesuffix(".git").rstrip("/")
    owner_repo = repo.split("github.com/", 1)[-1]
    return f"https://codeload.github.com/{owner_repo}/tar.gz/refs/heads/{settings.github_branch}"


class RepoSearch:
    """Read-only GitHub repository access.

    The primary path downloads a small GitHub archive into agent-service/.cache,
    so diagnostics still work when github.com:443 is blocked but codeload works.
    A shallow git clone remains as a fallback.
    """

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._last_sync = 0.0
        self._last_error = ""
        self._mode = ""

    @property
    def root(self) -> Path:
        return settings.repo_cache_path

    def _detect_mode(self) -> str:
        if (self.root / ".git").exists():
            return "git"
        if (self.root / ".github-archive").exists():
            return "archive"
        return ""

    # 异步启动系统 git 子进程，收集标准输出/错误并限制等待时间。
    # args 是参数列表，不是交给 shell 的任意命令字符串。
    async def _git(
        self,
        args: List[str],
        cwd: Optional[Path] = None,
        timeout: float = 30.0,
        allowed_codes: tuple = (0,),
    ) -> str:
        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        process = await asyncio.create_subprocess_exec(
            "git",
            *args,
            cwd=str(cwd or self.root),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
        )
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=timeout)
        except asyncio.TimeoutError as exc:
            process.kill()
            await process.wait()
            raise RepoError("Git 操作超时") from exc
        if process.returncode not in allowed_codes:
            message = stderr.decode("utf-8", errors="replace").strip()[:500]
            raise RepoError(message or f"Git 命令失败（{process.returncode}）")
        return stdout.decode("utf-8", errors="replace")

    async def _remote_url(self) -> str:
        if not (self.root / ".git").exists():
            return ""
        try:
            return (await self._git(["remote", "get-url", "origin"], timeout=10)).strip()
        except RepoError:
            return ""

    async def _clone(self, target: Path) -> None:
        temporary = target.with_name(f"{target.name}.tmp-{int(time.time())}")
        if temporary.exists():
            shutil.rmtree(temporary)
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            await self._git(
                [
                    "clone",
                    "--depth",
                    "1",
                    "--single-branch",
                    "--branch",
                    settings.github_branch,
                    settings.github_repo_url,
                    str(temporary),
                ],
                cwd=target.parent,
                timeout=75,
            )
            if target.exists():
                shutil.rmtree(target)
            temporary.rename(target)
        finally:
            if temporary.exists():
                shutil.rmtree(temporary, ignore_errors=True)

    # 下载到临时目录，逐个提取普通且大小合规的文件，完成后再替换缓存。
    # 网络下载 tar.gz 到内存，再提取合规普通文件到临时目录，完成后替换缓存。
    # 这段会写缓存文件，不会修改开发者工作区的业务源码。
    async def _download_archive(self, target: Path) -> None:
        temporary = target.with_name(f"{target.name}.tmp-{int(time.time())}")
        if temporary.exists():
            shutil.rmtree(temporary)
        temporary.mkdir(parents=True, exist_ok=True)
        try:
            async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
                response = await client.get(_archive_url())
                response.raise_for_status()
                data = response.content
            if len(data) > 30 * 1024 * 1024:
                raise RepoError("GitHub 仓库快照体积异常")
            extracted = 0
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
                for member in archive.getmembers():
                    if not member.isfile() or member.size > settings.repo_max_file_bytes:
                        continue
                    parts = PurePosixPath(member.name).parts
                    if len(parts) < 2 or ".." in parts or ".git" in parts:
                        continue
                    relative = PurePosixPath(*parts[1:])
                    if not relative.parts:
                        continue
                    destination = temporary / Path(*relative.parts)
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    source = archive.extractfile(member)
                    if source is None:
                        continue
                    with source, destination.open("wb") as handle:
                        shutil.copyfileobj(source, handle)
                    extracted += 1
            if not extracted:
                raise RepoError("GitHub 仓库快照为空")
            (temporary / ".github-archive").write_text(
                f"{settings.github_repo_url}#{settings.github_branch}\n", encoding="utf-8"
            )
            if target.exists():
                shutil.rmtree(target)
            temporary.rename(target)
        finally:
            if temporary.exists():
                shutil.rmtree(temporary, ignore_errors=True)

    # 进程内锁合并首次下载/刷新；archive 优先，首次失败才尝试浅克隆。
    # 所有搜索/读文件前先调用：检查缓存类型与过期时间，必要时下载或刷新。
    # 实例内 asyncio.Lock 防止同进程重复初始化；首次下载 archive 失败才回退浅克隆。
    async def ensure_repo(self, force: bool = False) -> Dict[str, Any]:
        async with self._lock:
            now = time.time()
            ttl = max(30, settings.repo_cache_ttl_seconds)
            mode = self._detect_mode()
            if force and mode:
                shutil.rmtree(self.root, ignore_errors=True)
                mode = ""
            if not mode:
                self._last_error = ""
                errors: List[str] = []
                try:
                    await self._download_archive(self.root)
                    mode = "archive"
                except Exception as exc:  # network, HTTP or archive errors
                    errors.append(f"GitHub 快照失败：{exc}")
                    if self.root.exists():
                        shutil.rmtree(self.root, ignore_errors=True)
                    try:
                        await self._clone(self.root)
                        mode = "git"
                    except Exception as clone_exc:
                        errors.append(f"Git clone 失败：{clone_exc}")
                        raise RepoError("；".join(errors) + "。请检查 GitHub 网络连接。") from clone_exc
                self._last_sync = now
            elif now - self._last_sync > ttl:
                try:
                    if mode == "archive":
                        await self._download_archive(self.root)
                    else:
                        remote = await self._remote_url()
                        if not _origin_matches(remote):
                            shutil.rmtree(self.root)
                            await self._download_archive(self.root)
                        else:
                            await self._git(
                                ["fetch", "--depth", "1", "origin", settings.github_branch],
                                timeout=45,
                            )
                            await self._git(["reset", "--hard", "FETCH_HEAD"], timeout=20)
                    self._last_sync = now
                    self._last_error = ""
                except RepoError as exc:
                    self._last_error = str(exc)
                except Exception as exc:
                    self._last_error = f"仓库刷新失败：{exc}"

            self._mode = self._detect_mode() or mode
            if self._mode == "git":
                head = (await self._git(["rev-parse", "HEAD"], timeout=10)).strip()
                branch = (await self._git(["rev-parse", "--abbrev-ref", "HEAD"], timeout=10)).strip()
            else:
                head = settings.github_branch
                branch = settings.github_branch
            return {
                "source": settings.github_repo_url,
                "branch": branch,
                "head": head,
                "syncedAt": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(self._last_sync or now)),
                "cachePath": str(self.root),
                "stale": bool(self._last_error),
                "warning": self._last_error,
            }

    def _iter_cached_files(self):
        marker = {".github-archive"}
        code_suffixes = {
            ".ts", ".tsx", ".js", ".jsx", ".vue", ".py", ".sql",
            ".css", ".less", ".html", ".yml", ".yaml",
        }
        files = []
        for path in self.root.rglob("*"):
            if not path.is_file() or path.name in marker:
                continue
            relative = path.relative_to(self.root)
            if ".git" in relative.parts:
                continue
            relative_text = relative.as_posix()
            suffix = path.suffix.lower()
            if suffix in code_suffixes:
                score = 0 if relative_text.startswith(("src/", "server/src/")) else 1
            elif suffix in {".md", ".txt"}:
                score = 3
            elif suffix in {".png", ".jpg", ".jpeg", ".gif", ".ico", ".woff", ".woff2"}:
                score = 9
            else:
                score = 2
            files.append((score, relative_text, relative, path))
        files.sort(key=lambda item: (item[0], item[1]))
        for _, _, relative, path in files:
            yield relative, path

    # 关键词按 OR 匹配并优先扫描源码；这是文本检索，没有向量索引或 embedding。
    async def _search_archive(self, terms: List[str], limit: int) -> List[Dict[str, Any]]:
        matches: List[Dict[str, Any]] = []
        lowered = [term.lower() for term in terms]
        for relative, path in self._iter_cached_files():
            if len(matches) >= limit:
                break
            try:
                if path.stat().st_size > settings.repo_max_file_bytes:
                    continue
                raw = path.read_bytes()
                if b"\x00" in raw[:2048]:
                    continue
                text = raw.decode("utf-8", errors="replace")
            except OSError:
                continue
            for line_no, line in enumerate(text.splitlines(), start=1):
                if any(term in line.lower() for term in lowered):
                    matches.append(
                        {
                            "path": relative.as_posix(),
                            "line": line_no,
                            "snippet": line.strip()[:320],
                        }
                    )
                    if len(matches) >= limit:
                        break
        return matches

    # 把用户 query 拆成关键词；先准备远程缓存，再按 archive/git 模式进行 OR 文本匹配。
    # 返回 matches，每项是路径、行号和片段，repo 字段说明缓存来源。
    async def search_code(self, query: str, limit: int = 8) -> Dict[str, Any]:
        terms = [term for term in re.split(r"\s+", query.strip()) if len(term) >= 2][:6]
        if not terms:
            raise RepoError("搜索关键词不能为空")
        meta = await self.ensure_repo()
        matches: List[Dict[str, Any]] = []
        if self._mode == "git":
            args = ["grep", "-n", "-I", "-i", "-F", "--max-count", str(max(1, min(limit * 4, 80)))]
            for term in terms:
                args.extend(["-e", term])
            args.append("--")
            output = await self._git(args, timeout=25, allowed_codes=(0, 1))
            seen = set()
            pattern = re.compile(r"^(.+?):(\d+):(.*)$")
            for line in output.splitlines():
                parsed = pattern.match(line)
                if not parsed:
                    continue
                path, line_no, content = parsed.groups()
                key = (path, line_no)
                if key in seen:
                    continue
                seen.add(key)
                matches.append(
                    {"path": path, "line": int(line_no), "snippet": content.strip()[:320]}
                )
                if len(matches) >= limit:
                    break
        else:
            matches = await self._search_archive(terms, limit)
        return {"query": query, "matches": matches, "repo": meta}

    # 默认读取 120 行，单次最多 400 行，避免代码结果挤占上下文。
    # 读取指定仓库相对路径的行区间，默认 120 行，最多 400 行，并返回真实行号。
    # archive 模式还校验解析后路径仍位于缓存目录中，不能用 ../ 跳到宿主机其他目录。
    async def read_file(self, path: str, start_line: int = 1, end_line: Optional[int] = None) -> Dict[str, Any]:
        clean = _safe_relative_path(path)
        meta = await self.ensure_repo()
        start = max(1, int(start_line))
        end = max(start, int(end_line or start + 119))
        end = min(end, start + 399)
        if self._mode == "git":
            content = await self._git(["show", f"HEAD:{clean}"], timeout=20)
        else:
            target = (self.root / clean).resolve()
            try:
                target.relative_to(self.root.resolve())
            except ValueError as exc:
                raise RepoError("非法的仓库文件路径") from exc
            if not target.is_file():
                raise RepoError(f"仓库中不存在文件：{clean}")
            content = target.read_text(encoding="utf-8", errors="replace")
        encoded = content.encode("utf-8")
        if len(encoded) > settings.repo_max_file_bytes:
            content = encoded[: settings.repo_max_file_bytes].decode("utf-8", errors="replace")
        lines = content.splitlines()
        selected = lines[start - 1 : end]
        return {
            "path": clean,
            "startLine": start,
            "endLine": min(end, len(lines)),
            "totalLines": len(lines),
            "content": "\n".join(selected),
            "repo": meta,
        }

    async def list_files(self, prefix: str = "", limit: int = 80) -> Dict[str, Any]:
        meta = await self.ensure_repo()
        prefix_clean = prefix.strip().lstrip("/")
        if self._mode == "git":
            output = await self._git(["ls-tree", "-r", "--name-only", "HEAD"], timeout=20)
            names = output.splitlines()
        else:
            names = [relative.as_posix() for relative, _ in self._iter_cached_files()]
        files = [
            path
            for path in names
            if path and (not prefix_clean or path.startswith(prefix_clean))
        ][: max(1, min(limit, 200))]
        return {"prefix": prefix_clean, "files": files, "repo": meta}


repo_search = RepoSearch()
