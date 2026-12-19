# With no -Install, only validate the returned Microsoft package.
[CmdletBinding()]
param([string]$DriverPath="$PSScriptRoot\package",[switch]$Install)
$ErrorActionPreference='Stop'
$DriverPath=(Resolve-Path -LiteralPath $DriverPath).Path
$cat=Join-Path $DriverPath 'MicUplink.cat'
$inf=Join-Path $DriverPath 'MicUplink.inf'
$sys=Join-Path $DriverPath 'MicUplink.sys'
$signTool='C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64\signtool.exe'
$devcon="$PSScriptRoot\wdk\c\tools\10.0.26100.0\x64\devcon.exe"
$identity=Get-AuthenticodeSignature -LiteralPath $cat
if($identity.Status -ne 'Valid' -or $identity.SignerCertificate.Subject -notmatch 'O=Microsoft Corporation(,|$)'){
    throw "No trusted Microsoft driver signature on this catalog. Nothing was installed."
}
foreach($file in $inf,$sys){
    & $signTool verify /kp /c $cat $file
    if($LASTEXITCODE -ne 0){throw "Kernel signature verification failed for $file"}
}
if((Get-Content -Raw -LiteralPath $inf) -notmatch '(?im)^\s*%MicUplink_SA.DeviceDesc%\s*=\s*MicUplink_SA,\s*ROOT\\MicUplink\s*$'){
    throw 'Unexpected device ID.'
}
if(!$Install){Write-Output 'Signed package verified. No device changes.';return}
if(![Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){
    throw 'Installation needs an administrator console.'
}
$tool=Get-AuthenticodeSignature -LiteralPath $devcon
if($tool.Status -ne 'Valid' -or $tool.SignerCertificate.Subject -notmatch 'O=Microsoft Corporation(,|$)'){throw 'DevCon signature check failed.'}
$hwid='ROOT\MicUplink'
$devices=@(Get-CimInstance Win32_PnPEntity | Where-Object {$_.HardwareID -contains $hwid})
if($devices.Count -gt 1){throw 'Multiple MicUplink devices. Review in Device Manager.'}
$action=if($devices.Count){'update'}else{'install'}
& $devcon $action $inf $hwid
if($LASTEXITCODE -eq 1){Write-Warning 'Windows requested a reboot.';return}
if($LASTEXITCODE -ne 0){throw "DevCon failed with code $LASTEXITCODE"}
Get-PnpDevice -Class AudioEndpoint -PresentOnly | Where-Object FriendlyName -Match 'MicUplink'
