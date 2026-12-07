# PSMCP.psm1 - PowerShell helpers for driving Photoshop over COM (Windows PowerShell 5.1 or 7).
#
#   Import-Module <repo>\photoshop\PSMCP.psm1 -Force
#   Get-PsState                                    # whole layer stack in one call
#   Export-PsView C:\tmp\v.png -Rect 1200,800,1600,1100 -Scale 3   # zoomed check crop
#   $img = Read-PsImage C:\tmp\v.png; $img.ColumnMeans(10, 60, 4)  # fast measuring
#   New-PsOption 'Brick - call 07.12' @('Facade/Bay 1','Facade/Bay 2')
#   Add-PsPatch C:\tmp\patch.png -Left 1234 -Top 456 -Above 'Brick - call 07.12/Bay 1' -Name 'Bay 1 - jamb brick' -Replace
#   Invoke-Psmcp -Body "var d = app.activeDocument; return d.name;"   # anything else, same loader
#
# Every call loads photoshop\psmcp.jsx first (a few ms) and returns a parsed object; a script error
# comes back as an exception with the JavaScript message and line. Nothing here saves a user file.

$script:Lib = (Join-Path $PSScriptRoot 'psmcp.jsx') -replace '\\', '/'
$script:App = $null

function Get-Photoshop {
    if ($null -eq $script:App) { $script:App = New-Object -ComObject Photoshop.Application }
    $script:App
}

function ConvertTo-JsString([string]$s) {
    "'" + ($s -replace '\\', '\\' -replace "'", "\'" -replace "`r", '\r' -replace "`n", '\n') + "'"
}

function ConvertTo-JsValue($v) {
    if ($null -eq $v) { return 'null' }
    if ($v -is [string]) { return ConvertTo-JsString $v }
    if ($v -is [bool]) { if ($v) { return 'true' } else { return 'false' } }
    if ($v -is [array]) { return '[' + (($v | ForEach-Object { ConvertTo-JsValue $_ }) -join ',') + ']' }
    if ($v -is [hashtable]) {
        $pairs = foreach ($k in $v.Keys) { (ConvertTo-JsString ([string]$k)) + ':' + (ConvertTo-JsValue $v[$k]) }
        return '{' + ($pairs -join ',') + '}'
    }
    return [string]([System.Convert]::ToString($v, [System.Globalization.CultureInfo]::InvariantCulture))
}

# Run JavaScript in Photoshop with psmcp.jsx loaded. -Expr is one expression; -Body is statements that
# use `return`. Returns the parsed result (or the raw string with -Raw).
function Invoke-Psmcp {
    [CmdletBinding()]
    param([string]$Expr, [string]$Body, [switch]$Raw)
    if (-not $Body) { $Body = "return ($Expr);" }
    $js = "`$.evalFile(" + (ConvertTo-JsString $script:Lib) + "); PSMCP.init(); " +
          "PSMCP.call(function () { $Body });"
    $out = (Get-Photoshop).DoJavaScript($js)
    if ($Raw) { return $out }
    $r = $out | ConvertFrom-Json
    if (-not $r.ok) { throw "Photoshop script error (line $($r.line)): $($r.error)" }
    $r.result
}

function Get-PsState { Invoke-Psmcp -Expr 'PSMCP.state()' }

function Get-PsLayers { Invoke-Psmcp -Expr 'PSMCP.layers()' }

function Export-PsView {
    param([Parameter(Mandatory)][string]$Path, [int[]]$Rect, [double]$Scale = 1)
    $o = @{ scale = $Scale }
    if ($Rect) { $o.rect = $Rect }
    Invoke-Psmcp -Expr ('PSMCP.exportView(' + (ConvertTo-JsString $Path) + ',' + (ConvertTo-JsValue $o) + ')')
}

function New-PsOption {
    param([Parameter(Mandatory)][string]$Name, [Parameter(Mandatory)][string[]]$Layers)
    Invoke-Psmcp -Expr ('PSMCP.newOption(' + (ConvertTo-JsString $Name) + ',' + (ConvertTo-JsValue ([array]$Layers)) + ')')
}

function Add-PsPatch {
    param([Parameter(Mandatory)][string]$Png, [Parameter(Mandatory)][int]$Left, [Parameter(Mandatory)][int]$Top,
          [string]$Above, [string]$Name, [switch]$Replace)
    $o = @{ left = $Left; top = $Top; replace = [bool]$Replace }
    if ($Above) { $o.above = $Above }
    if ($Name) { $o.name = $Name }
    Invoke-Psmcp -Expr ('PSMCP.placePatch(' + (ConvertTo-JsString ($Png -replace '\\', '/')) + ',' + (ConvertTo-JsValue $o) + ')')
}

# ---------- fast pixels: compile PsmcpPixels.cs once per version into a cached DLL ----------
function Initialize-PsmcpPixels {
    if ('Psmcp.Img' -as [type]) { return }
    $src = Join-Path $PSScriptRoot 'PsmcpPixels.cs'
    $hash = (Get-FileHash $src -Algorithm SHA256).Hash.Substring(0, 12)
    $dir = Join-Path $env:LOCALAPPDATA 'PSMCP'
    $dll = Join-Path $dir "PsmcpPixels-$hash.dll"
    if (-not (Test-Path $dll)) {
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
        Add-Type -Path $src -ReferencedAssemblies System.Drawing -OutputAssembly $dll -OutputType Library
    }
    Add-Type -Path $dll
}

function Read-PsImage {
    param([Parameter(Mandatory)][string]$Path)
    Initialize-PsmcpPixels
    [Psmcp.Img]::Load((Resolve-Path $Path).Path)
}

function New-PsImage {
    param([Parameter(Mandatory)][int]$Width, [Parameter(Mandatory)][int]$Height)
    Initialize-PsmcpPixels
    New-Object Psmcp.Img $Width, $Height
}

Export-ModuleMember -Function Get-Photoshop, Invoke-Psmcp, Get-PsState, Get-PsLayers, Export-PsView,
    New-PsOption, Add-PsPatch, Initialize-PsmcpPixels, Read-PsImage, New-PsImage
