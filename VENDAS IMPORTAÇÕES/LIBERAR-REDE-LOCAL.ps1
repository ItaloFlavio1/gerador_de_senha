# Execute como administrador para permitir a loja na rede local atual.
$ErrorActionPreference = 'Stop'
$ruleName = 'IMPORTS-CM-HTTP-LAN'
$rule = Get-NetFirewallRule -Name $ruleName -ErrorAction SilentlyContinue
if ($rule) {
    Remove-NetFirewallRule -Name $ruleName
}
New-NetFirewallRule -Name $ruleName -DisplayName 'IMPORTS CM - Loja na rede local' `
    -Direction Inbound -Action Allow -Enabled True -Profile Any `
    -Protocol TCP -LocalPort 80 -RemoteAddress '192.168.1.0/24' `
    -InterfaceAlias 'Wi-Fi' | Out-Null
Write-Output 'Acesso local liberado: http://192.168.1.73'
