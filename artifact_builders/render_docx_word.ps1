param(
    [Parameter(Mandatory = $true)][string]$InputDocx,
    [Parameter(Mandatory = $true)][string]$OutputPdf,
    [switch]$SkipFieldUpdate
)

$ErrorActionPreference = 'Stop'
$word = $null
$doc = $null
try {
    $inputPath = (Resolve-Path -LiteralPath $InputDocx).Path
    $outputPath = [System.IO.Path]::GetFullPath($OutputPdf)
    $outputDir = [System.IO.Path]::GetDirectoryName($outputPath)
    [System.IO.Directory]::CreateDirectory($outputDir) | Out-Null

    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $word.ScreenUpdating = $false

    $doc = $word.Documents.Open($inputPath, $false, $false, $false, '', '', $false, '', '', 0, '', $false, $true, 0, $true)
    if (-not $SkipFieldUpdate) {
        foreach ($story in $doc.StoryRanges) {
            $range = $story
            while ($null -ne $range) {
                if ($range.Fields.Count -gt 0) { [void]$range.Fields.Update() }
                $range = $range.NextStoryRange
            }
        }
        foreach ($toc in $doc.TablesOfContents) { [void]$toc.Update() }
        foreach ($tof in $doc.TablesOfFigures) { [void]$tof.Update() }
    }
    if (-not $SkipFieldUpdate) {
        $doc.Repaginate()
        $pages = $doc.ComputeStatistics(2)
        $doc.Save()
    }
    else {
        $pages = -1
    }
    $doc.ExportAsFixedFormat($outputPath, 17, $false, 0, 0, 1, 9999, 0, $true, $true, 1, $true, $true, $false)
    Write-Output "WORD_PDF_OK pages=$pages pdf=$outputPath"
}
finally {
    if ($null -ne $doc) { $doc.Close($false) }
    if ($null -ne $word) { $word.Quit() }
    if ($null -ne $doc) { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($doc) }
    if ($null -ne $word) { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($word) }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
