[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateScript({ Test-Path -LiteralPath $_ -PathType Container })]
    [string] $EspRoot,

    [string] $Sha256Sums
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $EspRoot).Path
$required = @(
    'EFI\BOOT\BOOTAA64.EFI',
    'EFI\UniXNU\Payloads\DarwinBoot.efi',
    'EFI\UniXNU\Payloads\kernel.macho',
    'EFI\UniXNU\Payloads\kernel.macho.adt',
    'EFI\UniXNU\unixnu.toml'
)

foreach ($relative in $required) {
    $path = Join-Path $root $relative
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        throw "Missing required ESP file: $relative"
    }
}

$config = Get-Content -LiteralPath (Join-Path $root 'EFI\UniXNU\unixnu.toml') -Raw
if ($config -notmatch 'path\s*=\s*"Payloads/kernel\.macho"') {
    throw 'unixnu.toml does not select Payloads/kernel.macho'
}
if ($config -notmatch 'args\s*=\s*"[^"]*window-auto=0') {
    throw 'unixnu.toml does not force window-auto=0 for Gaokun3'
}

if (-not $Sha256Sums) {
    $candidates = @(
        (Join-Path $root 'SHA256SUMS'),
        (Join-Path (Split-Path -Parent $root) 'SHA256SUMS'),
        (Join-Path (Split-Path -Parent $root) 'ESP-SHA256SUMS')
    )
    $Sha256Sums = $candidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
}

if ($Sha256Sums) {
    $sumPath = (Resolve-Path -LiteralPath $Sha256Sums).Path
    $checked = 0
    foreach ($line in Get-Content -LiteralPath $sumPath) {
        if ($line -match '^([0-9a-fA-F]{64})\s+\*?(.+)$') {
            $expected = $Matches[1].ToLowerInvariant()
            $relative = $Matches[2].Trim()
            # Actions writes runner-absolute paths, while a local checksum
            # file may use paths relative to the ESP. Keep the EFI subtree.
            $relative = $relative -replace '^.*?[\\/]EFI[\\/]', 'EFI\'
            $relative = $relative -replace '^\./', ''
            $relative = $relative -replace '/', '\\'
            $candidate = Join-Path $root $relative
            if (-not (Test-Path -LiteralPath $candidate -PathType Leaf)) {
                continue
            }
            $actual = (Get-FileHash -LiteralPath $candidate -Algorithm SHA256).Hash.ToLowerInvariant()
            if ($actual -ne $expected) {
                throw "SHA-256 mismatch: $relative`nexpected $expected`nactual   $actual"
            }
            $checked++
        }
    }
    if ($checked -lt 4) {
        throw "The checksum file verified only $checked ESP files; expected at least 4"
    }
    Write-Host "SHA-256 verified: $checked files"
} else {
    Write-Warning 'No SHA256SUMS file found; required-file checks only'
}

Write-Host "Gaokun3 ESP looks consistent: $root"
