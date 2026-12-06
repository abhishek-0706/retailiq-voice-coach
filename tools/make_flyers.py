"""Generate 3 FICTIONAL sample product flyers (PDF) for the RetailIQ Voice Coach prototype.

Brand and numbers are invented for demo purposes. Some details (country of origin,
complete amino-acid profile and customer support contacts) are deliberately NOT stated so the
"not supplied -> clarify" flow can be demonstrated.

Usage:  python tools/make_flyers.py
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph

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
    """Two-page brochure; original factual text stays on its original page."""
    from html import escape
    from reportlab.pdfgen import canvas
    from reportlab.lib.utils import ImageReader
    from reportlab.platypus import Paragraph
    width, height = A4
    ink = colors.HexColor("#173b31")
    muted = colors.HexColor("#52675c")
    accent = colors.HexColor(v["color"])
    paper = colors.HexColor("#f5f6ef")
    image = OUT.parent / "frontend" / "product-images" / f"{v['flavour'].lower()}-product.jpg"
    if not image.is_file():
        raise FileNotFoundError(f"Missing generated product photo: {image}")
    c = canvas.Canvas(str(OUT / v["file"]), pagesize=A4, pageCompression=1)
    c.setTitle(f"{PRODUCT} - {v['flavour']} | Fictional training brochure")
    c.setAuthor("Team EvolveX / fictional PureFuel brand")

    def para(text, x, top, w, size=10.5, leading=15, color=ink, bold=False):
        style = ParagraphStyle("copy", fontName="Helvetica-Bold" if bold else "Helvetica",
                               fontSize=size, leading=leading, textColor=color)
        p = Paragraph(text, style)
        _, h = p.wrap(w, height)
        p.drawOn(c, x, top-h)
        return top-h

    def text(value, x, y, size=10, color=ink, bold=False):
        c.setFillColor(color)
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        c.drawString(x, y, value)

    def section(title, lines, x, top, w):
        top = para(escape(title).upper(), x, top, w, size=10, leading=14, color=accent, bold=True)-10
        for line in lines:
            top = para(escape(line), x, top, w)-9
        return top-14

    def frame(page):
        c.setFillColor(colors.white); c.rect(0,0,width,height,fill=1,stroke=0)
        text("PureFuel",36,height-40,24,ink,True)
        text("PRODUCT FIELD GUIDE",36,height-58,8,muted,True)
        text("FICTIONAL PRODUCT / TRAINING SAMPLE",width-255,height-38,8,muted,True)
        c.setStrokeColor(colors.HexColor("#dbe4da"));c.line(36,height-75,width-36,height-75)
        c.line(36,39,width-36,39)
        text("RetailIQ Voice Coach  |  Team EvolveX",36,24,8,muted)
        text(f"Page {page} of 2",width-92,24,8,muted)

    frame(1)
    text(PRODUCT,36, height-104,11,muted,True)
    top = para("WHEY<br/>PROTEIN",36,height-125,215,size=37,leading=39,bold=True)-18
    top = para(escape(v["flavour"]).upper(),36,top,205,size=18,leading=24,color=accent,bold=True)-12
    para(escape(v["tagline"]),36,top,185,size=13,leading=19,color=muted)
    c.drawImage(ImageReader(str(image)),247,447,width=312,height=310,preserveAspectRatio=True,anchor="c",mask="auto")
    text(v["protein"],36,506,35,accent,True)
    text("PROTEIN PER SERVING",36,484,9,muted,True)
    text(f"{v['pack']} pack  /  {v['servings']} servings",36,462,10,ink)
    c.setFillColor(paper);c.roundRect(36,431,width-72,1,0,fill=1,stroke=0)
    left = section("Key features",COMMON_FEATURES,36,410,245)
    right = section(f"Why choose {v['flavour']}",v["benefits"],314,410,245)
    if min(left,right)<205:
        raise ValueError("Product story overlaps pricing")
    c.setFillColor(ink);c.roundRect(36,89,width-72,111,14,fill=1,stroke=0)
    text("PRICING AND LAUNCH OFFER",52,178,9,colors.HexColor("#c7e6d0"),True)
    para(escape(f"MRP: {v['mrp']} (inclusive of taxes) for {v['pack']} pack ({v['servings']} servings)."),52,165,width-104,size=12,leading=17,color=colors.white,bold=True)
    para(escape(v["offer"]),52,137,width-104,size=10.5,leading=15,color=colors.white)
    para("Illustrative AI-generated packaging. All brand and product data is fictional.",36,73,width-72,size=8,leading=11,color=muted)
    c.showPage()

    frame(2)
    para(escape(f"{PRODUCT} - {v['flavour']}"),36,height-99,width-72,size=23,leading=28,bold=True)
    text("THE DETAILS BEHIND THE CONVERSATION",36,height-143,9,muted,True)
    x,y,w=36,height-170,244
    y=para("NUTRITION FACTS (PER SERVING)",x,y,w,size=10,leading=14,color=accent,bold=True)-12
    rows=[("Serving size",v["serving"]),("Servings per pack",v["servings"]),("Protein",v["protein"]),("Energy",v["calories"]),("Carbohydrates",v["carbs"]),("of which sugars",v["sugar"]),("Total fat",v["fat"])]
    for label,value in rows:
        if label=="Protein":
            c.setFillColor(paper);c.roundRect(x-6,y-22,w+12,28,5,fill=1,stroke=0)
        text(label,x,y-12,10.5,ink,label=="Protein")
        c.setFont("Helvetica-Bold",10.5);c.setFillColor(ink);c.drawRightString(x+w,y-12,value)
        c.setStrokeColor(colors.HexColor("#dbe4da"));c.line(x,y-25,x+w,y-25)
        y-=30
    y-=18
    y=section("Ingredients",[v["ingredients"]],x,y,w)
    y=section("Digestive enzyme blend (per serving)",[" | ".join(f"{n}: {q}" for n,q in ENZYMES)],x,y,w)
    y=section("Allergen information",[v["allergens"]],x,y,w)
    right=section("How to use",[v["how"]],314,height-170,245)
    right=section("Shelf life, expiry and storage",SHELF_LIFE+["Store in a cool, dry place."],314,right,245)
    right=section("Returns, exchange and money-back policy",RETURN_POLICY,314,right,245)
    if min(y,right)<102:
        raise ValueError("Detail text overlaps footer")
    para("Dietary supplement. Not a substitute for a varied diet. Not intended for children under 18. "
         "Sample flyer created for a hackathon prototype; all brand and product data is fictional.",36,84,width-72,size=8,leading=11,color=muted)
    c.save()
    print("wrote",OUT/v["file"])


if __name__ == "__main__":
    for v in VARIANTS:
        build(v)
