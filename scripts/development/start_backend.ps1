# Start local FastAPI backend server (honors forwarded headers only from loopback proxies)
Set-Location (Join-Path $PSScriptRoot "..\..\backend")
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload --proxy-headers --forwarded-allow-ips="127.0.0.1"
