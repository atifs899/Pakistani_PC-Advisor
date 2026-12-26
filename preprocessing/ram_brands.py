"""Retail-facing RAM labels, independent of the memory chip manufacturer."""
import re

BRANDS = ("Acer", "ADATA", "Apacer", "Corsair", "Crucial", "Dahua", "Ease", "G.Skill",
          "Hiksemi", "HyperX", "Kingston", "Lexar", "Nanya", "Netac", "OLOy", "Patriot",
          "Redragon", "Samsung", "Silicon Power", "TeamGroup", "Transcend", "TwinMOS",
          "V-Color", "XPG")
SERIES = (
    "Premier", "Nox", "Panther", "Dominator Platinum", "Dominator Titanium", "Value Select",
    "Vengeance LPX", "Vengeance RGB Pro", "Vengeance RGB RS", "Vengeance RGB", "Vengeance",
    "Pro OC", "Pro", "C300S", "C300U", "Aegis", "Flare X5", "Ripjaws S5", "Ripjaws V",
    "Trident Z5 Neo", "Trident Z5", "Trident Z Royal", "Trident Z", "Value Series",
    "Hiker", "Fury Beast", "Fury", "ValueRAM", "Ares Gen2", "Thor", "Basic", "Owl",
    "Viper Venom", "Value Gaming", "T-Force Delta", "T-Force Vulcan Z", "T-Force Vulcan",
    "Elite Plus", "Elite", "JetRAM", "Prism Pro", "Caster", "Lancer Blade", "Lancer",
    "Spectrix D35G",
)


def identity(title):
    """Resolve known brand aliases and return the brand and optional product series."""
    text = re.sub(r"[®™]", "", title.strip())
    text = re.sub(r"^G[ .-]?Skill\b", "G.Skill", text, flags=re.I)
    text = re.sub(r"^Team\s*Group\b", "TeamGroup", text, flags=re.I)
    text = re.sub(r"^T[ -]?Force\b", "TeamGroup T-Force", text, flags=re.I)
    text = re.sub(r"^Dominator\b", "Corsair Dominator", text, flags=re.I)
    text = re.sub(r"^ADATA\s+XPG\b", "XPG", text, flags=re.I)
    text = re.sub(r"TridentZ", "Trident Z", text, flags=re.I)
    for brand in BRANDS:
        if re.match(re.escape(brand) + r"\b", text, re.I):
            rest = text[len(brand):].strip()
            series = next((s for s in SERIES if re.match(re.escape(s) + r"\b", rest, re.I)), "")
            return brand, series
    return "", ""
