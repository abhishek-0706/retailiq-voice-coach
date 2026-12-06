"""Generate the prototype PDF in the supplied reference style and section order."""
import json,textwrap
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/"docs/submission";OUT.mkdir(parents=True,exist_ok=True)
FONT="Helvetica";BOLD="Helvetica-Bold"
if Path("C:/Windows/Fonts/arial.ttf").exists():
 pdfmetrics.registerFont(TTFont("DeckArial","C:/Windows/Fonts/arial.ttf"));pdfmetrics.registerFont(TTFont("DeckBold","C:/Windows/Fonts/arialbd.ttf"));FONT="DeckArial";BOLD="DeckBold"
NAVY="#102B50";BLUE="#1665D8";GRAY="#526174";LIGHT="#F1F5FB";GREEN="#137C66"
c=canvas.Canvas(str(OUT/"EvolveX_RetailIQ_Prototype_Deck.pdf"),pagesize=(960,540))
c.setTitle("RetailIQ Voice Coach | Team EvolveX | Prototype Submission")
number=0;overflows=[]

def text(x,y,w,h,value,size=16,color=GRAY,bold=False):
 font=BOLD if bold else FONT;ls=[]
 for paragraph in value.split("\n"):
  line=""
  for word in paragraph.split():
   attempt=(line+" "+word).strip()
   if line and pdfmetrics.stringWidth(attempt,font,size)>w:ls.append(line);line=word
   else:line=attempt
  ls.append(line)
 if len(ls)*size*1.25>h+3:overflows.append((number,value[:35],len(ls)*size*1.25,h))
 c.setFillColor(color);c.setFont(font,size)
 for i,line in enumerate(ls):c.drawString(x,540-y-size-i*size*1.25,line)


def box(x,y,w,h,color=LIGHT):
 c.setFillColor(color);c.rect(x,540-y-h,w,h,fill=1,stroke=0)


def start(section,title,sub):
 global number
 if number:c.showPage()
 number+=1
 c.drawImage(str(ROOT/"docs/assets/reference-background.jpg"),0,0,960,540)
 text(38,76,884,18,f"{number:02d} / {section.upper()}",10,BLUE,True)
 text(38,103,884,64,title,27,NAVY,True)
 text(38,174,884,45,sub,14,GRAY)
 text(38,522,884,14,f"RETAILIQ VOICE COACH | TEAM EVOLVEX | PROTOTYPE                                      {number:02d} / 12",8,GRAY)


def card(x,w,title,body,y=235,h=211,size=15):
 box(x,y,w,h);box(x,y,4,h,BLUE)
 text(x+16,y+14,w-30,36,title,18,BLUE,True)
 text(x+16,y+61,w-32,h-69,body,size,GRAY)


def band(value):
 box(38,466,884,40,"#E8F3EF");text(50,476,860,25,value,12,GREEN,True)

start("Team / problem / leader","RetailIQ Voice Coach","Approved product knowledge. Regional-language practice. Action with human oversight.")
text(38,235,505,75,"Prepare for the pitch. Assist at the counter.",27,NAVY,True)
text(38,335,520,89,"Problem: frontline associates need accurate product answers, local-language practice and a clear route to a manager when launch material cannot answer a customer question.",17,GRAY)
box(603,231,319,221)
text(621,246,280,27,"TEAM EVOLVEX",21,BLUE,True)
c.drawImage(str(ROOT/"docs/brand/EvolveX_Final_Logo.png"),836,540-244-70,70,70,mask="auto")
text(621,291,280,20,"TEAM LEADER",10,GRAY,True);text(621,313,280,25,"Abhishek Agarwal",18,NAVY,True)
text(621,364,280,20,"TEAM MEMBER",10,GRAY,True);text(621,386,280,25,"Faizan Hussain Khan",18,NAVY,True)
band("Challenge: Customer & Frontline Voice Agents | Target: retail associates in store-counter and launch-training settings")

start("Brief about the prototype","One approved flyer, two connected voice experiences.","A working browser prototype using native Gemini voice, source-linked tools and a local CRM adapter.")
card(38,278,"Review product truth","Upload PDF/image flyers. Gemini extracts facts, exact quotes and page references. A trainer edits and approves the fact pack before voice use.")
card(341,278,"Practise and improve","Role-play a customer in a chosen language. Get claim-level coaching against the session's original fact pack, then retry with a focused goal.")
card(644,278,"Assist and act","Ask a live product question. Retrieve evidence, clarify missing information and create a manager-handoff draft through a backend tool.")
band("The associate confirms each handoff; a manager records the reviewed response. No unsupported product promise is required.")

