$ErrorActionPreference='Stop'
$voice=New-Object -ComObject SAPI.SpVoice
$token=New-Object -ComObject SAPI.SpObjectToken
$token.SetId('HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices\Tokens\MSTTS_V110_zhCN_KangkangM')
$voice.Voice=$token
$voice.Rate=-3
$voice.Volume=100
$out=[IO.Path]::GetFullPath([IO.Path]::Combine((Get-Location).Path,'..','room-local'))
$lines=@(
  '你好。……我是你的室友，灭霸。',
  '今天的微积分，复习得怎么样了？',
  '要不要休息一下？……宇宙可以等一等。',
  '有什么难题吗？……说来听听。'
)
$i=0
foreach($line in $lines){
  $file=New-Object -ComObject SAPI.SpFileStream
  $file.Open([IO.Path]::Combine($out,"line$i.wav"),3,$false)
  $voice.AudioOutputStream=$file
  $voice.Speak($line,0)
  $file.Close()
  $i++
}
