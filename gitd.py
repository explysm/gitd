import asyncio
import argparse
import sys
import httpx
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from textual.app import App, ComposeResult
from textual.containers import Container, VerticalScroll
from textual.events import Key
from textual.widgets import Header, Footer, Static, Input, Label
from textual.binding import Binding
from textual.theme import Theme


@dataclass
class Asset:
    name: str
    size: int
    download_url: str


@dataclass
class Release:
    tag_name: str
    published_at: str
    body: str
    assets: list[Asset]
    expanded: bool = False


class GitD(App):
    initial_repo = ""

    CSS = """
    Screen {
        background: $surface;
    }
    
    #header {
        height: auto;
        background: $panel;
        padding: 1;
    }
    
    #hotkeys {
        color: $text-muted;
        margin-bottom: 1;
    }
    
    #repo-input {
        margin-bottom: 1;
    }
    
    #releases {
        height: 100%;
        padding: 1;
    }
    
    .release {
        background: $panel;
        margin-bottom: 1;
        padding: 1;
        border: solid $border;
    }
    
    .release:focus, .release.selected {
        border: solid $primary;
    }
    
    .release-header {
        color: $text;
    }
    
    .release-meta {
        color: $text-muted;
    }
    
    .asset {
        background: $surface-darken-1;
        margin: 1 0 1 2;
        padding: 1;
        color: $text;
    }
    
    .asset-download {
        color: $success;
    }
    
    #status {
        background: $panel;
        padding: 1;
        color: $text-muted;
    }
    
    #status.error {
        color: $error;
    }
    
    #status.success {
        color: $success;
    }
    
    #status.downloading {
        color: $warning;
    }
    
    #progress-bar {
        color: $primary;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("r", "refresh", "Refresh"),
        Binding("enter", "toggle_expand", "Expand"),
        Binding("d", "download", "Download"),
        Binding("up", "move_up", "Up"),
        Binding("down", "move_down", "Down"),
    ]

    def __init__(self):
        super().__init__()
        self.releases: list[Release] = []
        self.selected_index: int = 0
        self.selected_asset_index: int = -1
        self.downloading: bool = False
        self.current_download: Optional[asyncio.Task] = None
        self.download_progress: tuple[int, int, float] = (0, 0, 0)  # downloaded, total, speed

    def compose(self) -> ComposeResult:
        yield Header()
        with Container(id="header"):
            yield Static("↑↓ Navigate · Enter Expand · D Download · R Refresh · Q Quit", id="hotkeys")
            yield Input(placeholder="owner/repo (e.g., explysm/gitd)", id="repo-input")
        with VerticalScroll(id="releases"):
            yield Static("Enter a repository to browse releases", id="releases-content")
        with Container(id="status"):
            yield Label("", id="status-text")
            yield Static("", id="progress-bar")

    def on_mount(self) -> None:
        if self.initial_repo:
            inp = self.query_one("#repo-input")
            inp.value = self.initial_repo
            self.set_status("Fetching releases...", "info")
            asyncio.create_task(self.fetch_releases(self.initial_repo))
        else:
            self.query_one("#repo-input").focus()

    def on_key(self, event: Key) -> None:
        if event.key == "enter":
            focused = self.focused
            if not isinstance(focused, Input):
                self.action_toggle_expand()
                event.prevent_default()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        repo = event.value.strip()
        if "/" not in repo:
            self.set_status("Invalid format. Use owner/repo", "error")
            return
        self.set_status("Fetching releases...", "info")
        asyncio.create_task(self.fetch_releases(repo))
        self.set_focus(None)

    async def fetch_releases(self, repo: str) -> None:
        try:
            async with httpx.AsyncClient(follow_redirects=True) as client:
                resp = await client.get(
                    f"https://api.github.com/repos/{repo}/releases",
                    timeout=30.0
                )
                if resp.status_code == 404:
                    self.set_status("Repository not found", "error")
                    return
                if resp.status_code == 403:
                    self.set_status("Rate limited. Try again later", "error")
                    return
                if resp.status_code != 200:
                    self.set_status(f"Error: {resp.status_code}", "error")
                    return

                data = resp.json()
                if not data:
                    self.set_status("No releases found", "info")
                    self.releases = []
                    self.render_releases()
                    return

                self.releases = []
                for item in data:
                    assets = []
                    for asset in item.get("assets", []):
                        assets.append(Asset(
                            name=asset["name"],
                            size=asset["size"],
                            download_url=asset["browser_download_url"]
                        ))
                    self.releases.append(Release(
                        tag_name=item.get("tag_name", "Unknown"),
                        published_at=item.get("published_at", "")[:10],
                        body=item.get("body", "")[:100],
                        assets=assets
                    ))

                self.selected_index = 0
                self.set_status(f"Loaded {len(self.releases)} releases", "success")
                self.render_releases()

        except httpx.RequestError as e:
            self.set_status(f"Connection error: {str(e)[:50]}", "error")
        except Exception as e:
            self.set_status(f"Error: {str(e)[:50]}", "error")

    def render_releases(self) -> None:
        container = self.query_one("#releases-content")
        if not self.releases:
            container.update("No releases")
            return

        lines = []
        for i, release in enumerate(self.releases):
            prefix = "▶" if release.expanded else "▼"
            selected = "→ " if i == self.selected_index else "  "
            asset_count = len(release.assets)
            lines.append(f"{selected}[{prefix}] {release.tag_name} ({release.published_at}) - {asset_count} assets")

            if release.expanded:
                if not release.assets:
                    lines.append("    (no assets)")
                else:
                    for j, asset in enumerate(release.assets):
                        size_str = self.format_size(asset.size)
                        is_selected = i == self.selected_index and j == self.selected_asset_index
                        indicator = "→ " if is_selected else "  "
                        lines.append(f"    {indicator}{asset.name} ({size_str})")

        content = "\n".join(lines)
        container.update(content)
        
        def do_scroll():
            self.scroll_to_selection()
        self.set_timer(0.01, do_scroll)

    def format_size(self, size: float) -> str:
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"

    def scroll_to_selection(self) -> None:
        try:
            scroll = self.query_one("#releases")
            line_num = 0
            for i, release in enumerate(self.releases):
                if i == self.selected_index:
                    if self.selected_asset_index >= 0 and release.expanded:
                        line_num += 1 + self.selected_asset_index
                    break
                line_num += 1
                if release.expanded:
                    line_num += max(1, len(release.assets))
            
            scroll.scroll_to(y=line_num)
        except Exception:
            pass

    def on_resize(self, event) -> None:
        self.render_releases()

    def set_status(self, message: str, typ: str = "info") -> None:
        status = self.query_one("#status-text")
        status.update(message)
        status.remove_class("error", "success", "downloading")
        if typ in ("error", "success", "downloading"):
            status.add_class(typ)
        self.update_progress_bar(typ == "downloading")

    def update_progress_bar(self, active: bool = False) -> None:
        bar = self.query_one("#progress-bar")
        if not active:
            bar.update("")
            return
        downloaded, total, speed = self.download_progress
        bar_width = 30
        if total > 0:
            pct = (downloaded / total) * 100
            filled = int(bar_width * downloaded / total)
            bar_str = "[" + "█" * filled + "░" * (bar_width - filled) + f"] {pct:.1f}% {self.format_size(speed)}/s"
        else:
            bar_str = f"[{'░' * bar_width}] {self.format_size(downloaded)} {self.format_size(speed)}/s"
        bar.update(bar_str)

    def action_move_up(self) -> None:
        if not self.releases:
            return
        release = self.releases[self.selected_index]
        if release.expanded and self.selected_asset_index > 0:
            self.selected_asset_index -= 1
        elif self.selected_index > 0:
            self.selected_index -= 1
            prev_release = self.releases[self.selected_index]
            self.selected_asset_index = len(prev_release.assets) - 1 if prev_release.expanded and prev_release.assets else -1
        else:
            self.selected_index = len(self.releases) - 1
            last_release = self.releases[self.selected_index]
            self.selected_asset_index = len(last_release.assets) - 1 if last_release.expanded and last_release.assets else -1
        self.render_releases()

    def action_move_down(self) -> None:
        if not self.releases:
            return
        release = self.releases[self.selected_index]
        if release.expanded and self.selected_asset_index < len(release.assets) - 1:
            self.selected_asset_index += 1
        elif self.selected_index < len(self.releases) - 1:
            self.selected_index += 1
            self.selected_asset_index = -1
        else:
            self.selected_index = 0
            self.selected_asset_index = -1
        self.render_releases()

    def action_toggle_expand(self) -> None:
        if self.releases and 0 <= self.selected_index < len(self.releases):
            self.releases[self.selected_index].expanded = not self.releases[self.selected_index].expanded
            self.render_releases()

    def action_refresh(self) -> None:
        inp = self.query_one("#repo-input")
        if inp.value:
            repo = inp.value.strip()
            if "/" not in repo:
                self.set_status("Invalid format. Use owner/repo", "error")
                return
            self.set_status("Fetching releases...", "info")
            asyncio.create_task(self.fetch_releases(repo))

    def action_download(self) -> None:
        if not self.releases or self.downloading:
            return

        release = self.releases[self.selected_index]
        if not release.expanded or not release.assets:
            self.set_status("Expand release first to see assets", "error")
            return

        if self.selected_asset_index < 0:
            self.set_status("Select an asset with arrow keys", "error")
            return

        asset = release.assets[self.selected_asset_index]

        asyncio.create_task(self.download_asset(asset))

    async def download_asset(self, asset: Asset) -> None:
        self.downloading = True
        self.set_status(f"Downloading {asset.name}...", "downloading")

        try:
            async with httpx.AsyncClient(follow_redirects=True) as client:
                async with client.stream("GET", asset.download_url, timeout=None) as resp:
                    if resp.status_code != 200:
                        self.set_status(f"Download failed: {resp.status_code}", "error")
                        self.downloading = False
                        return

                    total_size = int(resp.headers.get("content-length", 0))
                    downloaded = 0
                    start_time = asyncio.get_event_loop().time()

                    with open(asset.name, "wb") as f:
                        async for chunk in resp.aiter_bytes(chunk_size=8192):
                            f.write(chunk)
                            downloaded += len(chunk)
                            elapsed = asyncio.get_event_loop().time() - start_time
                            if elapsed > 0:
                                speed = downloaded / elapsed
                                self.download_progress = (downloaded, total_size, speed)
                                if total_size > 0:
                                    pct = (downloaded / total_size) * 100
                                    self.set_status(
                                        f"Downloading {asset.name}: {pct:.1f}%",
                                        "downloading"
                                    )
                                else:
                                    self.set_status(
                                        f"Downloading {asset.name}: {self.format_size(downloaded)}",
                                        "downloading"
                                    )

            self.download_progress = (0, 0, 0)
            self.set_status(f"Downloaded {asset.name} successfully!", "success")

        except Exception as e:
            self.set_status(f"Download error: {str(e)[:50]}", "error")

        self.downloading = False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="GitHub Releases Browser")
    parser.add_argument("repo", nargs="?", help="Repository in owner/repo format")
    args = parser.parse_args()
    
    app = GitD()
    if args.repo:
        app.initial_repo = args.repo
    app.run()
