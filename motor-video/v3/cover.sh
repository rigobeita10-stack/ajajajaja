#!/usr/bin/env bash
# Portada: imagen 3D en alta calidad + título (dentro del recorte 3:4 de la cuadrícula de TikTok).
set -euo pipefail; cd "$(dirname "$0")"; mkdir -p build renders
[ -s build/cover-base.jpg ] || /root/bl-venv/bin/python bl/cover.py "$PWD/build/cover-base.jpg" 36.67 1080 48 > build/cover.log 2>&1
cat > build/cover.html <<'H'
<!doctype html><meta charset="utf-8"><style>
@font-face{font-family:D;font-weight:900;src:url(../hud/assets/fonts/InterDisplay-Black.otf)}
*{margin:0}body{width:1080px;height:1920px;font:900 100px/1 D;color:#fff;text-align:center;background:url(cover-base.jpg) center/cover;position:relative}
.sh{position:absolute;inset:0 0 auto;height:900px;background:linear-gradient(#041230 45%,#04123000)}
h1{position:absolute;left:0;right:0;top:262px;font-size:112px;line-height:1.02;letter-spacing:-.03em;-webkit-text-stroke:22px #041230;paint-order:stroke fill;filter:drop-shadow(0 9px 0 #0008)}
h1 em{font-style:normal;color:#ffe600}h1 b{font-size:150px;display:block}
p{position:absolute;left:50%;top:1500px;transform:translateX(-50%) rotate(-2deg);background:#ffe600;color:#041230;font-size:66px;letter-spacing:-.02em;padding:18px 40px 24px;border:8px solid #041230;border-radius:32px;white-space:nowrap;box-shadow:0 12px 0 #0007}
</style><div class="sh"></div><h1>¿CÓMO FUNCIONA<br><b>EL <em>MOTOR</em></b>DE TU <em>AUTO</em>?</h1><p>¡EN 4 PALABRAS!</p>
H
node -e "const{chromium}=require('playwright');(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:1080,height:1920}});await p.goto('file://$PWD/build/cover.html');await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:'renders/portada-v3.jpg',type:'jpeg',quality:93});await b.close()})()"
