"""Build the plain-language TrialBridge user guide."""
from pathlib import Path
from xml.sax.saxutils import escape
import json

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Flowable
)
from src.config import ROOT

INK=colors.HexColor("#172032")
MUTED=colors.HexColor("#536174")
PURPLE=colors.HexColor("#6C28D9")
TEAL=colors.HexColor("#086B70")
PALE=colors.HexColor("#F2F0FA")
LINE=colors.HexColor("#DBDFE8")
AMBER=colors.HexColor("#FFF2D8")
WIDTH=A4[0]-96
BODY="Helvetica"
BOLD="Helvetica-Bold"
font_dir=Path("C:/Windows/Fonts")
if (font_dir/"arial.ttf").exists():
    pdfmetrics.registerFont(TTFont("GuideSans",str(font_dir/"arial.ttf")))
    pdfmetrics.registerFont(TTFont("GuideSansBold",str(font_dir/"arialbd.ttf")))
    BODY,BOLD="GuideSans","GuideSansBold"
pdfmetrics.registerFontFamily(BODY,normal=BODY,bold=BOLD,italic=BODY,boldItalic=BOLD)
styles={
    "title":ParagraphStyle("title",fontName=BOLD,fontSize=25,leading=30,textColor=INK,spaceAfter=15),
    "sub":ParagraphStyle("sub",fontName=BOLD,fontSize=13,leading=18,textColor=TEAL,spaceBefore=12,spaceAfter=7),
    "body":ParagraphStyle("body",fontName=BODY,fontSize=11.2,leading=16,textColor=INK,spaceAfter=9),
    "small":ParagraphStyle("small",fontName=BODY,fontSize=9.2,leading=13,textColor=MUTED,spaceAfter=7),
    "table":ParagraphStyle("table",fontName=BODY,fontSize=10.2,leading=14,textColor=INK),
    "thead":ParagraphStyle("thead",fontName=BOLD,fontSize=10,leading=14,textColor=colors.white),
    "code":ParagraphStyle("code",fontName="Courier",fontSize=8.8,leading=13,textColor=INK,spaceAfter=5),
}
def p(text,kind="body"):
    return Paragraph(text,styles[kind])
def heading(number,title):
    return [p(f"TRIALBRIDGE USER GUIDE  /  {number}", "small"),p(title,"title")]
def bullets(items):
    return [p("- "+item) for item in items]
def callout(title,text,color=PALE):
    table=Table([[p("<b>"+title+"</b>")],[p(text)]],colWidths=[WIDTH-24])
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),color),("BOX",(0,0),(-1,-1),.5,LINE),
                               ("LEFTPADDING",(0,0),(-1,-1),12),("RIGHTPADDING",(0,0),(-1,-1),12),
                               ("TOPPADDING",(0,0),(-1,0),9),("BOTTOMPADDING",(0,-1),(-1,-1),7)]))
    return table
def grid(headers,rows,widths):
    table=Table([[p(escape(x),"thead") for x in headers]]+
                [[p(escape(str(x)),"table") for x in row] for row in rows],
                colWidths=widths,repeatRows=1,hAlign="LEFT")
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),TEAL),
                              ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F5F7FA")]),
                              ("VALIGN",(0,0),(-1,-1),"TOP"),
                              ("LEFTPADDING",(0,0),(-1,-1),9),("RIGHTPADDING",(0,0),(-1,-1),9),
                              ("TOPPADDING",(0,0),(-1,-1),8),("BOTTOMPADDING",(0,0),(-1,-1),8),
                              ("LINEBELOW",(0,0),(-1,-1),.4,LINE)]))
    return table
