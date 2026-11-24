# Registers the two nightly Mangrove Watch tasks in Windows Task Scheduler.
# Run once in PowerShell as Administrator:
#   powershell -ExecutionPolicy Bypass -File \\Mac\Home\Projects\Mangrove-Watch-NT\windows\Register-NightlyTasks.ps1

$SyncScript = "\\Mac\Home\Projects\Mangrove-Watch-NT\windows\Sync-DroneUploads.ps1"
$WorkerDir  = "C:\MangroveWorker"
$WorkerLog  = "\\Mac\Home\mangrove-data\logs\worker.log"

# If the VM was asleep at the set time, run the task as soon as it wakes
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable

# 1. Drone sync: every night at 1 am
$SyncAction = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-ExecutionPolicy Bypass -File $SyncScript"
$SyncTrigger = New-ScheduledTaskTrigger -Daily -At "1:00 AM"

Register-ScheduledTask -TaskPath "\MangroveWatch\" -TaskName "DroneSync" `
    -Action $SyncAction -Trigger $SyncTrigger -Settings $Settings -Force

# 2. Reporting worker: every night at 2 am, output added to worker.log
#    (the worker finds its .env in C:\MangroveWorker, its working folder)
$WorkerAction = New-ScheduledTaskAction -Execute "cmd.exe" `
    -Argument "/c MangroveWorker.exe >> $WorkerLog 2>&1" `
    -WorkingDirectory $WorkerDir
$WorkerTrigger = New-ScheduledTaskTrigger -Daily -At "2:00 AM"

Register-ScheduledTask -TaskPath "\MangroveWatch\" -TaskName "ReportingWorker" `
    -Action $WorkerAction -Trigger $WorkerTrigger -Settings $Settings -Force
