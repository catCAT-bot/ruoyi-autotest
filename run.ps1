param(
    [ValidateSet("dev", "test", "prod")]
    [string]$Env = "dev"
)

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

$env:TEST_ENV = $Env

Write-Host "==> ENV: $Env" -ForegroundColor Cyan

uv run pytest --alluredir=allure-results --clean-alluredir -v
$testExit = $LASTEXITCODE

allure generate allure-results -o allure-report --clean
$reportExit = $LASTEXITCODE

# 报告照常生成，但测试失败必须让脚本失败
if ($testExit -ne 0) {
    exit $testExit
}
exit $reportExit