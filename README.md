# GitD - GitHub Releases Browser

A terminal UI application for browsing and downloading GitHub releases.

## Features

- Browse GitHub repository releases
- View release assets (downloadable files)
- Download assets with progress bar
- Navigate using keyboard shortcuts

## Installation

```bash
pip install -r requirements.txt
```
## Optional:

Add this in your .bashrc/.zshrc file or easier access:
```bash
alias gitd="python3 $HOME/path/to/repo/gitd.py"
```
## Usage

```bash
python gitd.py [owner/repo]
```
Or on MacOS/Linux:

```bash
python3 gitd.py [owner/repo]
```

### Keyboard Shortcuts

| Key | Action |
|-----|--------|
| Up/Down | Navigate releases and assets |
| Enter | Expand/collapse release |
| D | Download selected asset |
| R | Refresh releases |
| Q | Quit |

## Example

```bash
python gitd.py explysm/gitd
```

## Requirements

- Python 3.12+
- textual
- httpx
