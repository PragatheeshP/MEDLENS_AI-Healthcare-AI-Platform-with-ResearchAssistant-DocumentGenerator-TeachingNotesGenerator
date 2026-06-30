"""
sample_data.py
--------------
Generates synthetic documents to test the pipeline with -- no real
patient data, no copyrighted paper, no waiting to find a test PDF.

Run directly to produce two files in the current directory:
    python sample_data.py
"""

import fitz  # PyMuPDF

SAMPLE_PAPER_TEXT = """Efficacy of Laparoscopic Cholecystectomy in Diabetic Patients Over 60: A Retrospective Cohort Study

Abstract
Background: Diabetic patients undergoing laparoscopic cholecystectomy are widely believed to face elevated perioperative risk, but supporting evidence is limited to small single-center series.
Methods: We conducted a retrospective cohort study of 240 patients undergoing laparoscopic cholecystectomy between 2019 and 2024, comparing outcomes between patients with and without type 2 diabetes.
Results: Complication rates were 8.3% in the diabetic group versus 4.1% in the non-diabetic control group (p=0.03). Mean operative time did not differ significantly between groups.
Conclusions: Diabetic status independently predicts complication risk following laparoscopic cholecystectomy and should inform preoperative risk stratification and patient counseling.

1. Introduction
Laparoscopic cholecystectomy remains the standard treatment for symptomatic cholelithiasis. Diabetes mellitus is a recognized risk factor for surgical complications across multiple procedure types, but procedure-specific evidence for cholecystectomy specifically has been inconsistent across prior cohort studies.

2. Methods
This retrospective cohort study included adult patients undergoing elective laparoscopic cholecystectomy at a single tertiary referral center. Diabetes status was determined from documented diagnosis and HbA1c records. The primary outcome was 30-day postoperative complication rate.

3. Results
Of 240 patients, 96 (40%) had a documented diagnosis of type 2 diabetes. Complication rates were significantly higher in the diabetic cohort (8.3%) compared to controls (4.1%).

4. Limitations
This is a single-center retrospective study; selection bias and unmeasured confounding cannot be excluded. Sample size limits subgroup analysis by diabetes severity.

DOI: 10.1234/jsurg.2025.00123
"""

SAMPLE_CASE_TEXT = """Patient: John Smith, MRN-00219384
Admission date: 14/03/2025.
A 67-year-old male with a history of type 2 diabetes presented with right upper quadrant pain
radiating to the back, accompanied by nausea. On examination, positive Murphy's sign was noted.
Diagnosed with acute cholecystitis on ultrasound. Underwent laparoscopic cholecystectomy on
15/03/2025 without intraoperative complication. Discharged on post-operative day 2 in stable
condition with outpatient follow-up scheduled.
"""


def build_sample_pdf(path: str = "sample_paper.pdf") -> str:
    doc = fitz.open()
    page = doc.new_page()
    rect = fitz.Rect(50, 50, 545, 800)
    page.insert_textbox(rect, SAMPLE_PAPER_TEXT, fontsize=9)
    doc.save(path)
    doc.close()
    return path


def build_sample_case_pdf(path: str = "sample_case.pdf") -> str:
    doc = fitz.open()
    page = doc.new_page()
    rect = fitz.Rect(50, 50, 545, 800)
    page.insert_textbox(rect, SAMPLE_CASE_TEXT, fontsize=11)
    doc.save(path)
    doc.close()
    return path


if __name__ == "__main__":
    paper_path = build_sample_pdf()
    case_path = build_sample_case_pdf()
    print(f"Wrote {paper_path} and {case_path}")
