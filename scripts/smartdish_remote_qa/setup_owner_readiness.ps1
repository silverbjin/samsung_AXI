# RQ-01 read-only preflight; no robot, service, clock, task or policy changes.
[CmdletBinding()]
param([switch]$SelfTest)
$ErrorActionPreference = 'Stop'
$ExpectedHost = 'DESKTOP-EDHHFAG'
function Test-Target([string]$Name) {
    return [string]::Equals($Name,$ExpectedHost,[StringComparison]::OrdinalIgnoreCase)
}
function Get-FixedProbes {
    $prefix = '-d Ubuntu-24.04 --exec '
    return @(
        @{name='wsl_version'; arguments='--version'},
        @{name='wsl_inventory'; arguments='--list --verbose'},
        @{name='linux_kernel'; arguments=$prefix+'/usr/bin/uname -r'},
        @{name='linux_uid'; arguments=$prefix+'/usr/bin/id -u'},
        @{name='linux_release'; arguments=$prefix+'/usr/bin/cat /etc/os-release'},
        @{name='linux_cpu'; arguments=$prefix+'/usr/bin/nproc'},
        @{name='linux_memory'; arguments=$prefix+'/usr/bin/free -b'},
        @{name='linux_disk'; arguments=$prefix+'/usr/bin/df -Pk /home'},
        @{name='ros_packages'; arguments=$prefix+'/usr/bin/dpkg-query -W ros-jazzy-ros-gz-sim ros-jazzy-nav2-bringup ros-jazzy-gz-sim-vendor ros-jazzy-gz-tools-vendor'},
        @{name='gazebo_version'; arguments='-d Ubuntu-24.04 --exec /bin/bash --noprofile --norc -c "source /opt/ros/jazzy/setup.bash && command -v gz && gz sim --versions"'},
        @{name='gpu_inventory'; arguments=$prefix+'/usr/lib/wsl/lib/nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader'},
        @{name='renderer'; arguments=$prefix+'/usr/bin/glxinfo -B'},
        @{name='renderer_d3d12'; arguments=$prefix+'/usr/bin/env -u LIBGL_ALWAYS_SOFTWARE -u LIBGL_ALWAYS_INDIRECT -u MESA_LOADER_DRIVER_OVERRIDE GALLIUM_DRIVER=d3d12 MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA /usr/bin/glxinfo -B'},
        @{name='cpu_pressure'; arguments=$prefix+'/usr/bin/cat /proc/pressure/cpu'},
        @{name='io_pressure'; arguments=$prefix+'/usr/bin/cat /proc/pressure/io'}
    )
}
function Invoke-FixedProbe($Probe) {
    $p = [Diagnostics.Process]::new()
    $p.StartInfo.FileName = Join-Path $env:SystemRoot 'System32\wsl.exe'
    $p.StartInfo.Arguments = $Probe.arguments
    $p.StartInfo.UseShellExecute = $false
    $p.StartInfo.RedirectStandardOutput = $true
    $p.StartInfo.RedirectStandardError = $true
    $p.StartInfo.CreateNoWindow = $true
    $timer = [Diagnostics.Stopwatch]::StartNew()
    try {
        if (-not $p.Start()) { throw 'PROCESS_START_FAILED' }
        $stdout = $p.StandardOutput.ReadToEndAsync()
        $stderr = $p.StandardError.ReadToEndAsync()
        if (-not $p.WaitForExit(15000)) {
            try { $p.Kill() } catch {}
            return [ordered]@{name=$Probe.name;status='UNKNOWN_TIMEOUT';exit_code=$null;wall_ms=$timer.ElapsedMilliseconds;stdout='';stderr=''}
        }
        $o = $stdout.GetAwaiter().GetResult().Replace([string][char]0,'').Trim()
        $e = $stderr.GetAwaiter().GetResult().Replace([string][char]0,'').Trim()
        if ($o.Length -gt 8192 -or $e.Length -gt 8192) {
            return [ordered]@{name=$Probe.name;status='UNKNOWN_OUTPUT_LIMIT';exit_code=$p.ExitCode;wall_ms=$timer.ElapsedMilliseconds;stdout='';stderr=''}
        }
        return [ordered]@{name=$Probe.name;status=$(if($p.ExitCode -eq 0){'MEASURED'}else{'UNKNOWN_COMMAND_FAILED'});exit_code=$p.ExitCode;wall_ms=$timer.ElapsedMilliseconds;stdout=$o;stderr=$e}
    } catch {
        return [ordered]@{name=$Probe.name;status='UNKNOWN_ERROR';exit_code=$null;wall_ms=$timer.ElapsedMilliseconds;stdout='';stderr=$_.Exception.GetType().Name}
    } finally { $p.Dispose() }
}
function Get-Verdict($Rows) {
    $map = @{}
    foreach($row in $Rows) { $map[$row.name] = $row }
    $reasons = @()
    foreach($key in @('linux_kernel','linux_uid','linux_release','ros_packages','gazebo_version','renderer_d3d12','gpu_inventory','linux_disk')) {
        if (-not $map.ContainsKey($key) -or $map[$key].status -ne 'MEASURED') { $reasons += "UNKNOWN_$key" }
    }
    if ($map.ContainsKey('linux_kernel') -and $map.linux_kernel.stdout -notmatch 'microsoft.*wsl2') { $reasons += 'WSL2_UNPROVEN' }
    if ($map.ContainsKey('linux_uid') -and $map.linux_uid.stdout -notmatch '^[1-9][0-9]*$') { $reasons += 'NONROOT_UNPROVEN' }
    if ($map.ContainsKey('linux_release') -and ($map.linux_release.stdout -notmatch '(?m)^ID=ubuntu\s*$' -or $map.linux_release.stdout -notmatch '(?m)^VERSION_ID="?24\.04"?\s*$')) { $reasons += 'UBUNTU_2404_UNPROVEN' }
    if ($map.ContainsKey('renderer_d3d12') -and ($map.renderer_d3d12.stdout -notmatch '(?im)^\s*Accelerated:\s*yes' -or $map.renderer_d3d12.stdout -match '(?i)llvmpipe|softpipe|swrast|software rasterizer' -or $map.renderer_d3d12.stdout -notmatch '(?i)RTX\s*3060')) { $reasons += 'RENDERER_TARGET_UNPROVEN' }
    if ($map.ContainsKey('gazebo_version') -and $map.gazebo_version.stdout -notmatch '(?m)^8\.\d+\.\d+\s* -and $map.gpu_inventory.stdout -notmatch '(?i)RTX\s*3060') { $reasons += 'GPU_TARGET_UNPROVEN' }
    return [ordered]@{status=$(if($reasons.Count -eq 0){'READINESS_MEASURED_REVIEW_REQUIRED'}else{'READINESS_HOLD'});reasons=$reasons}
}
if ($SelfTest) {
    if (-not (Test-Target 'desktop-edhhfag') -or (Test-Target 'DESKTOP-4B51LPI')) { throw 'HOST_GUARD_TEST' }
    $probes = @(Get-FixedProbes)
    if ($probes.Count -ne 15 -or @($probes.name | Sort-Object -Unique).Count -ne 15) { throw 'PROBE_COUNT_TEST' }
    foreach($p in $probes) {
        if ($p.name -eq 'gazebo_version') {
            if ($p.arguments -cne '-d Ubuntu-24.04 --exec /bin/bash --noprofile --norc -c "source /opt/ros/jazzy/setup.bash && command -v gz && gz sim --versions"') { throw 'FIXED_GZ_PROBE_TEST' }
            continue
        }
        if ($p.arguments -match '[;&|<>]' -or $p.arguments -match '(?i)\b(sudo|root|shutdown|terminate|kill|systemctl|powershell|bash)\b') { throw 'PROBE_BOUNDARY_TEST' }
    }
    $v = Get-Verdict @()
    if ($v.status -ne 'READINESS_HOLD' -or $v.reasons.Count -ne 8) { throw 'MISSING_EVIDENCE_TEST' }
    $rows = @(
        @{name='linux_kernel';status='MEASURED';stdout='6.6.87.2-microsoft-standard-WSL2'},
        @{name='linux_uid';status='MEASURED';stdout='1000'},
        @{name='linux_release';status='MEASURED';stdout=('ID=ubuntu'+[Environment]::NewLine+'VERSION_ID="24.04"')},
        @{name='ros_packages';status='MEASURED';stdout='fixture'},
        @{name='renderer_d3d12';status='MEASURED';stdout=('Accelerated: yes'+[Environment]::NewLine+'OpenGL renderer string: D3D12 (NVIDIA GeForce RTX 3060)')},
        @{name='gpu_inventory';status='MEASURED';stdout='NVIDIA GeForce RTX 3060'},
        @{name='linux_disk';status='MEASURED';stdout='fixture'},
        @{name='gazebo_version';status='MEASURED';stdout='8.15.0'}
    )
    if ((Get-Verdict $rows).status -ne 'READINESS_MEASURED_REVIEW_REQUIRED') { throw 'NOMINAL_TEST' }
    $rows[1].stdout='0'
    if ((Get-Verdict $rows).status -ne 'READINESS_HOLD') { throw 'ROOT_TEST' }
    $rows[1].stdout='1000'; $rows[4].stdout='Accelerated: yes llvmpipe'
    if ((Get-Verdict $rows).status -ne 'READINESS_HOLD') { throw 'SOFTWARE_RENDERER_TEST' }
    $rows[4].stdout='Accelerated: yes RTX 3060'; $rows[7].stdout='9.0.0'
    if ((Get-Verdict $rows).status -ne 'READINESS_HOLD') { throw 'WRONG_GAZEBO_MAJOR_TEST' }
    Write-Output 'SMARTDISH_RQ01_SELFTEST_PASS'
    exit 0
}
if (-not (Test-Target $env:COMPUTERNAME)) { throw "SMARTDISH_RQ01_WRONG_HOST expected=$ExpectedHost actual=$env:COMPUTERNAME" }
$rows = @()
foreach($p in (Get-FixedProbes)) {
    $rows += Invoke-FixedProbe $p
    if ($p.name -eq 'wsl_inventory' -and ($rows[-1].status -ne 'MEASURED' -or $rows[-1].stdout -notmatch 'Ubuntu-24\.04')) { break }
}
$v = Get-Verdict $rows
$root = Join-Path $env:LOCALAPPDATA 'SentinelX\workspace\SmartDishRemoteQA'
New-Item -ItemType Directory -Force -Path $root | Out-Null
$run = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ') + '-' + [Guid]::NewGuid().ToString('N')
$receipt = [ordered]@{
    schema=2;renderer_scope='DEFAULT_RECORDED_D3D12_PROCESS_LOCAL_ONLY';scope='SMARTDISH_RQ01_READINESS_ONLY';run_id=$run;host=$env:COMPUTERNAME;distro='Ubuntu-24.04';
    script_sha256=(Get-FileHash -Algorithm SHA256 -LiteralPath $PSCommandPath).Hash.ToLowerInvariant();
    captured_utc=[DateTime]::UtcNow.ToString('o');result=$v.status;reasons=$v.reasons;
    motion_authorization='NONE';acceptance=$false;configuration_changed=$false;probes=$rows
}
$file = Join-Path $root ($run+'.json')
$json = $receipt | ConvertTo-Json -Depth 8
[IO.File]::WriteAllText($file,$json,[Text.UTF8Encoding]::new($false))
Write-Output ('SMARTDISH_RQ01_RECEIPT='+$file)
Write-Output ('SMARTDISH_RQ01_SHA256='+(Get-FileHash -Algorithm SHA256 -LiteralPath $file).Hash.ToLowerInvariant())
Write-Output ('SMARTDISH_RQ01_RESULT='+$v.status)
Write-Output $json
if ($v.status -eq 'READINESS_HOLD') { exit 3 }
) { $reasons += 'HARMONIC_UNPROVEN' }
    if ($map.ContainsKey('gpu_inventory') -and $map.gpu_inventory.stdout -notmatch '(?i)RTX\s*3060') { $reasons += 'GPU_TARGET_UNPROVEN' }
    return [ordered]@{status=$(if($reasons.Count -eq 0){'READINESS_MEASURED_REVIEW_REQUIRED'}else{'READINESS_HOLD'});reasons=$reasons}
}
if ($SelfTest) {
    if (-not (Test-Target 'desktop-edhhfag') -or (Test-Target 'DESKTOP-4B51LPI')) { throw 'HOST_GUARD_TEST' }
    $probes = @(Get-FixedProbes)
    if ($probes.Count -ne 15 -or @($probes.name | Sort-Object -Unique).Count -ne 15) { throw 'PROBE_COUNT_TEST' }
    foreach($p in $probes) {
        if ($p.arguments -match '[;&|<>]' -or $p.arguments -match '(?i)\b(sudo|root|shutdown|terminate|kill|systemctl|powershell|bash)\b') { throw 'PROBE_BOUNDARY_TEST' }
    }
    $v = Get-Verdict @()
    if ($v.status -ne 'READINESS_HOLD' -or $v.reasons.Count -ne 7) { throw 'MISSING_EVIDENCE_TEST' }
    $rows = @(
        @{name='linux_kernel';status='MEASURED';stdout='6.6.87.2-microsoft-standard-WSL2'},
        @{name='linux_uid';status='MEASURED';stdout='1000'},
        @{name='linux_release';status='MEASURED';stdout=('ID=ubuntu'+[Environment]::NewLine+'VERSION_ID="24.04"')},
        @{name='ros_packages';status='MEASURED';stdout='fixture'},
        @{name='renderer';status='MEASURED';stdout=('Accelerated: yes'+[Environment]::NewLine+'OpenGL renderer string: D3D12 (NVIDIA GeForce RTX 3060)')},
        @{name='gpu_inventory';status='MEASURED';stdout='NVIDIA GeForce RTX 3060'},
        @{name='linux_disk';status='MEASURED';stdout='fixture'}
    )
    if ((Get-Verdict $rows).status -ne 'READINESS_MEASURED_REVIEW_REQUIRED') { throw 'NOMINAL_TEST' }
    $rows[1].stdout='0'
    if ((Get-Verdict $rows).status -ne 'READINESS_HOLD') { throw 'ROOT_TEST' }
    $rows[1].stdout='1000'; $rows[4].stdout='Accelerated: yes llvmpipe'
    if ((Get-Verdict $rows).status -ne 'READINESS_HOLD') { throw 'SOFTWARE_RENDERER_TEST' }
    Write-Output 'SMARTDISH_RQ01_SELFTEST_PASS'
    exit 0
}
if (-not (Test-Target $env:COMPUTERNAME)) { throw "SMARTDISH_RQ01_WRONG_HOST expected=$ExpectedHost actual=$env:COMPUTERNAME" }
$rows = @()
foreach($p in (Get-FixedProbes)) {
    $rows += Invoke-FixedProbe $p
    if ($p.name -eq 'wsl_inventory' -and ($rows[-1].status -ne 'MEASURED' -or $rows[-1].stdout -notmatch 'Ubuntu-24\.04')) { break }
}
$v = Get-Verdict $rows
$root = Join-Path $env:LOCALAPPDATA 'SentinelX\workspace\SmartDishRemoteQA'
New-Item -ItemType Directory -Force -Path $root | Out-Null
$run = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ') + '-' + [Guid]::NewGuid().ToString('N')
$receipt = [ordered]@{
    schema=1;scope='SMARTDISH_RQ01_READINESS_ONLY';run_id=$run;host=$env:COMPUTERNAME;distro='Ubuntu-24.04';
    script_sha256=(Get-FileHash -Algorithm SHA256 -LiteralPath $PSCommandPath).Hash.ToLowerInvariant();
    captured_utc=[DateTime]::UtcNow.ToString('o');result=$v.status;reasons=$v.reasons;
    motion_authorization='NONE';acceptance=$false;configuration_changed=$false;probes=$rows
}
$file = Join-Path $root ($run+'.json')
$json = $receipt | ConvertTo-Json -Depth 8
[IO.File]::WriteAllText($file,$json,[Text.UTF8Encoding]::new($false))
Write-Output ('SMARTDISH_RQ01_RECEIPT='+$file)
Write-Output ('SMARTDISH_RQ01_SHA256='+(Get-FileHash -Algorithm SHA256 -LiteralPath $file).Hash.ToLowerInvariant())
Write-Output ('SMARTDISH_RQ01_RESULT='+$v.status)
Write-Output $json
if ($v.status -eq 'READINESS_HOLD') { exit 3 }
