# Capture a local private History snapshot; refuse overwrite, source writes and journals.
param([string]$Source='C:\Projects\history\var\history.sqlite',[string]$Destination=(Join-Path $PSScriptRoot 'local-results\cr02a\snapshot.sqlite'))
$ErrorActionPreference='Stop'
$src=(Resolve-Path -LiteralPath $Source).Path
$dest=[IO.Path]::GetFullPath($Destination)
$private=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot 'local-results'))+[IO.Path]::DirectorySeparatorChar
if(-not $dest.StartsWith($private,[StringComparison]::OrdinalIgnoreCase)){throw 'Must keep snapshot inside ignored private directory'}
if(Test-Path -LiteralPath $dest){throw 'Snapshot already exists; refuse overwrite'}
New-Item -ItemType Directory -Force (Split-Path -Parent $dest) | Out-Null
function Assert-NoJournal { foreach($s in @('-wal','-shm','-journal')){ if(Test-Path -LiteralPath ($src+$s)){throw 'Source journal present'} } }
Assert-NoJournal
$f=[IO.File]::Open($src,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
try {
    Assert-NoJournal
    $initial=Get-Item -LiteralPath $src
    $d=[IO.File]::Open($dest,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try {$f.CopyTo($d);$d.Flush($true)} finally {$d.Dispose()}
    $f.Position=0
    $sha=[Security.Cryptography.SHA256]::Create()
    try {$h=[Convert]::ToHexString($sha.ComputeHash($f)).ToLowerInvariant()} finally {$sha.Dispose()}
    $dh=(Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant()
    Assert-NoJournal
    $final=Get-Item -LiteralPath $src
    if($h -ne $dh -or $initial.Length -ne $final.Length -or $initial.LastWriteTimeUtc -ne $final.LastWriteTimeUtc){throw 'Snapshot mismatch'}
    $manifest=[ordered]@{bytes=$initial.Length;sha256=$h;source_hash_equals_snapshot=$true;source_mtime_utc=$initial.LastWriteTimeUtc.ToString('o');snapshot_capture_utc=[DateTime]::UtcNow.ToString('o');source_no_journal=$true;windows_share_read_lock=$true}
    $manifest | ConvertTo-Json | Set-Content -Encoding utf8 (Join-Path (Split-Path -Parent $dest) 'snapshot-manifest.json')
    $manifest | ConvertTo-Json
} finally {$f.Dispose()}
