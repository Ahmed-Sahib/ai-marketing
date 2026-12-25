"""Editable text templates and original Pillow-drawn advertising artwork."""
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw, ImageFont


def build_copy(recommendation, products):
    product = str(products.iloc[0]["Description"]).title()
    return [
        {"variant": "A", "headline": "Little finds.\nLovely moments.",
         "body": f"Make everyday gifting feel special. Rediscover favourites like {product} and find something thoughtful for your next occasion.",
         "cta": "Explore the collection", "product": product,
         "audience": recommendation["segment"], "tone": "Warm, product-led"},
        {"variant": "B", "headline": "A thoughtful\nlittle something.",
         "body": f"A gift for them. A treat for you. Start with {product}, then discover more small delights for home and gifting.",
         "cta": "Find your next favourite", "product": product,
         "audience": recommendation["segment"], "tone": "Discovery-led"},
    ]


def font(size, bold=False):
    names = (["C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
             if bold else ["C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"])
    for name in names:
        if Path(name).exists():
            return ImageFont.truetype(name, size)
    return ImageFont.load_default(size=size)


def fit_lines(draw, text, typeface, max_width):
    words, lines, current = text.split(), [], ""
    for word in words:
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=typeface) > max_width and current:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)
    return lines


def draw_poster(copy, path):
    variant = copy["variant"]
    bg, ink, accent = (("#103E48", "#F8F7EE", "#D5F279") if variant == "A"
                       else ("#E5EEFF", "#182C4D", "#4257C8"))
    im = Image.new("RGB", (1080, 1350), bg)
    d = ImageDraw.Draw(im)
    d.text((72, 65), "THE LITTLE FINDS CO.", font=font(28, True), fill=ink)
    d.rounded_rectangle((816, 59, 1008, 106), radius=23, outline=ink, width=2)
    d.text((842, 71), "GIFT EDIT", font=font(20, True), fill=ink)
    d.multiline_text((72, 173), copy["headline"], font=font(83, True), spacing=5, fill=ink)
    d.text((76, 400), "Small delights. Thoughtfully chosen.", font=font(29), fill=ink)
    # Geometric gift illustration, not a photograph of the recommended product.
    d.ellipse((230, 493, 850, 1090), fill="#275B61" if variant == "A" else "#CFDBF5")
    d.ellipse((272, 985, 866, 1065), fill="#12353D" if variant == "A" else "#BBC9E6")
    d.polygon([(334, 713), (710, 658), (799, 739), (421, 800)], fill="#FAE2C1")
    d.polygon([(421, 800), (799, 739), (799, 995), (421, 1050)], fill="#E6AD7B")
    d.polygon([(334, 713), (421, 800), (421, 1050), (334, 961)], fill="#BD7E51")
    d.polygon([(564, 777), (626, 767), (626, 1020), (564, 1029)], fill=accent)
    d.polygon([(475, 692), (534, 683), (626, 767), (564, 777)], fill=accent)
    d.ellipse((439, 578, 584, 723), outline=accent, width=20)
    d.ellipse((572, 555, 708, 707), outline=accent, width=20)
    d.line((570, 701, 595, 643), fill=accent, width=20)
    d.ellipse((820, 521, 846, 547), fill=accent)
    d.line((245, 634, 245, 682), fill=accent, width=5)
    d.line((221, 658, 269, 658), fill=accent, width=5)
    d.rounded_rectangle((72, 1111, 1008, 1201), radius=45, fill=accent)
    cta_font = font(34, True)
    cta_width = d.textlength(copy["cta"], font=cta_font)
    d.text(((1080 - cta_width) / 2, 1136), copy["cta"], font=cta_font,
           fill="#163B42" if variant == "A" else "#FFFFFF")
    d.text((72, 1232), "Illustrative artwork | Fictional brand | Classroom concept", font=font(23), fill=ink)
    d.text((72, 1272), "No live offer or campaign. Product availability unverified.", font=font(21), fill=ink)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, optimize=True)
    return path
