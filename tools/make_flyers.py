"""Generate 3 FICTIONAL sample product flyers (PDF) for the RetailIQ Voice Coach prototype.

Brand and numbers are invented for demo purposes. Some details (shelf life after opening,
allergen cross-contact, return policy) are deliberately NOT stated so the
"not supplied -> clarify" flow can be demonstrated.

Usage:  python tools/make_flyers.py
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = Path(__file__).resolve().parent.parent / "flyers"
OUT.mkdir(exist_ok=True)

BRAND = "PureFuel"
PRODUCT = "PureFuel Whey Protein"

COMMON_FEATURES = [
    "Whey protein concentrate blend with added digestive enzymes",
    "Mixes in 10 seconds with a shaker, no clumps",
    "Made in an FSSAI-licensed facility",
    "No added sugar",
]

# Added per user request: shelf life, allergens, returns, enzyme breakdown (all fictional demo data).
SHELF_LIFE = [
    "Shelf life: 18 months from the date of manufacture when stored unopened.",
    "Manufacturing date and Best Before date are printed on the base of the pack.",
    "Once opened, use within 60 days and keep the lid tightly closed.",
]
RETURN_POLICY = [
    "Unopened, sealed packs can be returned or exchanged within 7 days of purchase with the original bill.",
    "Opened packs cannot be returned, except if the product is damaged or defective on receipt.",
    "Money-back guarantee: for an eligible return, the refund goes to the original payment method within 7 working days.",
]
ENZYMES = [
    ("Protease", "20 mg"),
    ("Amylase", "10 mg"),
    ("Lipase", "5 mg"),
    ("Lactase", "15 mg"),
]

VARIANTS = [
    {
        "file": "PureFuel_Whey_Matcha.pdf",
        "flavour": "Matcha",
        "color": "#4a7c3a",
        "tagline": "Calm focus. Clean protein.",
        "protein": "24 g",
        "calories": "118 kcal",
        "sugar": "0.8 g",
        "carbs": "3.1 g",
        "fat": "1.6 g",
        "serving": "32 g (1 scoop)",
        "servings": "31",
        "pack": "1 kg",
        "mrp": "Rs 3,299",
        "offer": "Launch offer: Rs 2,799 for the first 30 days after launch. Valid on 1 kg pack only.",
        "benefits": [
            "Ceremonial-grade matcha flavour with a mild green-tea taste",
            "Contains naturally occurring caffeine from matcha (about 30 mg per scoop)",
            "Suited for customers wanting a lighter, less sweet flavour",
        ],
        "allergens": "Contains milk (whey protein). Contains lactose: about 1.4 g per serving. "
                     "Not suitable for people with a milk allergy. People with lactose intolerance should check with a doctor.",
        "ingredients": "Whey protein concentrate, matcha powder, natural flavour, "
                       "digestive enzyme blend, sunflower lecithin, stevia.",
        "how": "Mix 1 scoop (32 g) in 250 ml of cold water or milk. Take once daily.",
    },
    {
        "file": "PureFuel_Whey_Unflavoured.pdf",
        "flavour": "Unflavoured",
        "color": "#555555",
        "tagline": "Just protein. Nothing else.",
        "protein": "25 g",
        "calories": "113 kcal",
        "sugar": "0.4 g",
        "carbs": "1.9 g",
        "fat": "1.4 g",
        "serving": "31 g (1 scoop)",
        "servings": "32",
        "pack": "1 kg",
        "mrp": "Rs 2,999",
        "offer": "Launch offer: Rs 2,499 for the first 30 days after launch. Valid on 1 kg pack only.",
        "benefits": [
            "No added flavour, sweetener or colour, so it blends into oats, curd or smoothies",
            "Highest protein per scoop in the PureFuel range",
            "Suited for customers who dislike sweet or artificial taste",
        ],
        "allergens": "Contains milk (whey protein). Contains lactose: about 1.2 g per serving. "
                     "Not suitable for people with a milk allergy. People with lactose intolerance should check with a doctor.",
        "ingredients": "Whey protein concentrate, digestive enzyme blend, sunflower lecithin.",
        "how": "Mix 1 scoop (31 g) in 250 ml of cold water or milk, or stir into food. Take once daily.",
    },
    {
        "file": "PureFuel_Whey_Hazelnut.pdf",
        "flavour": "Hazelnut",
        "color": "#8a5a2b",
        "tagline": "Dessert taste. Gym-ready protein.",
        "protein": "24 g",
        "calories": "121 kcal",
        "sugar": "1.2 g",
        "carbs": "3.6 g",
        "fat": "1.9 g",
        "serving": "33 g (1 scoop)",
        "servings": "30",
        "pack": "1 kg",
        "mrp": "Rs 3,199",
        "offer": "Launch offer: Rs 2,699 for the first 30 days after launch. Valid on 1 kg pack only.",
        "benefits": [
            "Roasted hazelnut flavour that tastes like a chocolate-nut shake",
            "Smooth, creamy texture even when mixed with water",
            "Suited for customers who want a sweeter, dessert-style flavour",
        ],
        "allergens": "Contains milk (whey protein) and tree nuts (hazelnut). Contains lactose: about 1.5 g per serving. "
                     "Not suitable for people with a milk or tree nut allergy. People with lactose intolerance should check with a doctor.",
        "ingredients": "Whey protein concentrate, hazelnut flavour (natural), cocoa powder, "
                       "digestive enzyme blend, sunflower lecithin, stevia.",
        "how": "Mix 1 scoop (33 g) in 250 ml of cold water or milk. Take once daily.",
    },
]


def build(v: dict) -> None:
    c = colors.HexColor(v["color"])
    h1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=26, textColor=c, leading=30)
    sub = ParagraphStyle("sub", fontName="Helvetica", fontSize=13, textColor=colors.HexColor("#333333"), leading=17)
    h2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=14, textColor=c, spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("body", fontName="Helvetica", fontSize=11, leading=15)
    small = ParagraphStyle("small", fontName="Helvetica-Oblique", fontSize=9, textColor=colors.grey, leading=12)

    doc = SimpleDocTemplate(
        str(OUT / v["file"]), pagesize=A4,
        leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
        title=f"{PRODUCT} - {v['flavour']}", author=BRAND,
    )
    s = []
    # ---- Page 1: product story ----
    s += [Paragraph(f"{PRODUCT}", h1), Paragraph(f"{v['flavour']} | {v['tagline']}", sub), Spacer(1, 8)]
    s.append(Paragraph("Key features", h2))
    for f in COMMON_FEATURES:
        s.append(Paragraph(f"&bull; {f}", body))
    s.append(Paragraph(f"Why choose {v['flavour']}", h2))
    for b in v["benefits"]:
        s.append(Paragraph(f"&bull; {b}", body))
    s.append(Paragraph("Pricing and offer", h2))
    s.append(Paragraph(f"MRP: {v['mrp']} (inclusive of taxes) for {v['pack']} pack ({v['servings']} servings).", body))
    s.append(Paragraph(v["offer"], body))
    s.append(Spacer(1, 14))
    s.append(Paragraph("Page 1 of 2", small))

    from reportlab.platypus import PageBreak
    s.append(PageBreak())

    # ---- Page 2: nutrition and usage ----
    s += [Paragraph(f"{PRODUCT} - {v['flavour']}", h1), Spacer(1, 6)]
    s.append(Paragraph("Nutrition facts (per serving)", h2))
    rows = [
        ["Serving size", v["serving"]],
        ["Servings per pack", v["servings"]],
        ["Protein", v["protein"]],
        ["Energy", v["calories"]],
        ["Carbohydrates", v["carbs"]],
        ["of which sugars", v["sugar"]],
        ["Total fat", v["fat"]],
    ]
    t = Table(rows, colWidths=[70 * mm, 60 * mm])
    t.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 11),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.lightgrey),
        ("BACKGROUND", (0, 2), (-1, 2), colors.HexColor("#f2f2f2")),
        ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
    ]))
    s.append(t)
    s.append(Paragraph("Ingredients", h2))
    s.append(Paragraph(v["ingredients"], body))
    s.append(Paragraph("Digestive enzyme blend (per serving)", h2))
    s.append(Paragraph(" | ".join(f"{n}: {q}" for n, q in ENZYMES), body))
    s.append(Paragraph("Allergen information", h2))
    s.append(Paragraph(v["allergens"], body))
    s.append(Paragraph("How to use", h2))
    s.append(Paragraph(v["how"], body))
    s.append(Paragraph("Shelf life, expiry and storage", h2))
    for line in SHELF_LIFE:
        s.append(Paragraph(f"&bull; {line}", body))
    s.append(Paragraph("&bull; Store in a cool, dry place.", body))
    s.append(Paragraph("Returns, exchange and money-back policy", h2))
    for line in RETURN_POLICY:
        s.append(Paragraph(f"&bull; {line}", body))
    s.append(Spacer(1, 10))
    s.append(Paragraph(
        "Dietary supplement. Not a substitute for a varied diet. Not intended for children under 18. "
        "Sample flyer created for a hackathon prototype; all brand and product data is fictional.", small))
    s.append(Paragraph("Page 2 of 2", small))
    doc.build(s)
    print("wrote", OUT / v["file"])


if __name__ == "__main__":
    for v in VARIANTS:
        build(v)
