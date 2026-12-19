param(
    [ValidateSet("all", "claude", "gemini", "codex", "cursor", "windsurf", "copilot", "opencode")]
    [string]$Target = "all"
)

$ErrorActionPreference = "Stop"
$SkillName = "youtube-agent-skill"
$SrcDir = Split-Path -Parent $MyInvocation.MyCommand.Path

function Install-Into {
    param([string]$Dest, [string]$Label)
    New-Item -ItemType Directory -Force -Path $Dest | Out-Null
    Copy-Item -Force "$SrcDir\SKILL.md" "$Dest\SKILL.md"
    Copy-Item -Force "$SrcDir\AGENTS.md" "$Dest\AGENTS.md"
    if (Test-Path "$Dest\scripts") { Remove-Item -Recurse -Force "$Dest\scripts" }
    Copy-Item -Recurse -Force "$SrcDir\scripts" "$Dest\scripts"
    Write-Host "[+] Installed for $Label -> $Dest" -ForegroundColor Green
}

switch ($Target) {
    "claude"   { Install-Into "$HOME\.claude\skills\$SkillName" "Claude Code" }
    "gemini"   { Install-Into "$HOME\.gemini\skills\$SkillName" "Gemini CLI" }
    "codex"    { Install-Into "$HOME\.codex\skills\$SkillName" "OpenAI Codex CLI" }
    "opencode" { Install-Into "$HOME\.config\opencode\skills\$SkillName" "OpenCode" }
    "cursor"   { Install-Into "$PWD\.cursor\skills\$SkillName" "Cursor" }
    "windsurf" { Install-Into "$PWD\.windsurf\skills\$SkillName" "Windsurf" }
    "copilot"  { Install-Into "$PWD\.github\skills\$SkillName" "GitHub Copilot" }
    default {
        Install-Into "$HOME\.claude\skills\$SkillName" "Claude Code"
        Install-Into "$HOME\.gemini\skills\$SkillName" "Gemini CLI"
        Install-Into "$HOME\.codex\skills\$SkillName" "OpenAI Codex CLI"
        Install-Into "$HOME\.config\opencode\skills\$SkillName" "OpenCode"
    }
}

python -m pip install --quiet -r "$SrcDir\requirements.txt"
Write-Host "[OK] Done! Optional: winget install Gyan.FFmpeg && pip install faster-whisper" -ForegroundColor Green