class Flow(Flowable):
    def __init__(self,labels):
        super().__init__()
        self.labels=labels
        self.width=WIDTH
        self.height=len(labels)*36-8
    def draw(self):
        c=self.canv
        for index,label in enumerate(self.labels):
            y=self.height-28-index*36
            c.setFillColor(PALE)
            c.setStrokeColor(LINE)
            c.roundRect(45,y,self.width-90,28,6,stroke=1,fill=1)
            c.setFont(BOLD,10.5)
            c.setFillColor(INK)
            c.drawCentredString(self.width/2,y+9,label)
            if index<len(self.labels)-1:
                c.setStrokeColor(TEAL)
                c.line(self.width/2,y,self.width/2,y-7)
                c.line(self.width/2,y-7,self.width/2-3,y-3)
                c.line(self.width/2,y-7,self.width/2+3,y-3)

def footer(canvas,doc):
    canvas.saveState()
    canvas.setFont(BOLD,10)
    canvas.setFillColor(PURPLE)
    canvas.drawString(48,A4[1]-31,"TrialBridge")
    canvas.setFont(BODY,8)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(A4[0]-48,A4[1]-31,"Simple user guide  |  11 Dec 2026")
    canvas.setStrokeColor(LINE)
    canvas.line(48,39,A4[0]-48,39)
    canvas.drawString(48,25,"Synthetic patient records. A coordinator reviews every decision.")
    canvas.drawRightString(A4[0]-48,25,f"{doc.page} / 9")
    canvas.restoreState()

