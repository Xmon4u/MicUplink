$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
Set-Location $PSScriptRoot
$base="$PSScriptRoot\wdk\c"
$v='10.0.26100.0'
$xml="$base\build\$v\universalDDIs\x64"
& .\compile.cmd
& .\test.cmd
& "$base\tools\$v\x64\infverif.exe" /w /v package\MicUplink.inf
& "$base\bin\$v\x64\apivalidator.exe" "-BinaryPath:package\MicUplink.sys" "-SupportedApiXmlFiles:$xml\UniversalDDIs.xml" "-ModuleWhiteListXmlFiles:$xml\ModuleWhitelist.xml"
& "$base\bin\$v\x86\Inf2Cat.exe" /driver:"$PSScriptRoot\package" /os:10_VB_X64,10_CO_X64,10_GE_X64
python validate_host.py
New-Item -ItemType Directory dist -Force | Out-Null
makecab.exe /f MicUplink.ddf
$unpack=New-Item -ItemType Directory -Path ("obj\verify-"+[guid]::NewGuid())
expand.exe -F:* dist\MicUplink-Unsigned.cab $unpack.FullName
foreach($ext in 'inf','sys','cat','pdb'){
  $file="MicUplink.$ext"
  if((Get-FileHash "package\$file").Hash -ne (Get-FileHash "$unpack\MicUplink\$file").Hash){throw "Mismatch: $file"}
}
Write-Output "CAB contents verified. Unsigned development artifact only."