start("Opportunity / differentiation / USP","Close the gap between launch content and store conversations.","Regional-language access matters most when associates must explain unfamiliar products under time pressure.")
card(38,278,"Source-grounded","Exact flyer quotes and pages travel with facts. Session snapshots keep later coaching tied to the product knowledge used during that conversation.")
card(341,278,"Practice to action","The same reviewed knowledge supports role-play and a live copilot. Voice tool calls produce visible, persistent clarification records.")
card(644,278,"Human control","Unknown details are clarified rather than invented. Draft -> associate confirmation -> manager response makes the decision path explicit.")
band("Reusable across product launches and store teams; the current demo uses fictional nutritional-product flyers.")

start("Implemented features","A complete, reviewable prototype loop.","English, Hindi and Tamil are initial pilot choices; four additional Indic-language options are marked beta.")
features=[("Flyer upload","PDF, PNG, JPEG; 5 MB limit"),("Trainer review","Editable facts, quotes, page citations"),("Native voice","Turn-taking, transcription, interruption"),("Grounded tools","Product evidence and clarification drafts"),("Readiness records","Associate-specific attempts; CSV/JSON/xAPI"),("Usage and tests","Explicit cost assumptions; noise replay kit")]
for i,(title,body) in enumerate(features):
 x=38+(i%3)*303;y=234+(i//3)*116
 box(x,y,278,103);text(x+15,y+12,248,25,title,17,BLUE,True);text(x+15,y+48,248,48,body,14,GRAY)
band("Readiness is formative and flagged for trainer review; completing a session does not certify competence.")

start("Process flow / use case","Spoken intent -> approved evidence -> confirmed action.","Example: an associate asks an unstated country-of-origin question while helping a customer.")
steps=[("1. Speak","Ask by voice in a familiar language"),("2. Retrieve","Tool reads reviewed facts + source quotes"),("3. Clarify","Explain the evidence or the information gap"),("4. Act","Create a clarification draft after agreement")]
for i,(title,body) in enumerate(steps):card(38+i*225,209,title,body,y=234,h=139,size=14)
card(38,426,"5. Associate confirms","Move the draft into the manager queue.",y=393,h=105,size=14)
card(489,433,"6. Manager resolves","Record a reviewed response. Save a traceable record.",y=393,h=105,size=14)

start("Prototype screens / mock diagrams","Source review and voice practice in one interface.","Actual browser screenshots are included in the repository; the demo shows the live interaction and manager handoff.")
for x,name,label in [(38,"04-voice-studio.png","Native voice and live transcript"),(489,"05-human-handoff.png","Confirmed manager handoff")]:
 text(x,226,426,24,label,14,BLUE,True)
 c.drawImage(str(ROOT/"docs/screenshots"/name),x,540-258-230,426,230,preserveAspectRatio=True,anchor="c")

start("Architecture","A native voice relay with evidence and action tools.","Cloud Run and Cloud Storage with Vertex AI; runtime service-account authentication, no hosted API key.")
card(38,262,"Browser","Web Audio / PCM worklet\nMic, speaker and transcript\nFact review and source PDF\nLatency and handoff controls",y=234,h=171,size=14)
card(341,278,"FastAPI backend","Approved product retrieval\nSession fact-pack snapshots\nClarification ticket adapter\nReadiness and usage exports",y=234,h=171,size=14)
card(661,261,"Gemini APIs","Gemini Live: native voice and tool calls\nGemini 4 Argon: PDF understanding\nGemini 3.8 Flash LOW: grounded feedback",y=234,h=171,size=14)
box(38,425,884,70);text(52,437,855,52,"Runtime storage: versioned facts, session transcripts and manager tickets. Hosted as one Cloud Run service with a private Cloud Storage data volume. External LMS/CRM delivery uses the exported integration contract.",14,GRAY)

start("Technologies used","A small stack centred on native Gemini voice.","The checked-in application is runnable locally and includes a Dockerfile, pinned dependencies and CI.")
card(38,426,"AI and interaction","Gemini 3.8 Live on Vertex AI: voice, barge-in, transcripts and function calls.\nGemini 4 Argon: flyer extraction.\nGemini 3.8 Flash LOW: claim-level coaching.\nSeven language options from one configuration table.",size=15)
card(489,433,"Application and delivery","Python / FastAPI / Pydantic\nJavaScript / Web Audio / AudioWorklet\nAtomic JSON demo adapters\nDocker / Google Cloud Run deployment configuration\npytest / Chrome browser checks / GitHub Actions",size=15)
band("Current app: Flash LOW coaching. Video was recorded earlier with Argon coaching; source facts and live voice flow are unchanged.")

start("Gemini integration / agent design","Tools connect voice to product truth and a real backend action.","Prototype uses Gemini Live through Vertex AI; Gemini Enterprise agent registration remains an extension.")
card(38,278,"Product evidence tool","retrieve_product_evidence returns reviewed facts, exact source quotes, pages and the source revision. The complete small fact pack avoids missing a relevant policy clause.",size=14)
card(341,278,"Clarification action","raise_clarification_ticket creates a persistent draft in the local CRM adapter. It returns a real ticket ID; user confirmation gates manager handoff.",size=14)
card(644,278,"State and controls","Practice and assist roles are separate. Fact edits revoke approval. Source snapshots and validated citations support reliable feedback. Vertex calls use service-account authentication.",size=14)
band("Enterprise agent registration and external vendor connectors are not presented as already deployed integrations.")

start("Estimated implementation cost","$0.0285 model cost per practice: an explicit planning scenario.","Vertex rates, 6 December 2026; Flash introductory rates end 31 December. Planning assumptions, not an invoice.")
card(38,278,"Voice assumptions","90 seconds input audio: $0.0075\n45 seconds output audio: $0.0135\n2,000 input text tokens + 300 output tokens: $0.00285",size=15)
card(341,278,"Feedback and refresh","Feedback: 2,500 input / 600 output tokens = $0.004125.\nFlyer extraction: $0.0280 once, amortized across 50 practices = $0.000560.",size=15)
card(644,278,"Scale and value","Model estimate: $28.54 per 1,000 practices.\nMeasure trainer time, preparation effort and supported claims against manual flyer study before claiming ROI.",size=15)
band("Excludes hosting, taxes, retries, additional context billing, Enterprise licences and external integration charges.")

start("Additional: tests / impact / next phase","Test evidence covers the working flow and its limits.","Evidence files are public; synthetic inputs, assumptions and remaining field work are labelled.")
card(38,278,"Verified flows","39 tests + desktop/mobile checks.\nVertex voice, extraction and feedback.\n1 labelled interruption; resolved ticket.\nPTT (5 demo samples): 1.10-1.87 s.\nMedian: 1.44 s.\nRelease -> scheduled browser playback.\nNot a field or speaker benchmark.",size=13)
card(341,278,"Controlled noise","Recorded-store replay; synthetic speech.\nClean / 10 / 0 dB: all returned audio.\n1.143 / 1.226 / 1.552 s.\nActivity-end -> first returned audio.\nOne observation per condition;\nnot a real-store participant test.",size=13)
card(644,278,"Readiness and pilot","Associate/product/language attempts and CSV/JSON/xAPI exports.\nNext: consented real-store audio, fluent code-switching review and a customer LMS/CRM connection.",size=14)
band("No real-store pass rate, guaranteed sub-second latency, conversion uplift or trainer time-saving result is claimed.")

start("Demo / repository / team","RetailIQ Voice Coach | Team EvolveX","Abhishek Agarwal and Faizan Hussain Khan")
text(38,236,884,60,"Accurate product knowledge, practical voice coaching and a human-confirmed action path.",24,NAVY,True)
deployment_file=ROOT/"docs/deployment.json"
working_url=json.loads(deployment_file.read_text(encoding="utf-8")).get("url") if deployment_file.exists() else None
links=[("Public source and validation evidence","https://github.com/abhishek-0706/retailiq-voice-coach"),("Demo video","https://github.com/abhishek-0706/retailiq-voice-coach/blob/main/docs/demo/RetailIQ_EvolveX_Demo.mp4"),("Gemini Live API","https://aistudio.google.com/docs/live-api"),("Published pricing baseline","https://cloud.google.com/vertex-ai/generative-ai/pricing")]
if working_url:
 links=[("Working prototype",working_url),("Demo video",working_url+"/demo.html"),("Public repository and validation",links[0][1]),("Technical references and cost model",links[-1][1])]
for i,(label,url) in enumerate(links):
 y=326+i*34;text(38,y,884,27,label+" (click to open)",15,BLUE,True);c.linkURL(url,(38,540-y-25,922,540-y),relative=0)
c.save()
assert number==12
assert not overflows,overflows
import pypdfium2 as pdfium
doc=pdfium.PdfDocument(str(OUT/"EvolveX_RetailIQ_Prototype_Deck.pdf"));sheet=Image.new("RGB",(1440,1176),"#dce2eb")
for i,page in enumerate(doc):
 sheet.paste(page.render(scale=.5).to_pil().convert("RGB"),((i%3)*480,(i//3)*294+20))
 ImageDraw.Draw(sheet).text(((i%3)*480+8,(i//3)*294+4),f"Slide {i+1}",fill="black")
sheet.save(OUT/"EvolveX_RetailIQ_Prototype_Preview.jpg",quality=88)
print("PASS: 12 slides, no content overflow, PDF bytes",(OUT/"EvolveX_RetailIQ_Prototype_Deck.pdf").stat().st_size)
