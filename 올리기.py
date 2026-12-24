# 게임들을 깃허브에 올릴 모양으로 만들어요 (홈 화면 앱 + 인터넷 없이 돌아가기)
# 사용법: python 올리기.py   (하나만: python 올리기.py kuma)   → 그다음 모음배포 폴더와 검대장간/배포 폴더에서 각각 커밋하고 push
import os, re, hashlib, json, subprocess, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

# (원본, 내보낼 폴더, 이름, 짧은 이름, 아이콘 그림, 바탕색, 아이콘 바탕 두 색, 화면 방향)
GAMES = [
    ('재료연구소.html', os.path.join(HERE, 'lab'), '재료 연구소', '재료연구소', '🪨', '#14110f', ('#6b4e2e', '#2a1d12'), 'any', 'lab'),
    ('괴짜경주/괴짜대경주.html', os.path.join(HERE, 'race'), '괴짜 대경주', '괴짜대경주', '🏁', '#cfe8f3', ('#4f9dff', '#1d2f7a'), 'any', 'race'),
    ('쫄보사장/쫄보사장님.html', os.path.join(HERE, 'boss'), '쫄보 사장님', '쫄보사장님', '🏭', '#191d22', ('#ffc94d', '#b86a12'), 'any', 'boss'),
    ('쿠마_산책길/공유용/쿠마의산책길.html', os.path.join(HERE, 'kuma'), '쿠마의 산책길', '쿠마의산책길', '🐩', '#1f2a2c', ('#ffc9d6', '#c8607f'), 'landscape', 'kuma'),
    ('검대장간/벼림.html', os.path.join(GAME, '검대장간', '배포'), '벼림 — 나만의 검', '벼림', '⚔️', '#1b1613', ('#ff8a3d', '#5a1d08'), 'any', 'byeorim'),
]

SW = r"""// 한 번 열면 휴대폰에 저장해 두고, 인터넷이 없을 때 꺼내 써요. 인터넷이 되면 늘 새 판을 받아요.
const P = '%(key)s-', C = P + '%(ver)s';
self.addEventListener('install', e => {
  e.waitUntil(caches.open(C).then(c => c.addAll(['./', './manifest.webmanifest', './icon-192.png', './icon-512.png'])));
  self.skipWaiting();
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith(P) && k !== C).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const r = e.request; if (r.method !== 'GET') return;
  const u = new URL(r.url);
  const keep = res => { if (res && (res.ok || res.type === 'opaque')) { const cp = res.clone(); caches.open(C).then(c => c.put(r, cp)); } return res; };
  if (u.origin === location.origin) {
    e.respondWith(fetch(r).then(keep).catch(() => caches.match(r, { ignoreSearch: true }).then(m => m || caches.match('./'))));
  } else if (/fonts\.(googleapis|gstatic)\.com$/.test(u.hostname)) {
    e.respondWith(caches.match(r).then(m => m || fetch(r).then(keep)));
  }
});
"""

def icon(folder, emoji, c1, c2, key):
    out = os.path.join(folder, 'icon-512.png')
    tmp = os.path.join(os.environ.get('TEMP', HERE), f'icon_{key}.html')
    open(tmp, 'w', encoding='utf-8').write(f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;width:512px;height:512px;overflow:hidden}}
body{{background:radial-gradient(circle at 35% 30%,{c1},{c2});display:flex;align-items:center;justify-content:center}}
span{{font-size:270px;line-height:1;font-family:"Segoe UI Emoji";filter:drop-shadow(0 10px 14px rgba(0,0,0,.45))}}
</style></head><body><span>{emoji}</span></body></html>""")
    subprocess.run([EDGE, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--window-size=512,512',
                    '--screenshot=' + out, 'file:///' + tmp.replace('\\', '/')], check=True, capture_output=True)
    im = Image.open(out).convert('RGB').crop((0, 0, 512, 512))
    im.save(out)
    im.resize((192, 192), Image.LANCZOS).save(os.path.join(folder, 'icon-192.png'))
    im.resize((180, 180), Image.LANCZOS).save(os.path.join(folder, 'apple-touch-icon.png'))

def head_tags(name, short, bg, html):
    t = []
    if not re.search(r'<meta[^>]+charset', html[:3000], re.I): t.append('<meta charset="utf-8">')
    if not re.search(r'<meta[^>]+name="viewport"', html[:5000], re.I):
        t.append('<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">')
    if 'theme-color' not in html[:5000]: t.append(f'<meta name="theme-color" content="{bg}">')
    # 클로드 화면처럼 '숨김' 표시가 붙은 것은 무조건 숨김 (없으면 숨긴 창이 화면을 덮음)
    t.append('<style>[hidden]{display:none!important}</style>')
    t += ['<link rel="manifest" href="manifest.webmanifest">',
          '<link rel="icon" href="icon-192.png">',
          '<link rel="apple-touch-icon" href="apple-touch-icon.png">',
          '<meta name="mobile-web-app-capable" content="yes">',
          '<meta name="apple-mobile-web-app-capable" content="yes">',
          '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">',
          f'<meta name="apple-mobile-web-app-title" content="{short}">',
          "<script>if('serviceWorker' in navigator)addEventListener('load',()=>navigator.serviceWorker.register('sw.js').catch(()=>{}))</script>"]
    return '\n'.join(t) + '\n'

ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]
for src, folder, name, short, emoji, bg, (c1, c2), orient, key in GAMES:
    if ONLY and key not in ONLY: continue
    os.makedirs(folder, exist_ok=True)
    html = open(os.path.join(GAME, src), encoding='utf-8').read()
    tags = head_tags(name, short, bg, html)
    m = re.search(r'<head(\s[^>]*)?>', html, re.I)
    if m:
        html = html[:m.end()] + '\n' + tags + html[m.end():]
    else:  # 머리 부분이 없는 파일: 앞에 붙여요
        html = '<!DOCTYPE html>\n<html lang="ko">\n<head>\n' + tags + '</head>\n' + html
    open(os.path.join(folder, 'index.html'), 'w', encoding='utf-8', newline='\n').write(html)
    if not os.path.exists(os.path.join(folder, 'icon-512.png')) or '--icons' in sys.argv:
        icon(folder, emoji, c1, c2, key)
    man = {'name': name, 'short_name': short, 'start_url': './', 'scope': './', 'display': 'standalone',
           'orientation': orient, 'background_color': bg, 'theme_color': bg, 'lang': 'ko',
           'icons': [{'src': 'icon-192.png', 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any maskable'},
                     {'src': 'icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any maskable'}]}
    open(os.path.join(folder, 'manifest.webmanifest'), 'w', encoding='utf-8').write(json.dumps(man, ensure_ascii=False, indent=1))
    ver = hashlib.md5(html.encode('utf-8')).hexdigest()[:10]
    open(os.path.join(folder, 'sw.js'), 'w', encoding='utf-8', newline='\n').write(SW % {'key': key, 'ver': ver})
    print('완료:', name, '→', folder)
