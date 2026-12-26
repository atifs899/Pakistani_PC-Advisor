"""Original vector marks for the app header and processor panel."""
from base64 import b64encode

LOGO = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 44 44">
<rect width="44" height="44" rx="12" fill="#5547ec"/>
<g fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round">
<rect x="11" y="11" width="20" height="20" rx="4"/>
<path d="M16 7v4m5-4v4m5-4v4M7 16h4m-4 5h4m-4 5h4m5 5v4m5-4v4m10-19h4m-4 5h4"/>
<circle cx="21" cy="21" r="5"/><path d="m25 25 10 10"/></g></svg>"""


def chip():
    """Generate the processor illustration as inline SVG."""
    traces = []
    for side in (-1, 1):
        for i in range(9):
            y = 22 + 22*i
            x = 125 + 9*(i%4)
            dy = 27 if i < 4 else -27
            traces.append(f'<g transform="translate(245 0) scale({side} 1)">'
                          f'<path d="M65 {y+dy} H{x-27} L{x} {y} H300" stroke="#8e90ff" '
                          f'opacity=".26" fill="none"/><circle cx="{x}" cy="{y}" r="2" fill="#9293f8"/></g>')
    pins = "".join(f'<path d="M{i} 88v11 M88 {i}h11" stroke="#ffcd76" stroke-width="3.4"/>'
                   for i in range(-80, 84, 8))
    pads = "".join(f'<rect x="{i}" y="-79" width="5" height="4" rx=".7" fill="#f6c274"/>'
                   for i in range(-73, 74, 9))
    tracks = "".join(f'<g transform="rotate({a})">{pads}<path d="M-77 -72H77" stroke="#9397fa" fill="none"/></g>'
                     for a in (0, 90, 180, 270))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 460 225">
    <defs>
    <linearGradient id="metal" x2=".8" y2="1">
      <stop stop-color="#fff"/><stop offset=".32" stop-color="#b7b9e8"/>
      <stop offset=".54" stop-color="#f0efff"/><stop offset="1" stop-color="#8387c5"/>
    </linearGradient>
    <linearGradient id="base"><stop stop-color="#949dfe"/><stop offset=".48" stop-color="#656bca"/>
    <stop offset=".5" stop-color="#35387e"/><stop offset="1" stop-color="#161e57"/></linearGradient>
    <radialGradient id="aura"><stop stop-color="#827bff" stop-opacity=".9"/><stop offset="1" stop-color="#6652ff" stop-opacity="0"/></radialGradient>
    </defs>
    <ellipse cx="245" cy="118" rx="215" ry="148" fill="url(#aura)"/>
    {''.join(traces)}
    <g transform="translate(245 130) scale(1 .67) rotate(38)">
    <rect x="-100" y="-100" width="200" height="200" rx="16" fill="#191754" stroke="#7e78ef"/>
    <rect x="-94" y="-94" width="188" height="188" rx="11" fill="#141943" stroke="#aaa9ff"/>
    {pins}</g>
    <g transform="translate(245 110) scale(1 .67) rotate(38)">
    <rect x="-87" y="-87" width="174" height="174" rx="9" fill="url(#base)" stroke="#a9b4ff"/>
    <g transform="translate(-6 -8)">
    <rect x="-87" y="-87" width="174" height="174" rx="9" fill="#414496" stroke="#d7daff" stroke-width="2"/>
    {tracks}
    <rect x="-67" y="-67" width="134" height="134" rx="11" fill="url(#base)" stroke="#282766" stroke-width="3"/>
    <rect x="-74" y="-76" width="134" height="134" rx="11" fill="url(#metal)" stroke="#fff" stroke-width="2"/>
    <rect x="-66" y="-68" width="118" height="118" rx="7" fill="none" stroke="#8087c8"/>
    <path d="M-55 -57h12l-12 12Z" fill="#656a9d"/>
    <text x="-7" y="0" text-anchor="middle" font-size="33" font-weight="bold" font-family="Arial" fill="#464e88">CPU</text>
    <path d="M-34 12h54m-44 6h34" stroke="#727aaa" stroke-width="2"/>
    </g></g></svg>"""


