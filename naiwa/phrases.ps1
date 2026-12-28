$ErrorActionPreference = 'Stop'
$out = Join-Path $PSScriptRoot '..\..\Dorm-v2\MIORA\web\assets\dorm3d'
$voice = New-Object -ComObject SAPI.SpVoice
$token = $voice.GetVoices() | Where-Object { $_.GetDescription() -match 'Huihui' } | Select-Object -First 1
if (!$token) { throw '安装 Windows 中文语音 Huihui，或自行提供 naiwa0.wav 至 naiwa3.wav。' }
$voice.Voice = $token
$voice.Rate = -1
$i = 0
foreach ($line in '你好，我是你的室友，奶娃。','今天的作业写完了吗？','休息一下吧，我的肚子都饿了。','有什么难题吗？说来听听。') {
    $path = Join-Path $out "naiwa$i.wav"
    $i++
    if (Test-Path -LiteralPath $path) { continue }
    $file = New-Object -ComObject SAPI.SpFileStream
    $file.Open($path,3,$false)
    try {
        $voice.AudioOutputStream = $file
        $null = $voice.Speak($line,0)
    } finally { $file.Close() }
}
