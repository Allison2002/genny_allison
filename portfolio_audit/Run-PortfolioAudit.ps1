param([string]$BaseUrl='https://gennyallison.netlify.app/', [string]$OutputDir=(Join-Path $PWD 'portfolio-audit-results'), [int]$MaxPages=150)
$ErrorActionPreference='Stop'
New-Item -ItemType Directory -Force $OutputDir | Out-Null
$base=[uri]$BaseUrl
$q=[System.Collections.Generic.Queue[string]]::new()
$seen=[System.Collections.Generic.HashSet[string]]::new()
$pages=[System.Collections.Generic.List[string]]::new()
$errors=[System.Collections.Generic.List[object]]::new()
function Add-Url([string]$value,[uri]$context){
 try { $u=[uri]::new($context,$value); if($u.Scheme -notin @('http','https') -or $u.Host -ne $base.Host){return}; if($u.AbsolutePath -match '\.(pdf|png|jpe?g|webp|avif|svg|gif|css|js|zip|ico|woff2?|mp4|xml|json|txt)$'){return}; $b=[UriBuilder]::new($u); $b.Fragment=''; $b.Query=''; $s=$b.Uri.AbsoluteUri; if($seen.Add($s)){$q.Enqueue($s)} } catch {}
}
Add-Url $BaseUrl $base
try { [xml]$sm=(Invoke-WebRequest -UseBasicParsing -Uri ([uri]::new($base,'/sitemap.xml')) -TimeoutSec 30).Content; foreach($loc in $sm.SelectNodes("//*[local-name()='url']/*[local-name()='loc']")){Add-Url $loc.InnerText $base} } catch { $errors.Add([pscustomobject]@{URL='/sitemap.xml';Error=$_.Exception.Message}) }
while($q.Count -gt 0 -and $pages.Count -lt $MaxPages){
 $url=$q.Dequeue(); try { $r=Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 30; if($r.Headers['Content-Type'] -notmatch 'text/html'){continue}; $pages.Add($url); foreach($link in $r.Links){if($link.href){Add-Url $link.href ([uri]$url)}} } catch {$errors.Add([pscustomobject]@{URL=$url;Error=$_.Exception.Message})}
}
$pages | Set-Content (Join-Path $OutputDir 'urls.txt')
$summary=[System.Collections.Generic.List[object]]::new(); $issues=[System.Collections.Generic.List[object]]::new()
foreach($url in $pages){foreach($device in @('mobile','desktop')){
 $slug=([uri]$url).AbsolutePath.Trim('/') -replace '[^a-zA-Z0-9_-]','_'; if(!$slug){$slug='home'}; $path=Join-Path $OutputDir "$slug-$device.json"
 $argsList=@('--yes','lighthouse@13.6.0',$url,'--output=json',"--output-path=$path",'--chrome-flags=--headless','--quiet'); if($device -eq 'desktop'){$argsList+='--preset=desktop'}
 try { & npx.cmd @argsList; if($LASTEXITCODE -ne 0){throw "Lighthouse exit $LASTEXITCODE"}; $j=Get-Content $path -Raw | ConvertFrom-Json; if($j.runtimeError){throw $j.runtimeError.message}; $row=[ordered]@{URL=$url;Device=$device;Version=$j.lighthouseVersion}; foreach($cat in @('performance','accessibility','best-practices','seo')){$p=$j.categories.PSObject.Properties[$cat]; $row[$cat]=if($p -and $null -ne $p.Value.score){[math]::Round(100*$p.Value.score)}else{'Unavailable'}}; $agent=@($j.categories.PSObject.Properties | Where-Object {$_.Name -match 'agent' -or $_.Value.title -match 'Agentic'}); $row['Agentic']=if($agent.Count){($agent | ForEach-Object { $_.Name+': '+$_.Value.score }) -join '; '}else{'Unavailable'}; $summary.Add([pscustomobject]$row)
 foreach($a in $j.audits.PSObject.Properties){$v=$a.Value; if(($null -ne $v.score -and $v.score -lt 1) -or $v.scoreDisplayMode -eq 'error' -or $a.Name -match 'agent|webmcp'){ $nodes=@($v.details.items | ForEach-Object {if($_.node){$_.node.selector}}) -join '; '; $issues.Add([pscustomobject]@{URL=$url;Device=$device;Audit=$a.Name;Title=$v.title;Score=$v.score;Mode=$v.scoreDisplayMode;Display=$v.displayValue;Selectors=$nodes;Report=$path}) }}
 } catch {$errors.Add([pscustomobject]@{URL="$url ($device)";Error=$_.Exception.Message})}
 $summary | Export-Csv (Join-Path $OutputDir 'scores.csv') -NoTypeInformation; $issues | Export-Csv (Join-Path $OutputDir 'issues.csv') -NoTypeInformation
}}
$errors | Export-Csv (Join-Path $OutputDir 'errors.csv') -NoTypeInformation
Write-Host "Audited inventory: $($pages.Count) URLs. Remaining crawl queue: $($q.Count). Review errors.csv and raw reports."
