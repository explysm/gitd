# GitHub Release Downloader TUI

## Project Overview
- **Project Name**: gitd (GitHub Release Downloader)
- **Type**: Terminal User Interface (TUI) Application
- **Core Functionality**: Browse GitHub repository releases and download release assets via CLI
- **Target Users**: Users with low-end/slow PCs who need a lightweight way to download GitHub release assets

## UI/UX Specification

### Layout Structure
- **Single screen layout** with three main sections:
  1. **Header Bar**: App title + repo input field
  2. **Main Content Area**: List of releases (scrollable)
  3. **Footer/Status Bar**: Instructions and download progress

### Visual Design
- **Color Palette**:
  - Background: `#1e1e2e` (dark blue-gray)
  - Surface: `#313244` (lighter gray)
  - Primary: `#89b4fa` (soft blue)
  - Secondary: `#a6e3a1` (green - for downloads)
  - Accent: `#f38ba8` (red - for errors)
  - Text Primary: `#cdd6f4`
  - Text Muted: `#6c7086`
  - Border: `#45475a`

- **Typography**:
  - Font: System monospace
  - Title: Bold, 14px
  - Body: Regular, 12px
  - Small: 10px

- **Spacing**:
  - Padding: 1 unit (8px equivalent)
  - Margin between elements: 1 unit

### Components

1. **Repo Input Field**
   - Placeholder: "owner/repo (e.g., explysm/gitd)"
   - On Enter: Fetch releases from GitHub API

2. **Release List**
   - Each release shows: tag name, release date, asset count
   - Expandable to show assets
   - Selected state: highlighted with primary color

3. **Asset List (within release)**
   - Shows: filename, file size, download button indicator
   - Press Enter/D to download

4. **Download Progress**
   - Shows: filename, progress bar, percentage, speed
   - Can cancel with Ctrl+C

5. **Status Messages**
   - Loading: "Fetching releases..."
   - Error: Red text with error message
   - Success: Green text confirmation

### Interactive Behaviors
- **Arrow Up/Down**: Navigate releases
- **Enter**: Expand/collapse release to show assets
- **D or Enter (on asset)**: Start download
- **Ctrl+C**: Cancel download / Exit app
- **R**: Refresh releases
- **Q**: Quit application

## Functionality Specification

### Core Features
1. **GitHub API Integration**
   - Use GitHub Releases API (no auth required for public repos)
   - Fetch all releases for a given owner/repo
   - Parse release info: tag, date, body, assets

2. **Release Browsing**
   - Display all releases in a scrollable list
   - Show release metadata (tag, date, asset count)
   - Expand to see individual assets

3. **Asset Download**
   - Download selected asset to current directory
   - Show progress with percentage and speed
   - Stream download to handle large files efficiently (lightweight)

4. **Error Handling**
   - Invalid repo format: "Invalid format. Use owner/repo"
   - Repo not found: "Repository not found"
   - Network error: "Connection error. Check internet"
   - No releases: "No releases found"

### Edge Cases
- Empty release list
- Releases with no assets
- Very long release/asset names (truncate with ellipsis)
- Large files (stream download, show progress)
- Rate limiting (show message, retry later)

## Technical Implementation
- **Framework**: Textual (modern, asyncio-native TUI)
- **HTTP Client**: httpx (async, lightweight)
- **No external dependencies** beyond these two

## Acceptance Criteria
1. User can enter "owner/repo" and see all releases
2. User can navigate releases with arrow keys
3. User can expand a release to see assets
4. User can download an asset with progress display
5. App handles errors gracefully with clear messages
6. Works on low-end systems (minimal memory, no heavy processing)
