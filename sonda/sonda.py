import re, requests
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
      "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
urls = ["https://br.shein.com/1pc-Elegant-Pink-Translucent-Organza-Large-Bow-Hair-Clip-Large-Mesh-Bow-Metal-Claw-Clip-Women-s-Updo-Hair-Accessory-Suitable-For-Daily-Wedding-Date-p-525202211.html",
        "https://m.shein.com/br/Spice-Racks-p-31208565.html"]
for u in urls:
    try:
        r = requests.get(u, headers={"User-Agent": UA, "Accept-Language": "pt-BR"}, timeout=30)
        imgs = list(dict.fromkeys(re.findall(r'(?:https?:)?//img\.ltwebstatic\.com/[^"\'\s\\]+?\.(?:jpg|jpeg|webp|png)', r.text)))
        og = re.findall(r'og:image["\'][^>]+content=["\']([^"\']+)', r.text)
        print(u[-30:], "status", r.status_code, "len", len(r.text), "og", og[:1], "imgs", len(imgs), imgs[:3])
        print("  titulo:", re.findall(r"<title>([^<]{0,80})", r.text)[:1])
        if imgs:
            i = imgs[0] if imgs[0].startswith("http") else "https:" + imgs[0]
            ri = requests.get(i, headers={"User-Agent": UA}, timeout=30)
            print("  foto", ri.status_code, ri.headers.get("content-type"), len(ri.content))
    except Exception as e:
        print(u[-30:], "ERRO", e)
