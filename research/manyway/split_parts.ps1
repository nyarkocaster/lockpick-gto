# Copies the harvest text files into pieces under 300 MB in the "parts" folder, so they can be fetched.
# Reads only; the harvest keeps running. Workers 0-3 are copied from where the last fetch ended.
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$out = Join-Path $dir 'parts'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$offs = @(329087300, 317834111, 320115368, 308072315, 0, 0, 0, 0)
$max = 300MB
$buf = New-Object byte[] (4MB)
$report = @()
for ($k = 0; $k -lt 8; $k++) {
  $src = Join-Path $dir ("harvest_w{0}.txt" -f $k)
  $fs = New-Object System.IO.FileStream($src, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
  $end = $fs.Length
  [void]$fs.Seek($offs[$k], [System.IO.SeekOrigin]::Begin)
  $pos = $offs[$k]; $i = 0
  while ($pos -lt $end) {
    $name = Join-Path $out ("w{0}_p{1}.bin" -f $k, $i)
    $o = [System.IO.File]::Create($name)
    $w = 0
    while ($w -lt $max -and $pos -lt $end) {
      $want = [Math]::Min($buf.Length, [Math]::Min($max - $w, $end - $pos))
      $n = $fs.Read($buf, 0, [int]$want)
      if ($n -le 0) { break }
      $o.Write($buf, 0, $n); $w += $n; $pos += $n
    }
    $o.Close(); $i++
  }
  $fs.Close()
  $report += ("w{0} from {1} to {2} parts {3}" -f $k, $offs[$k], $end, $i)
}
$report | Set-Content (Join-Path $out 'done.txt')
