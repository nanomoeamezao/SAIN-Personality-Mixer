param(
    [string]$SptRoot = $env:SptRoot,
    [string]$SainDirectory = '',
    [switch]$SkipBuild
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
if (-not $SkipBuild) {
    if (-not $SptRoot) { throw 'Supply -SptRoot or set the SptRoot environment variable.' }
    if (-not $SainDirectory) { $SainDirectory = Join-Path $SptRoot 'BepInEx\plugins\SAIN' }
    & dotnet build (Join-Path $root 'SAINPersonalityMixer.csproj') -c Release --nologo "-p:SptRoot=$SptRoot" "-p:SainDirectory=$SainDirectory"
    if ($LASTEXITCODE -ne 0) { throw 'Release build failed.' }
}
$dll = Join-Path $root 'bin\Release\net10.0\SAINPersonalityMixer.dll'
$version = [System.Diagnostics.FileVersionInfo]::GetVersionInfo($dll).ProductVersion.Split('+')[0]
if ($version -ne '1.0.0') { throw "Unexpected release version: $version" }
$dist = Join-Path $root 'dist'
New-Item -ItemType Directory -Path $dist -Force | Out-Null
$path = Join-Path $dist "SAIN-Personality-Mixer-$version-SPT5-48982.zip"
$stream = [System.IO.File]::Open($path, [System.IO.FileMode]::Create)
$zip = [System.IO.Compression.ZipArchive]::new($stream, [System.IO.Compression.ZipArchiveMode]::Create)
try {
    $files = [ordered]@{
        'BepInEx/plugins/SAINPersonalityMixer/SAINPersonalityMixer.dll' = $dll
    }
    foreach ($name in 'README.md','CHANGELOG.md','LICENSE','DEVELOPMENT.md','SPT5.md') {
        $files["BepInEx/plugins/SAINPersonalityMixer/$name"] = Join-Path $root $name
    }
    foreach ($entry in $files.GetEnumerator()) {
        [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $entry.Value, $entry.Key, [System.IO.Compression.CompressionLevel]::Optimal) | Out-Null
    }
} finally { $zip.Dispose(); $stream.Dispose() }
$verify = [System.IO.Compression.ZipFile]::OpenRead($path)
try {
    $expected = @($files.Keys | Sort-Object)
    $actual = @($verify.Entries.FullName | Sort-Object)
    if (Compare-Object $expected $actual) { throw 'Unexpected archive contents.' }
    $dllEntry = $verify.GetEntry('BepInEx/plugins/SAINPersonalityMixer/SAINPersonalityMixer.dll')
    $entryStream = $dllEntry.Open()
    try {
        $sha = [System.Security.Cryptography.SHA256]::Create()
        try { $zipDllHash = [Convert]::ToHexString($sha.ComputeHash($entryStream)) }
        finally { $sha.Dispose() }
    } finally { $entryStream.Dispose() }
    $dllHash = (Get-FileHash -LiteralPath $dll -Algorithm SHA256).Hash
    if ($dllHash -ne $zipDllHash) { throw 'Packaged DLL hash mismatch.' }
} finally { $verify.Dispose() }
$manifest = [ordered]@{
    version = $version
    spt = '5.0.0'
    eft = 48982
    sain = '4.5.1'
    createdUtc = [DateTime]::UtcNow.ToString('o')
    package = [IO.Path]::GetFileName($path)
    packageSha256 = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
    dllSha256 = $dllHash
    dependenciesBundled = $false
}
$manifest | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $dist 'manifest.json') -Encoding utf8
$manifest | ConvertTo-Json
