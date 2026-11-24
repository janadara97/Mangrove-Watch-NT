# Copies new drone files from the Windows share into the pipeline's raw folder.
# Checks each file, records a SHA-256 checksum and writes a log.
# Run: powershell -ExecutionPolicy Bypass -File Sync-DroneUploads.ps1

# 1. Folders
$Inbox    = "C:\DroneUploads"
$Done     = "C:\DroneUploads\done"
$Rejected = "C:\DroneUploads\rejected"
$Target   = "\\Mac\Home\mangrove-data\raw\drone"
$LogFile  = "\\Mac\Home\mangrove-data\logs\drone_sync.log"
$Manifest = "$Target\checksums.csv"

# 2. Rules for a valid file
$AllowedTypes = @(".jpg", ".jpeg", ".tif", ".tiff")
$MaxSizeMB = 500

# 3. Writes one line to the screen and to the log file
function Write-Log($Message) {
    $Line = "$(Get-Date -Format 's') $Message"
    Write-Host $Line
    Add-Content -Path $LogFile -Value $Line
}

# 4. Make sure the folders exist
New-Item -ItemType Directory -Force -Path $Done, $Rejected, $Target | Out-Null

Write-Log "Sync started"

# 5. Every file waiting in the inbox (not in the subfolders)
$Files = Get-ChildItem -Path $Inbox -File

foreach ($File in $Files) {

    $Type = $File.Extension.ToLower()
    $SizeMB = $File.Length / 1MB
    $Copy = Join-Path $Target $File.Name

    # 5a. Wrong file type
    if ($AllowedTypes -notcontains $Type) {
        Write-Log "REJECTED $($File.Name): type $Type not allowed"
        Move-Item -Path $File.FullName -Destination $Rejected -Force
        continue
    }

    # 5b. Empty or too big
    if ($File.Length -eq 0 -or $SizeMB -gt $MaxSizeMB) {
        Write-Log "REJECTED $($File.Name): size $([math]::Round($SizeMB, 1)) MB"
        Move-Item -Path $File.FullName -Destination $Rejected -Force
        continue
    }

    # 5c. Same name already in raw (raw files are never overwritten)
    if (Test-Path $Copy) {
        Write-Log "REJECTED $($File.Name): already in raw"
        Move-Item -Path $File.FullName -Destination $Rejected -Force
        continue
    }

    # 5d. Checksum, copy, then check the copy has the same checksum
    $Hash = (Get-FileHash -Path $File.FullName -Algorithm SHA256).Hash.ToLower()
    Copy-Item -Path $File.FullName -Destination $Copy
    $CopyHash = (Get-FileHash -Path $Copy -Algorithm SHA256).Hash.ToLower()

    if ($CopyHash -ne $Hash) {
        Write-Log "ERROR $($File.Name): checksum changed during copy"
        continue
    }

    # 5e. Record the file in checksums.csv
    $Record = [PSCustomObject]@{
        file       = $File.Name
        sha256     = $Hash
        size_bytes = $File.Length
        source     = "drone-uploads share"
        copied_at  = Get-Date -Format 's'
    }
    $Record | Export-Csv -Path $Manifest -Append -NoTypeInformation

    # 5f. Move the original to done, so it is not copied again
    Move-Item -Path $File.FullName -Destination $Done -Force
    Write-Log "COPIED $($File.Name) sha256=$Hash"
}

Write-Log "Sync finished: $($Files.Count) file(s) checked"
