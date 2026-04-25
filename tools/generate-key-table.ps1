#requires -Version 5.1

[CmdletBinding()]
param(
    [int]$Seed = 0,
    [int]$Count = 128,
    [ValidateSet('text', 'json', 'csv', 'csharp')]
    [string]$Format = 'text',
    [string]$OutFile
)

$ErrorActionPreference = 'Stop'

if ($Count -le 0) {
    throw "Count must be positive"
}

$rng = [Random]::new($Seed)
$keys = New-Object 'System.Collections.Generic.List[uint32]' $Count
$keys.Add([uint32]0x7FFFFFFF) | Out-Null
for ($i = 1; $i -lt $Count; $i++) {
    $keys.Add([uint32]$rng.Next()) | Out-Null
}

$lines = @()
switch ($Format) {
    'text' {
        $lines += '# Unity IL2CPP encryption research'
        $lines += "# Key table for seed = $Seed (length = $Count)"
        $lines += '# index | hex          | decimal'
        for ($i = 0; $i -lt $Count; $i++) {
            $lines += ('{0,5} | 0x{1:X8} | {2,10}' -f $i, $keys[$i], $keys[$i])
        }
    }
    'json' {
        $entries = @()
        for ($i = 0; $i -lt $Count; $i++) {
            $entries += [pscustomobject]@{
                index   = $i
                hex     = ('0x{0:X8}' -f $keys[$i])
                decimal = [int64]$keys[$i]
            }
        }
        $payload = [pscustomobject]@{
            seed   = $Seed
            length = $Count
            note   = 'index 0 is the static-cctor sentinel 0x7FFFFFFF; indices 1..127 are produced by 127 successive Random.Next() calls on a fresh System.Random(seed) instance.'
            keys   = $entries
        }
        $lines += ($payload | ConvertTo-Json -Depth 4)
    }
    'csv' {
        $lines += 'index,hex,decimal'
        for ($i = 0; $i -lt $Count; $i++) {
            $lines += ('{0},0x{1:X8},{2}' -f $i, $keys[$i], [int64]$keys[$i])
        }
    }
    'csharp' {
        $lines += 'public static readonly uint[] IntXorKey = new uint[]'
        $lines += '{'
        $rowSize = 5
        for ($i = 0; $i -lt $Count; $i += $rowSize) {
            $row = @()
            for ($j = $i; ($j -lt ($i + $rowSize)) -and ($j -lt $Count); $j++) {
                $row += ('0x{0:X8}u' -f $keys[$j])
            }
            $lines += '    ' + ($row -join ', ') + ','
        }
        $lines += '};'
    }
}

if ($OutFile) {
    $lines | Set-Content -Path $OutFile -Encoding UTF8
    Write-Host ("wrote {0} lines to {1}" -f $lines.Count, $OutFile)
} else {
    $lines | ForEach-Object { Write-Output $_ }
}
