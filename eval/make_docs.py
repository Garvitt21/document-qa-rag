"""Builds the three sample PDFs the eval runs against. One paragraph per page, so page numbers are known."""
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import simpleSplit

DOCS = {
    "northwind_handbook.pdf": [
        "Northwind Labs Employee Handbook. Welcome. Northwind Labs was founded in 2014 in Pune and now has 212 employees across three offices: Pune, Bengaluru and Lisbon. Core working hours are 10:30 to 16:30 local time, and everyone is expected to be reachable during that window. Outside it, people are free to schedule their own day. The handbook is reviewed every January by the people team and any changes are announced in the all-hands meeting held on the first Monday of the month.",
        "Leave policy. Full-time employees receive 24 days of paid annual leave per calendar year, plus 10 public holidays. Up to 8 unused leave days can be carried over into the next year; anything beyond that expires on 31 March. Sick leave is separate and unlimited with a doctor's note after three consecutive days. New parents receive 18 weeks of fully paid parental leave regardless of gender, and the leave can be split into two blocks within the first year.",
        "Remote work and equipment. Employees may work remotely up to three days per week without approval. Fully remote arrangements need sign-off from a director. Every new hire gets a laptop of their choice up to 2,200 euros, and a one-time home office stipend of 400 euros. Laptops are replaced every four years. Lost or stolen equipment must be reported to the IT desk within 24 hours so that the device can be wiped remotely.",
        "Expenses and travel. Flights under six hours must be booked in economy class. Hotel stays are capped at 140 euros per night in Europe and 110 euros per night in India. Meals while travelling are reimbursed up to 35 euros per day with receipts. Expense claims must be submitted within 30 days through the Ledgerly tool and are paid in the next monthly payroll run. Client entertainment needs prior approval from a team lead.",
    ],
    "hydroponics_guide.pdf": [
        "Hydroponics Starter Guide, chapter one: why grow without soil. In a hydroponic system the roots sit in a nutrient solution instead of soil. Plants grow up to 30 percent faster because they spend no energy searching for water. The most beginner friendly method is the Kratky technique, which uses a sealed container and needs no pump or electricity. Lettuce, basil and mint are the easiest crops to start with.",
        "Chapter two: nutrients and pH. Most leafy greens prefer a solution pH between 5.5 and 6.5. Check the pH every day for the first week. Electrical conductivity, or EC, should stay between 1.2 and 1.8 millisiemens for lettuce. If the pH drifts above 6.5, add a few drops of phosphoric acid; if it falls below 5.5, use potassium hydroxide. Replace the whole reservoir every two weeks to prevent salt build up.",
        "Chapter three: light and temperature. Lettuce needs about 14 hours of light per day, while fruiting plants like tomatoes need 16 hours. Full spectrum LED panels placed 30 centimetres above the canopy work well and run cool. Keep the water temperature near 20 degrees Celsius. Warm water holds less oxygen and encourages root rot, which is the most common reason beginners lose a crop.",
        "Chapter four: troubleshooting. Yellow lower leaves usually mean a nitrogen deficiency. Brown, slimy roots indicate pythium root rot and the plant should be removed immediately. Algae growth in the reservoir is caused by light reaching the water, so use opaque containers. Tip burn on lettuce is often a calcium problem and improves with better airflow from a small fan.",
    ],
    "transit_annual_report.pdf": [
        "Metro Transit Authority Annual Report 2025. Summary. The authority carried 48.2 million passengers in 2025, an increase of 6 percent over 2024. On-time performance across all lines was 91.4 percent. The operating budget was 312 million dollars. The board thanks the 3,400 staff members who kept the network running through the winter storms in February.",
        "Network and fleet. The network has four lines: Red, Blue, Green and Orange, covering 87 kilometres in total. The Green line extension to Harbour Park opened in September and added five stations. The fleet comprises 164 trains, of which 41 are the new Series 9 model introduced in 2024. The Blue line remains the busiest, with 17.6 million rides during the year.",
        "Finance. Fare revenue was 138 million dollars, covering 44 percent of operating costs. The rest came from city subsidies and state grants. A single adult fare rose from 2.50 to 2.75 dollars in July. Monthly passes stayed at 95 dollars. Energy costs fell 8 percent after the depot solar panels went live in March, saving about 2.1 million dollars.",
        "Outlook. In 2026 the authority will begin construction of the Orange line tunnel under the river, expected to take five years and cost 1.4 billion dollars. Contactless payment will be available at all stations by June. The authority also plans to hire 220 new drivers and mechanics to prepare for the extra service.",
    ],
}


def build(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    for name, pages in DOCS.items():
        c = canvas.Canvas(str(out / name), pagesize=letter)
        for text in pages:
            y = 720
            for line in simpleSplit(text, "Helvetica", 11, 460):
                c.setFont("Helvetica", 11)
                c.drawString(72, y, line)
                y -= 16
            c.showPage()
        c.save()


if __name__ == "__main__":
    build(Path(__file__).parent / "docs")
    print("wrote", len(DOCS), "pdfs")
