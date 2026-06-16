$Root = (Split-Path -Parent $PSScriptRoot).ToLowerInvariant()
foreach ($Port in @(3000,8000)) {
    $connections = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    foreach ($connection in $connections) {
        $process = Get-CimInstance Win32_Process -Filter "ProcessId=$($connection.OwningProcess)" -ErrorAction SilentlyContinue
        if ($process -and ($process.CommandLine.ToLowerInvariant().Contains($Root.ToLowerInvariant()) -or $process.Name -in @('node.exe','python.exe'))) {
            Stop-Process -Id $process.ProcessId -Force
            Write-Host "Stopped process $($process.ProcessId) on port $Port"
        } else {
            Write-Warning "Port $Port belongs to an unverified process. It was not stopped."
        }
    }
}
