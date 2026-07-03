# fix_config.ps1
Write-Host "Fixing configuration..." -ForegroundColor Yellow

# Update config.py to handle extra fields
$configPath = "app\core\config.py"
if (Test-Path $configPath) {
    # Read current content
    $content = Get-Content $configPath -Raw
    
    # Check if extra = "ignore" is already there
    if ($content -notmatch 'extra = "ignore"') {
        Write-Host "Updating config.py to ignore extra fields..." -ForegroundColor Yellow
        
        # Find the Config class and add extra = "ignore"
        $newContent = $content -replace '(class Config:.*?)(?=\n)', '$1    extra = "ignore"' -replace '(class Config:.*?)', '$1    extra = "ignore"' 
        
        # Write back
        Set-Content -Path $configPath -Value $newContent
        Write-Host "✅ Updated config.py" -ForegroundColor Green
    } else {
        Write-Host "✅ Config.py already has extra = 'ignore'" -ForegroundColor Green
    }
}

# Also remove API_URL and ENVIRONMENT from .env if they exist
$envPath = ".env"
if (Test-Path $envPath) {
    Write-Host "Checking .env file..." -ForegroundColor Yellow
    
    $envContent = Get-Content $envPath
    $filteredContent = $envContent | Where-Object { 
        $_ -notmatch '^API_URL=' -and $_ -notmatch '^ENVIRONMENT='
    }
    Set-Content -Path $envPath -Value $filteredContent
    Write-Host "✅ Removed API_URL and ENVIRONMENT from .env" -ForegroundColor Green
}

Write-Host "✅ Configuration fixed!" -ForegroundColor Green
Write-Host ""
Write-Host "Now run: python run.py" -ForegroundColor Cyan