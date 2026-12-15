# Требует поднятого `docker compose up -d --build`
# и файла README.md в корне проекта.
$ErrorActionPreference = "Stop"

Write-Host "1. Uploading README.md to node 1..."
$upload = curl.exe -s -X PUT http://localhost:8001/files -F "file=@README.md" | ConvertFrom-Json
$cid = $upload.cid
Write-Host "   CID: $cid"

Write-Host "2. Warming replication: GET from node 2..."
curl.exe -s "http://localhost:8002/files/$cid" | Out-Null

Write-Host "3. Stopping ipfs-node-1..."
docker compose stop ipfs-node-1 | Out-Null

Write-Host "4. Downloading from node 2..."
curl.exe -s "http://localhost:8002/files/$cid" -o out.bin

Write-Host "5. Comparing hashes..."
$orig = (Get-FileHash README.md -Algorithm SHA256).Hash
$rep  = (Get-FileHash out.bin  -Algorithm SHA256).Hash
if ($orig -ne $rep) {
    Write-Host "FAIL: hashes differ"
    Write-Host "  orig: $orig"
    Write-Host "  rep : $rep"
    exit 1
}
Write-Host "PASS: file replicated successfully (node 1 was stopped)"

Write-Host "6. Bringing node 1 back..."
docker compose start ipfs-node-1 | Out-Null