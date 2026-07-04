$ErrorActionPreference = "Stop"

Set-Location -LiteralPath $PSScriptRoot

Write-Host ""
Write-Host "Enter your Anthropic Claude API key."
Write-Host ""
Write-Host "This key is needed so the program can ask Claude to make and check English practice questions."
Write-Host "It will be saved only in this folder's .env file."
Write-Host "Do not share the .env file with anyone."
Write-Host ""

$secureKey = Read-Host "ANTHROPIC_API_KEY" -AsSecureString
$bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureKey)
try {
    $apiKey = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
}
finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
}

if ([string]::IsNullOrWhiteSpace($apiKey)) {
    Write-Error "API key is required. Please run install_windows.bat again and paste your Anthropic Claude API key."
}

$envText = @"
PROVIDER=anthropic
ANTHROPIC_API_KEY=$apiKey
ANTHROPIC_MODEL=claude-sonnet-4-6
ANTHROPIC_VERSION=2023-06-01
PORT=8787
"@

Set-Content -LiteralPath ".env" -Value $envText -Encoding UTF8

Write-Host ""
Write-Host ".env has been created."
Write-Host "Your API key is not sent anywhere during setup."
Write-Host "Next step: run run_windows.bat."
