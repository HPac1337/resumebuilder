"""
Flask web app — local UI for resume tailoring.
"""
import os
import copy
import tempfile
from datetime import datetime
from flask import Flask, render_template, request, send_file, jsonify
from docx2pdf import convert
import pythoncom
from resume_parser import load_resume, extract_data, apply_changes
from tailor import tailor_resume, score_fit

app = Flask(__name__)

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/score", methods=["POST"])
def score():
    job_description = request.json.get("job_description", "").strip()
    if not job_description:
        return jsonify({"error": "Job description is required."}), 400

    try:
        doc = load_resume()
        resume_data = extract_data(doc)
        result = score_fit(resume_data, job_description)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/tailor", methods=["POST"])
def tailor():
    job_description = request.json.get("job_description", "").strip()
    if not job_description:
        return jsonify({"error": "Job description is required."}), 400

    try:
        # Load and parse master resume
        doc = load_resume()
        resume_data = extract_data(doc)

        # Get tailored content from Claude, informed by the original score feedback
        fit_summary = request.json.get("fit_summary", "")
        ats_summary = request.json.get("ats_summary", "")
        tailored = tailor_resume(resume_data, job_description, fit_summary, ats_summary)

        # Score the tailored version before generating PDF
        tailored_resume_data = {
            "about_me": tailored["about_me"],
            "section_order": tailored["section_order"],
            "competencies": tailored["competencies"],
            "bullets": tailored["bullets"],
        }
        original_fit = request.json.get("original_fit", 0)
        original_ats = request.json.get("original_ats", 0)
        tailored_score_result = score_fit(tailored_resume_data, job_description)
        tailored_fit = tailored_score_result["fit_score"]
        tailored_ats = tailored_score_result["ats_score"]
        fit_improvement = round(tailored_fit - original_fit, 1)
        ats_improvement = round(tailored_ats - original_ats, 1)
        meaningful = fit_improvement >= 1.5 or ats_improvement >= 1.5

        # Apply changes to a fresh copy of the document
        doc_copy = load_resume()
        apply_changes(doc_copy, tailored)

        # Save modified docx and convert to PDF
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        docx_path = os.path.join(OUTPUT_DIR, f"Ryan_Pratt_Resume_{timestamp}.docx")
        pdf_path = os.path.join(OUTPUT_DIR, f"Ryan_Pratt_Resume_{timestamp}.pdf")

        doc_copy.save(docx_path)
        pythoncom.CoInitialize()
        try:
            convert(docx_path, pdf_path)
        finally:
            pythoncom.CoUninitialize()

        return jsonify({
            "pdf_filename": os.path.basename(pdf_path),
            "original_fit": original_fit,
            "tailored_fit": tailored_fit,
            "fit_improvement": fit_improvement,
            "original_ats": original_ats,
            "tailored_ats": tailored_ats,
            "ats_improvement": ats_improvement,
            "meaningful": meaningful,
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/download/<filename>")
def download(filename):
    path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(path):
        return "File not found", 404
    return send_file(path, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
