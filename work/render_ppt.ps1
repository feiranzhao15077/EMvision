$ErrorActionPreference = 'Stop'
$src = 'C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense\output\final_presentation_cn.pptx'
$out = 'C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense\.tmp_ppt_qa\deck'
New-Item -ItemType Directory -Path $out -Force | Out-Null
$ppt = New-Object -ComObject PowerPoint.Application
try {
    $deck = $ppt.Presentations.Open($src, $true, $false, $false)
    for ($i = 1; $i -le $deck.Slides.Count; $i++) {
        $deck.Slides.Item($i).Export("$out\slide-$i.png", 'PNG', 1600, 900)
    }
    Write-Output ("rendered {0} slides" -f $deck.Slides.Count)
    $deck.Close()
} finally {
    $ppt.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($ppt) | Out-Null
}
