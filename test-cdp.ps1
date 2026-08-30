$up=0
try {
  $r=Invoke-WebRequest -Uri 'http://127.0.0.1:9222/json/version' -UseBasicParsing -TimeoutSec 3 -ErrorAction Stop
  $up=1
} catch {}
if($up -eq 1){
  Write-Host '[cdp] Chrome ya activo en 9222'
} else {
  if(Test-Path 'C:\Users\jhonv\.opencode\chrome-perfil\SingletonLock'){
    Remove-Item 'C:\Users\jhonv\.opencode\chrome-perfil\SingletonLock' -Force -ErrorAction SilentlyContinue
  }
  Write-Host '[cdp] Lanzando Chrome en 9222...'
  Start-Process -FilePath 'C:\Program Files\Google\Chrome\Application\chrome.exe' -ArgumentList '--remote-debugging-port=9222','--user-data-dir=C:\Users\jhonv\.opencode\chrome-perfil','--no-first-run','--no-default-browser-check','--remote-allow-origins=*','about:blank'
  for($i=0;$i-lt15;$i++){
    try{
      $rr=Invoke-WebRequest -Uri 'http://127.0.0.1:9222/json/version' -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
      Write-Host '[cdp] Chrome CDP listo en 9222'
      break
    }catch{ Start-Sleep -Seconds 1 }
  }
}