def graphics_card():
    """Generate the graphics card illustration as inline SVG."""
    blades = "".join(f'<path transform="rotate({angle})" d="M0 -12 Q-8 -32 10 -40 '
                     'Q25 -38 29 -29 Q6 -26 7 -11Z" fill="url(#blade)"/>'
                     for angle in range(0, 360, 40))
    fans = "".join(f'<g transform="translate({x} 0)"><circle r="45" fill="#101739" '
                   f'stroke="#8284d7" stroke-width="2"/>{blades}'
                   '<circle r="13" fill="#858ce0"/><circle r="10" fill="#292b66"/></g>'
                   for x in (-103, 0, 103))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 460 225">
    <defs>
    <linearGradient id="blade" x2=".55" y2="1"><stop stop-color="#d3d9ff"/>
    <stop offset="1" stop-color="#333782"/></linearGradient>
    <linearGradient id="deck" x2=".95" y2=".6"><stop stop-color="#8488e1"/>
    <stop offset=".5" stop-color="#333979"/><stop offset="1" stop-color="#6269c3"/></linearGradient>
    </defs>
    <g transform="translate(233 112) rotate(-11) skewX(-9)">
    <path d="M-151 45h158v24h-158Z" fill="#e7bb77"/>
    <path d="M-160 -55l14 -12h300l18 16v91l-14 14Z" fill="url(#blade)" stroke="#aeafff"/>
    <rect x="-160" y="-55" width="320" height="110" rx="11" fill="url(#deck)" stroke="#babffe"/>
    <path d="M-165 66V-63h-13" stroke="#c4ceff" stroke-width="6" fill="none"/>
    <path d="M-84 -60H50" stroke="#69fae4" stroke-width="3"/>
    {fans}</g></svg>"""


def memory():
    """Generate the desktop memory illustration as inline SVG."""
    contacts = "".join(f'<path d="M{x} 42v14"/>' for x in range(-153, 155, 5) if abs(x-12) > 5)
    chips = "".join(f'<rect x="{x}" y="-18" width="31" height="48" rx="3"/>'
                    for x in range(-155, 140, 40))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 460 220">
    <defs><linearGradient id="pcb" x2="1" y2="1"><stop stop-color="#635ce2"/>
    <stop offset="1" stop-color="#161b51"/></linearGradient></defs>
    <g transform="translate(222 110) rotate(-14) skewX(-8)">
    <rect x="-167" y="-47" width="334" height="96" rx="6" fill="url(#pcb)" stroke="#adb6ff"/>
    <g stroke="#f9ce81" stroke-width="3">{contacts}</g>
    <path d="M-165 -39h83l12 9H68l12 -9h85" fill="none" stroke="#6cfce0" stroke-width="4"/>
    <g fill="#101533" stroke="#8589eb">{chips}</g></g></svg>"""


def drive():
    """Generate the solid-state drive illustration as inline SVG."""
    pads = "".join(f'<path d="M151 {y}h22"/>' for y in range(-31, 34, 4) if y != 21)
    chips = "".join(f'<rect x="{x}" y="-31" width="56" height="62" rx="4"/>'
                    for x in (-128, -62, 4))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 460 220">
    <g transform="translate(225 110) rotate(-17)">
    <rect x="-165" y="-44" width="324" height="88" rx="9" fill="#292966" stroke="#aaa6ff"/>
    <circle cx="-148" cy="0" r="8" fill="#161634" stroke="#f6c87e" stroke-width="4"/>
    <g stroke="#f6c87e" stroke-width="3">{pads}</g>
    <g fill="#11152e" stroke="#807bf3">{chips}</g>
    <path d="M-126 -37H45l10 -1h40" stroke="#68ffe3" stroke-width="3"/>
    <rect x="81" y="-22" width="45" height="45" rx="4" fill="#5458bc" stroke="#aaa6ff"/>
    <path d="M91 -8h24M91 0h24M91 8h15" stroke="#a7f5ea" stroke-width="3"/></g></svg>"""


def uri(svg):
    """Encode an SVG as a self-contained image URL for Streamlit."""
    return "data:image/svg+xml;base64," + b64encode(svg.encode()).decode()
