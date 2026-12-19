$ErrorActionPreference='Stop'
$sdk = if ($env:ANDROID_HOME) { $env:ANDROID_HOME } else { "D:\Tools\android-sdk" }
$b=Join-Path $sdk "build-tools\36.0.0"
$j=Join-Path $sdk "platforms\android-36\android.jar"
if(!(Test-Path zxing.jar)){Invoke-WebRequest 'https://repo.maven.apache.org/maven2/com/google/zxing/core/3.5.3/core-3.5.3.jar' -OutFile zxing.jar}
if((Get-FileHash zxing.jar).Hash -ne '8D8064C1636FDAEF7189DD9055C7D59950A8940A12F2293956446EC3C109FD82'){throw "ZXing checksum mismatch"}
New-Item -ItemType Directory classes,dex -Force | Out-Null
& "$b\aapt2.exe" compile --dir res -o resources.zip
& "$b\aapt2.exe" link resources.zip --java classes -I $j --manifest AndroidManifest.xml --version-code 5 --version-name 1.0.1 -o unsigned.apk
javac -encoding UTF-8 --release 8 -classpath "$j;zxing.jar" -d classes Main.java Scan.java classes\studio\cleartake\mic\R.java
if($LASTEXITCODE){throw "javac"}
jar cf app.jar -C classes .
& "$b\d8.bat" --lib $j --min-api 29 --output dex app.jar zxing.jar
if($LASTEXITCODE){throw "dex"}
jar uf unsigned.apk -C dex classes.dex LICENSE ZXing-LICENSE.txt
if($LASTEXITCODE){throw "APK packaging"}
& "$b\zipalign.exe" -f 4 unsigned.apk aligned.apk
New-Item -ItemType Directory -Force "$env:USERPROFILE\.android" | Out-Null
$ks="$env:USERPROFILE\.android\cleartake.p12"
$env:CT_PASS=[Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
if(!(Test-Path $ks)){
 $env:CT_PASS | ConvertTo-SecureString -AsPlainText -Force | ConvertFrom-SecureString | Set-Content "$ks.protected"
 keytool -genkeypair -alias mic -keystore $ks -storepass:env CT_PASS -keyalg RSA -keysize 3072 -validity 16000 -dname "CN=MicUplink Personal"
}else{$env:CT_PASS=Get-Content "$ks.protected" | ConvertTo-SecureString | ConvertFrom-SecureString -AsPlainText}
& "$b\apksigner.bat" sign --ks $ks --ks-pass env:CT_PASS --out MicUplink.apk aligned.apk
& "$b\apksigner.bat" verify MicUplink.apk
if($LASTEXITCODE){throw "sign"}