def pages():
    data=json.loads((ROOT/"data/patients.json").read_text(encoding="utf-8"))
    count=len(data)
    documents=sum(len(row["documents"]) for row in data)
    pages=[]
    pages.append(heading("START HERE","What TrialBridge does")+[
        p("TrialBridge helps a clinical trial coordinator find studies worth reviewing for a patient and decide what information to collect next."),
        p("The coordinator would otherwise read many medical documents and compare them with long study rules. TrialBridge brings the requirement and its supporting evidence together."),
        grid(["Term","Plain meaning"],[
            ["Patient chart","A person's medical folder, including notes, scans, laboratory results and treatment history."],
            ["Clinical trial","A research study. Each study sets conditions for who can take part."],
            ["Trial requirement","One of those conditions, such as an age limit or a particular diagnosis."],
        ],[125,WIDTH-125]),
        p("The everyday flow","sub"),
        Flow(["1  Choose a synthetic patient","2  Read their medical folder","3  Fetch live trials and run the checks","4  Review the explained shortlist","5  Collect missing information","6  Record the coordinator's decision"]),
        Spacer(1,10),
        callout("Three things to remember","Patient records are invented examples. Trial records are fetched live by default. The coordinator confirms what happens next."),
    ])
    pages.append(heading("STEPS 1 AND 2","Open the app and read a chart")+[
        p('Open <link href="http://127.0.0.1:5173/" color="#6C28D9">http://127.0.0.1:5173/</link> on the computer running TrialBridge. If it is not running, use the startup instructions on page 9.'),
        p("Choose a patient","sub"),
        *bullets([
            "From Overview, select <b>Start a new live screening</b>, or open <b>Screening</b> in the left menu.",
            f"The library contains <b>{count} synthetic patients across nine conditions</b>. It initially shows one starting case per condition.",
            "Use <b>Condition</b>, <b>Situation</b> or the search box. Select <b>Browse all 32 patients</b> to see the full library.",
            "Select <b>Read chart for</b> the patient you want. P-001 is the treatment-history conflict example.",
        ]),
        p("Read the chart","sub"),
        p("The timeline lists dated medical documents. Highlighted text supports a recorded fact. The badges show information that needs attention."),
        grid(["Flag","What to check"],[
            ["Conflicting notes","Two records give different values. Review their dates, sources and context."],
            ["Older result","The observation falls outside the prototype's freshness window. A newer record may be needed."],
            ["Unit problem","The result uses a unit that cannot be compared directly with the supported requirement."],
        ],[125,WIDTH-125]),
        Spacer(1,12),
        callout("Choose the source","Keep <b>Live ClinicalTrials.gov</b> selected for current recruiting studies. <b>Rules only</b> controls how checks are evaluated and works without an AI key."),
        p("The saved registry capture option is available for an offline demonstration. Its source is labelled as saved data.","small"),
    ])
    pages.append(heading("STEP 3","Run a new screening")+[
        p("Select <b>Fetch live trials and start new screening</b>. The app requests up to eight recruiting studies for the selected condition, then compares the chart with their requirements."),
        p("How to tell what you are watching","sub"),
        grid(["On-screen label","What it means"],[
            ["READY FOR A NEW RUN","The current patient has not been screened in this new attempt yet."],
            ["SCREENING NOW","The request is running. The app is retrieving studies or checking the chart."],
            ["NEW RUN COMPLETE","This new screening has finished. Check its run ID, start time and registry retrieval time."],
            ["RECORDED REPLAY","You opened events saved from a completed run. The banner identifies the run and when it was recorded."],
            ["Saved registry capture","The input study records came from a previously downloaded copy. A new check run can still use this older input."],
        ],[150,WIDTH-150]),
        p("Read the events","sub"),
        p("Study cards appear as records are loaded. The explanation panel shows the requirement, the documents found, quote verification and the result when those events are available."),
        *bullets([
            "<b>Pause and explain</b> pauses your view. The screening can continue in the background.",
            "<b>Next event</b> advances through received or recorded steps.",
            "<b>View shortlist</b> opens the finished results.",
            "<b>Open recorded replay</b> opens the completed run's saved steps.",
        ]),
        callout("Use the receipt","The run ID is like a receipt number. The retrieval time tells you when trial records were downloaded. The start time tells you when that run began checking them."),
    ])
    pages.append(heading("STEP 4","Understand each result")+[
        p("Open <b>View shortlist</b>, then <b>Open evidence</b> on a study. The outcome, top reason and ranking explanation tell you why it appears there."),
        p("One requirement at a time","sub"),
        grid(["Requirement and chart evidence","Check result"],[
            ["Study requires age 18 or older. Chart records age 52.","Met"],
            ["Study requires HER2-positive disease. Chart explicitly records HER2-negative disease.","Not met"],
            ["Study asks about previous treatment. The relevant treatment record is missing.","Unknown / needs information"],
        ],[WIDTH-130,130]),
        p("The app checks whether both quoted sentences exist exactly in their sources. An unsupported quote is suppressed. A quote existing in a document still needs a correct interpretation."),
        p("The whole-study status","sub"),
        grid(["Status","Meaning"],[
            ["Ready for review","Every recorded chart-checkable requirement is met. Coordinator and visit confirmations are still required."],
            ["Needs information","Some chart checks are unresolved and no verified global failure has screened the study out."],
            ["Screened out","A verified requirement applying to the whole study fails."],
        ],[130,WIDTH-130]),
        p("Expand a criterion row to read the registry quote and the patient quote inside their full documents. Decision path points to decisive checks. The suppressed-evidence demonstration shows a rejected proposed quote."),
        callout("Counts and later confirmations","<b>Checked from chart</b> counts answered chart checks. Consent, agreements and administrative context are grouped under <b>Confirmed later at the screening visit</b>. Counts describe work completed. Eligibility requires human review."),
        p("Some requirements apply only to a particular study group. Ambiguous group rules stay open for review.","small"),
    ])
    pages.append(heading("STEPS 5 AND 6","Find the next record and decide")+[
        p("What to collect next","sub"),
        p("Open <b>What to collect next</b> or <b>Lookup planner</b>. The worklist groups missing information across the studies in your run. Select a fact to filter the shortlist to affected studies. A last-blocker badge highlights a study with one recorded gap left."),
        p("The P-001 treatment-history example","sub"),
        p("Two notes describe the same abemaciclib plus letrozole treatment course differently. One calls it adjuvant treatment, usually given after primary treatment such as surgery. Another calls it treatment in the metastatic setting, after cancer has spread."),
        Flow(["Two notes disagree about one treatment course","Reveal Medication administration record","Confirm this source","If metastatic, inspect Progression assessment"]),
        *bullets([
            "Open <b>Medication administration record</b>, then <b>Confirm this source</b>.",
            "Follow the highlighted branch and read the recommended next record.",
            "Use <b>Reset replay</b> to explore the authored example again.",
        ]),
        callout("Know the scope","This planner demonstration is labelled P-001 and uses authored scenarios for two selected trial checks. The missing-information worklist above it comes from your screening run.",AMBER),
        p("Record the coordinator decision","sub"),
        p("Open a study's evidence, read the decisive sources and add a Review note. Choose <b>Accept for review</b>, <b>Reject</b>, <b>Flag for clinician</b> or <b>Save comment</b>. Review log records the action with the run and source versions."),
        p("Accept for review means the team should examine the study further. Participant enrolment requires the study team's formal process.","small"),
    ])
    pages.append(heading("PATIENT EXAMPLES","Try different kinds of cases")+[
        p(f"The current library has {count} synthetic patients and {documents} dated documents. These starting cases show different conditions and information problems."),
        grid(["Condition","Try","What to look for"],[
            ["Breast cancer","P-001 / P-017","Compare a conflicting treatment history with two clearly separated treatment courses."],
            ["Type 2 diabetes","P-005","For NCT05770687, the included example has seven chart checks met."],
            ["Asthma","P-010","A breathing result uses litres where a percentage is needed."],
            ["Lung cancer","P-021","The biopsy is available and the molecular addendum is missing."],
            ["Colorectal cancer","P-024","An older renal result needs a date and freshness check."],
            ["Rheumatoid arthritis","P-026","Two notes record different doses for the same medication course."],
            ["Chronic kidney disease","P-027 / P-028","Compare repeat dated results, or inspect a mismatched imported unit."],
            ["Heart failure","P-029","A recent heart scan is available while medication details are incomplete."],
            ["Migraine","P-031 / P-032","Compare a chart with a headache diary against one where it is missing."],
        ],[125,85,WIDTH-210]),
        callout("Live results can change","The library stories describe the synthetic records. The studies returned, their order and their requirements can change with live registry updates. An example patient is not a promise of eligibility."),
        p("Within conditions, use Situation to find age limits, older results, missing records, recent tests or separately documented courses of the same drug.","small"),
    ])
    pages.append(heading("OTHER SCREENS","Use the supporting tools")+[
        grid(["Screen or control","How to use it"],[
            ["Reviewer mode","Enter the reviewer name. Choose pair labels, criterion interpretation or reference relevance. Read the source material, choose an assessment and save a reason. Pair labelling hides the assistant's verdict."],
            ["Timed session","Enter the reviewer name and start a paired session. Complete the same study set in the manual and assisted passes. Trial order and first-pass mode are randomized. Both passes must finish before paired timing is saved."],
            ["Performance","Read measured results with their sample sizes. Unmeasured values need reviewer observations. Inspect disagreements and their error categories."],
            ["Review log","Select the patient and inspect saved coordinator decisions, comments and dates."],
            ["Registry recheck","After screening, select a study and Compare with current record. The app checks current registry text and status against the study version used for comparison."],
            ["Print report","From a completed shortlist, print the patient summary. It includes the source and run details."],
            ["Theme and search","Use the moon/sun control for light or dark mode. Ctrl+K opens navigation search. P toggles presentation mode."],
        ],[130,WIDTH-130]),
        Spacer(1,12),
        callout("Evaluation data","Reviewer and timed-session tools use versioned saved cases so comparisons can be repeated. The primary screening flow retrieves live trial records by default."),
        p("Saving a human label or timing is a real observation. Leave missing measurements blank until someone performs the review.","small"),
    ])
    pages.append(heading("BEHIND THE SCREEN","What checks the evidence?")+[
        grid(["Role","What it does"],[
            ["Code","Recognizes supported requirements, compares verified chart values, checks exact quotations, ranks studies and plans the bounded lookup example."],
            ["Optional AI","Can propose interpretations and cited evidence for harder requirements when a provider key is configured. The application validates outputs and keeps a deterministic fallback."],
            ["Human","Confirms conflicting evidence, interprets difficult medical requirements and decides which studies proceed to further review."],
        ],[110,WIDTH-110]),
        p("Why a check stays unknown","sub"),
        p("Missing history, unclear study groups, conflicting observations, old results and incompatible units can all prevent a supported answer. A clear medical condition can also require more detailed interpretation than the rules currently support."),
        p("For the prototype, HbA1c observations use a 90-day freshness window. Other supported numeric tests use 30 days. Protocol-specific timing still needs review."),
        p("Read the development numbers with their scope","sub"),
        grid(["Observation","What was measured"],[
            ["10 to 94 verified lines","Historical comparison across the original ten synthetic charts, after expanding both rules and chart content."],
            ["19 of 36 retrieval hits","The expected document appeared among the top three keyword results on 36 authored queries."],
            ["16 versus 8 settled checks","Adaptive versus fixed-order lookup over eight authored scenarios, two checks per scenario and two lookups."],
            ["42 of 42 authored expectations","Agreement on selected synthetic key-fit and numeric examples."],
            ["Clinical accuracy and time saved","Awaiting independent labels and paired human review sessions."],
        ],[145,WIDTH-145]),
        p("These scoped development observations have their own denominators. Independent clinical performance requires the reviewer study.","small"),
    ])
    pages.append(heading("STARTUP AND HELP","Run the app on your computer")+[
        p("For a first setup, install Git, Python 3.11 and Node.js 22.12 or newer. Initial dependency installation and live registry retrieval require an internet connection."),
        p("Windows PowerShell","sub"),
        p("Run these commands from the folder where you want the project."),
        callout("Copy these commands",
            "<font name='Courier' size='8.5'>git clone https://github.com/sohailkhanzz/openai-hackathon.git<br/>"
            "cd openai-hackathon<br/>"
            "py -3.11 -m venv .venv<br/>"
            ".\\.venv\\Scripts\\python.exe -m pip install -r requirements-web.txt<br/>"
            ".\\.venv\\Scripts\\python.exe -m scripts.start_workspace</font>"),
        p("On macOS or Linux, clone and enter the same project folder. Create the environment with <font name='Courier'>python3.11 -m venv .venv</font>. Use <font name='Courier'>.venv/bin/python</font> in the install and launcher commands."),
        p("For later starts, run only the launcher command from the repository folder. It installs frontend packages on first use. Keep its terminal open while using the app. Open http://127.0.0.1:5173/ in the browser."),
        p("If something stops","sub"),
        *bullets([
            "<b>Registry error</b> - Read the status message. Use Retry screening, or Back to chart to choose the saved capture for an offline demonstration.",
            "<b>No page loads</b> - Check that the launcher is running and that you opened the displayed local address.",
            "<b>No AI key</b> - Leave Rules only selected. Live trial retrieval still works.",
            "<b>Old backend behavior</b> - Restart the running API after pulling code changes. A browser refresh updates the page.",
            "<b>Port already in use</b> - Close the conflicting app or launch with --port 5174, then open that port.",
        ]),
        p("Full setup and Codex handoff","sub"),
        p('<link href="https://github.com/sohailkhanzz/openai-hackathon/blob/main/docs/SETUP.md" color="#6C28D9">Open the setup guide on GitHub</link><br/><link href="https://github.com/sohailkhanzz/openai-hackathon/blob/main/docs/CODEX_HANDOFF.md" color="#6C28D9">Open the Codex handoff on GitHub</link>'),
    ])
    return pages

def main():
    output=ROOT/"output/pdf/trialbridge-user-guide.pdf"
    output.parent.mkdir(parents=True,exist_ok=True)
    content=[]
    for index,page in enumerate(pages()):
        if index:
            content.append(PageBreak())
        content.extend(page)
    doc=SimpleDocTemplate(str(output),pagesize=A4,leftMargin=48,rightMargin=48,topMargin=54,bottomMargin=53,
                          title="TrialBridge - Simple user guide",author="TrialBridge project team")
    doc.build(content,onFirstPage=footer,onLaterPages=footer)
    print(output)

if __name__=="__main__":
    main()
