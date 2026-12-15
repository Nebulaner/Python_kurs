# scripts/demo.ps1
$ErrorActionPreference = "Stop"
$file = "test.stl"
if (-not (Test-Path $file)) { Write-Host "No $file"; exit 1 }

$origHash = (Get-FileHash $file -Algorithm SHA256).Hash
Write-Host "Original SHA256: $origHash"
Write-Host "Size: $((Get-Item $file).Length) bytes"

Write-Host "`n1) Upload to node 1..."
$r = curl.exe -s -X PUT http://localhost:8001/files -F "file=@$file" | ConvertFrom-Json
$cid = $r.cid
Write-Host "CID (manifest): $cid"
Write-Host "size=$($r.size), chunk_size=$($r.chunk_size), chunks=$($r.chunks.Count)"
Write-Host "chunks:"
$r.chunks | ForEach-Object { Write-Host "  $_" }

Write-Host "`n2) Manifest from node 1..."
curl.exe -s "http://localhost:8001/manifests/$cid"
Write-Host "`n`n3) First block from node 1..."
curl.exe -s "http://localhost:8001/blocks/$($r.chunks[0])" -o block0.bin
Write-Host "block0 size: $((Get-Item block0.bin).Length) bytes"

Write-Host "`n4) Download from node 1..."
curl.exe -s "http://localhost:8001/files/$cid" -o from1.stl
$h1 = (Get-FileHash from1.stl -Algorithm SHA256).Hash
Write-Host "node1 SHA256: $h1"
Write-Host "match original: $($h1 -eq $origHash)"

Write-Host "`n5) Download from node 2 (triggers HTTP replication)..."
curl.exe -s "http://localhost:8002/files/$cid" -o from2.stl
$h2 = (Get-FileHash from2.stl -Algorithm SHA256).Hash
Write-Host "node2 SHA256: $h2"
Write-Host "match original: $($h2 -eq $origHash)"

Write-Host "`n6) Stop node 1..."
docker compose stop ipfs-node-1 | Out-Null

Write-Host "7) Download from node 2 while node 1 is stopped..."
curl.exe -s "http://localhost:8002/files/$cid" -o from2_after_stop.stl
$h3 = (Get-FileHash from2_after_stop.stl -Algorithm SHA256).Hash
Write-Host "node2 (node1 stopped) SHA256: $h3"
Write-Host "match original: $($h3 -eq $origHash)"

Write-Host "`n8) Start node 1 back..."
docker compose start ipfs-node-1 | Out-Null

if ($h1 -eq $origHash -and $h2 -eq $origHash -and $h3 -eq $origHash) {
    Write-Host "`nPASS: file replicated and served without node 1"
    exit 0
} else {
    Write-Host "`nFAIL: hash mismatch"
    exit 1
}