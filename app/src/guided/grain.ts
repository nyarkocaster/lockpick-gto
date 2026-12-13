// Lettering and small pictures that form from grains of ink, the way an e-reader's screen settles. `formIn(box, ms)`
// takes a box (position: relative) whose children are text spans and inline SVGs, hides them, plays the grains on a
// canvas laid over the box, and shows the real children again at the end. Every grain finishes at exactly its own
// strength, so the last frame is the finished lettering and nothing jumps when the real text takes over.
// A child with the attribute `data-grain-skip` is left alone (it stays visible).

const reduce = () => typeof matchMedia !== "undefined" && matchMedia("(prefers-reduced-motion: reduce)").matches;

function svgImage(svg: SVGElement, color: string, w: number, h: number, vars: Record<string, string>): Promise<HTMLImageElement | null> {
  return new Promise((done) => {
    const c = svg.cloneNode(true) as SVGElement;
    c.setAttribute("xmlns", "http://www.w3.org/2000/svg"); c.setAttribute("width", String(w)); c.setAttribute("height", String(h));
    let txt = new XMLSerializer().serializeToString(c).replace(/currentColor/g, color);
    for (const [k, v] of Object.entries(vars)) txt = txt.split(`var(${k})`).join(v);
    const im = new Image(); im.onload = () => done(im); im.onerror = () => done(null);
    im.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(txt);
  });
}

export function formIn(box: HTMLElement, ms = 700): void {
  if (reduce() || box.classList.contains("forming")) return;
  const rect = box.getBoundingClientRect(); if (rect.width < 2 || rect.height < 2) return;
  const dpr = Math.min(3, window.devicePixelRatio || 1), W = Math.ceil(rect.width * dpr), H = Math.ceil(rect.height * dpr);
  const off = document.createElement("canvas"); off.width = W; off.height = H; const o = off.getContext("2d"); if (!o) return;
  const vars = { "--bar": getComputedStyle(box).getPropertyValue("--bar").trim() || "#1e1d1b" };
  const jobs: Promise<void>[] = [];
  for (const ch of Array.from(box.children) as HTMLElement[]) {
    if (ch.tagName === "CANVAS" || ch.hasAttribute("data-grain-skip")) continue;
    const r = ch.getBoundingClientRect(); if (!r.width) continue;
    const x = (r.left - rect.left) * dpr, y = (r.top - rect.top) * dpr, cs = getComputedStyle(ch);
    if (ch.tagName.toLowerCase() === "svg") jobs.push(svgImage(ch as unknown as SVGElement, cs.color, r.width * dpr, r.height * dpr, vars).then((im) => { if (im) o.drawImage(im, x, y, r.width * dpr, r.height * dpr); }));
    else {
      o.font = `${cs.fontStyle} ${cs.fontWeight} ${parseFloat(cs.fontSize) * dpr}px ${cs.fontFamily}`;
      try { (o as unknown as { letterSpacing: string }).letterSpacing = `${(parseFloat(cs.letterSpacing) || 0) * dpr}px`; } catch { /* older engines */ }
      o.fillStyle = cs.color; o.textBaseline = "alphabetic";
      const text = ch.textContent ?? "", m = o.measureText(text), asc = m.fontBoundingBoxAscent || m.actualBoundingBoxAscent, desc = m.fontBoundingBoxDescent || m.actualBoundingBoxDescent;
      o.fillText(text, x, y + (r.height * dpr - (asc + desc)) / 2 + asc);
    }
  }
  void Promise.all(jobs).then(() => {
    const G = Math.max(1, Math.round(1.1 * dpr)), cols = Math.ceil(W / G), rows = Math.ceil(H / G), d = o.getImageData(0, 0, W, H).data;
    const cells: [number, number, number, string, number][] = [];
    for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) {
      let a = 0, r = 0, g = 0, b = 0, n = 0;
      for (let dy = 0; dy < G; dy++) for (let dx = 0; dx < G; dx++) {
        const px = x * G + dx, py = y * G + dy; if (px >= W || py >= H) continue;
        const k = (py * W + px) * 4, al = d[k + 3]; a += al; r += d[k] * al; g += d[k + 1] * al; b += d[k + 2] * al; n++;
      }
      if (a > 0) cells.push([x, y, a / (n * 255), `rgb(${Math.round(r / a)},${Math.round(g / a)},${Math.round(b / a)})`, Math.random()]);
    }
    const cv = document.createElement("canvas"); cv.width = W; cv.height = H;
    cv.style.cssText = `position:absolute;left:0;top:0;width:${rect.width}px;height:${rect.height}px;pointer-events:none`;
    box.appendChild(cv); box.classList.add("forming");
    const cx = cv.getContext("2d")!, t0 = performance.now();
    const step = (now: number) => {
      const t = Math.min(1, (now - t0) / ms), e = 1 - Math.pow(1 - t, 2);
      cx.clearRect(0, 0, W, H);
      for (const c of cells) if (c[4] < e * 1.02) { cx.globalAlpha = c[2] * (0.55 + 0.45 * e); cx.fillStyle = c[3]; cx.fillRect(c[0] * G, c[1] * G, G, G); }
      if (t < 1) requestAnimationFrame(step); else { cv.remove(); box.classList.remove("forming"); }
    };
    requestAnimationFrame(step);
  });
}
