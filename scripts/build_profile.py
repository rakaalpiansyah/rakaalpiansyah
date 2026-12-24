"""Build the connected profile artwork with python scripts/build_profile.py.

GitHub embeds each SVG as a separate image. Keep matching edge colors and
full-bleed viewports so page colors never leak between adjacent sections.
"""
from base64 import b64encode
from pathlib import Path
from random import Random

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def save(name, width, height, title, content):
    path = ASSETS / f"{name}.svg"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height:g}" viewBox="0 0 {width} {height:g}" '
        f'preserveAspectRatio="none" font-family="Arial,sans-serif">\n'
        f'<title>{title}</title>\n{content}\n</svg>\n', encoding="utf-8", newline="\n"
    )


def layer(name):
    svg = (ASSETS / f"{name}.svg").read_text(encoding="utf-8")
    return svg.split("</title>", 1)[1].rsplit("</svg>", 1)[0]


def sky(colors):
    stops = "".join(f'<stop offset="{at}" stop-color="#{color}"/>' for at, color in colors)
    return f"""<defs><linearGradient id="sky" x2="0" y2="1">{stops}</linearGradient>
<pattern id="stars" width="157" height="109" patternUnits="userSpaceOnUse">
<path fill="#cbdf93" opacity=".34" d="M14 59h2v2h-2zM106 80h1v1h-1zM88 21h2v2h-2zM140 35h1v1h-1zM40 103h1v1h-1z"/>
</pattern></defs>
<rect width="100%" height="100%" fill="url(#sky)"/>
<rect width="100%" height="100%" fill="url(#stars)"/>"""


def links():
    # A continuous waterfront, cropped into four independently clickable links.
    names = ["Portfolio", "LinkedIn", "Instagram", "Google Play"]
    rng = Random(31)
    for index, label in enumerate(names):
        name = label.lower().replace(" ", "-")
        if name == "portfolio":
            png = b64encode((ASSETS / "social/portfolio.png").read_bytes()).decode()
            icon = f'<image x="6" y="6" width="36" height="36" href="data:image/png;base64,{png}"/>'
        else:
            icon = layer("social/" + name)
        reflections = []
        for _ in range(65):
            x, y = rng.randrange(0, 292, 4), rng.randrange(5, 171, 5)
            if 68 < x < 220 and y > 28:
                continue
            reflections.append(f"M{x} {y}h{rng.randrange(4, 26, 4)}")
        content = sky([(0, "131b13"), (.23, "24311b"), (1, "151f17")])
        content += f"""
<style>
@media (prefers-reduced-motion:no-preference) {{
  .water {{animation:ripple 3s steps(5) {-index*.7}s infinite alternate}}
  @keyframes ripple {{from{{opacity:.11}}to{{opacity:.3;transform:translateX(5px)}}}}
}}
@media (max-width:140px) {{
  .icon {{transform:translate(78px,20px) scale(3)}}
  text {{display:none}}
}}
</style>
<path class="water" opacity=".18" stroke="#c9eb61" stroke-width="3" d="{' '.join(reflections)}"/>
<g class="icon" transform="translate(102 20) scale(2)">{icon}</g>
<text x="150" y="143" font-size="27" font-weight="700" fill="#f2f2ec" text-anchor="middle">{label}</text>"""
        save("links/" + name, 300, 184, label, content)


def ridge(y, profile, color):
    """Draw a stepped mountain silhouette on a 756-unit skyline."""
    rng = Random(y)
    path = []
    for x in range(0, 756, 4):
        i, fraction = divmod(x * (len(profile) - 1), 756)
        z = profile[i] + (profile[i+1] - profile[i]) * fraction / 756
        path.append(f"V{round((z + rng.randint(-3, 3)) / 3)*3}h4")
    return f'<path fill="#{color}" d="M0 {y}{"".join(path)}V{y}Z"/>\n'


def panorama(name, columns, height, mobile):
    width = 378 if mobile else 756
    rows = 2 if mobile else 1
    bottom = height * rows
    career = name == "experience-education"
    if career:
        content = sky([(0, "111912"), (.62, "162217"), (.85, "34451e"), (1, "73872b")])
    else:
        content = sky([(0, "151f17"), (.16, "293719"), (.30, "151f17"), (1, "151f17")])
        for row in range(rows):
            content += f'<g transform="translate(0 {height*row-15}) scale({1/rows} 1)" opacity=".68">'
            content += ridge(162, [90,130,95,121,94,127,112,79,120,99,132,92], "29351b")
            content += ridge(162, [109,148,122,154,123,100,134,118,135,107,145,119], "151f17")
            content += "</g>\n"
    for index, source in enumerate(columns):
        x, y = (0, height*index) if mobile else (378*index, 0)
        content += f'<g transform="translate({x} {y})">{layer(source)}</g>\n'
    scene = "bandung" if career else "pasupati"
    scene_height = 174 if career else 100
    scale = width / 756
    content += f'<g transform="translate(0 {bottom}) scale({scale})">\n'
    content += ridge(scene_height, [59,32,39,9,21,48,40,65,58,22,33,14,32], "394920")
    content += ridge(scene_height, [62,48,60,43,59,68,51,42,35,56,47,39,25], "253218")
    content += layer("scenery/" + scene) + "</g>"
    title = "Experience and education" if career else "Software and AI engineering"
    save(name + ("-mobile" if mobile else ""), width, bottom + scene_height*scale, title, content)


def build():
    links()
    for stacked in (False, True):
        panorama("engineering", ["software-engineering", "ai-engineering"], 242, stacked)
        panorama("experience-education", ["experience", "education"], 399, stacked)


if __name__ == "__main__":
    build()
