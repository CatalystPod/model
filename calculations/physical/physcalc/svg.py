"""Minimal SVG drawing for scaled concept figures. Drawn from calculated dimensions, not to be scaled for construction."""
INK, LINE, FILL, BAD, GOOD, WATER = "#1f2933", "#52606d", "#dbe4ee", "#c0392b", "#1e7e4f", "#2874a6"

class Svg:
    def __init__(self, w, h, title):
        self.w, self.h, self.title, self.b = w, h, title, []
    def rect(self, x, y, w, h, fill=FILL, stroke=LINE, dash=None, sw=1.2):
        self.b.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")
    def line(self, x1, y1, x2, y2, c=LINE, sw=1.2, dash=None, arrow=False):
        self.b.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="{sw}"' + (f' stroke-dasharray="{dash}"' if dash else "") + (' marker-end="url(#a)"' if arrow else "") + "/>")
    def text(self, x, y, s, size=12, c=INK, a="start", weight="normal"):
        s = str(s).replace("&", "&amp;").replace("<", "&lt;")
        self.b.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{c}" text-anchor="{a}" font-weight="{weight}">{s}</text>')
    def poly(self, pts, c=WATER, sw=2):
        self.b.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{c}" stroke-width="{sw}"/>')
    def dot(self, x, y, c=WATER, r=4): self.b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}"/>')
    def save(self, path):
        path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" font-family="system-ui, sans-serif"><title>{self.title}</title>'
                        '<defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#52606d"/></marker></defs>'
                        f'<rect width="{self.w}" height="{self.h}" fill="#ffffff"/>' + "\n".join(self.b) + "</svg>\n")
