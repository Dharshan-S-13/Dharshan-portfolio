from flask import Flask, request, jsonify, render_template
import database
import config
import analyzer
import executor
import ai_helper
import feedback

app = Flask(__name__, template_folder="templates", static_folder="static")
MAX_CODE_LENGTH = 20_000


@app.route("/")
def index():
    return render_template("debugger.html")


@app.route("/api/analyze", methods=["POST"])
def analyze_code():
    data = request.get_json(silent=True) or {}
    code = data.get("code", "")
    language = data.get("language", "python")

    if not isinstance(code, str) or not code.strip():
        return jsonify({"error": "Enter some Python code to analyze."}), 400
    if len(code) > MAX_CODE_LENGTH:
        return jsonify({"error": f"Code is too long. Keep it under {MAX_CODE_LENGTH:,} characters."}), 413
    if language != "python":
        return jsonify({"error": "Only Python is supported right now."}), 400

    try:
        result = analyzer.analyze_syntax(code)
        execution_result = None
        if result["status"] == "success":
            execution_result = executor.run_code_safely(code)
            if execution_result["status"] == "error":
                result = execution_result

        if result["status"] == "error":
            ai_data = ai_helper.generate_explanation_and_correction(
                code=code,
                error_type=result["error_type"],
                error_message=result["error_message"],
                line_number=result.get("line_number"),
            )
            submission_id = database.add_submission(
                code=code,
                language=language,
                error_type=result["error_type"],
                error_message=result["error_message"],
                line_number=result.get("line_number"),
                concept_tag=ai_data["concept_tag"],
                explanation=ai_data["explanation"],
                corrected_code=ai_data["corrected_code"],
                is_solved=0,
            )
            database.upsert_learning_progress(topic=ai_data["concept_tag"], error_delta=1)
            return jsonify({
                "status": "error",
                "submission_id": submission_id,
                "error_type": result["error_type"],
                "error_message": result["error_message"],
                "line_number": result.get("line_number"),
                "concept_tag": ai_data["concept_tag"],
                "explanation": ai_data["explanation"],
                "corrected_code": ai_data["corrected_code"],
            })

        output = execution_result.get("output", "")
        ai_feedback = feedback.generate_feedback(code, output)
        submission_id = database.add_submission(
            code=code, language=language, is_solved=1
        )
        database.upsert_learning_progress(topic="General", solved_delta=1)
        return jsonify({
            "status": "success",
            "submission_id": submission_id,
            "output": output,
            "ai_feedback": ai_feedback,
            "message": "Code executed successfully.",
        })
    except Exception as exc:
        app.logger.exception("Code analysis failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/api/chat", methods=["POST"])
def chat_followup():
    data = request.get_json(silent=True) or {}
    submission_id = data.get("submission_id")
    message = data.get("message", "")
    if not submission_id or not isinstance(message, str) or not message.strip():
        return jsonify({"error": "A submission and a question are required."}), 400
    if len(message) > 2_000:
        return jsonify({"error": "Keep your question under 2,000 characters."}), 413

    try:
        submission = database.get_submission(submission_id)
        if not submission:
            return jsonify({"error": "Submission not found."}), 404
        database.add_chat_message(submission_id, "user", message.strip())
        history = database.get_chat_history(submission_id)
        reply = ai_helper.generate_chat_reply(
            code=submission["code"],
            error_type=submission.get("error_type") or "No error",
            error_message=submission.get("error_message") or "The code ran successfully.",
            chat_history=history[:-1],
            new_message=message.strip(),
        )
        database.add_chat_message(submission_id, "assistant", reply)
        return jsonify({"reply": reply})
    except Exception as exc:
        app.logger.exception("Tutor chat failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/api/dashboard", methods=["GET"])
def get_dashboard():
    try:
        stats = database.get_dashboard_stats()
        stats["recommendations"] = [
            {"topic": weakness["concept_tag"],
             "suggestion": f"Solve 3 practice questions focused on {weakness['concept_tag']}."}
            for weakness in stats["weaknesses"]
        ] or [{"topic": "Getting Started", "suggestion": "Analyze a short Python program to begin."}]
        return jsonify(stats)
    except Exception as exc:
        app.logger.exception("Dashboard request failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/api/history", methods=["GET"])
def get_history():
    try:
        return jsonify({"history": database.get_history()})
    except Exception as exc:
        app.logger.exception("History request failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/api/submission/<int:sub_id>", methods=["GET"])
def get_submission_details(sub_id):
    try:
        submission = database.get_submission(sub_id)
        if not submission:
            return jsonify({"error": "Submission not found."}), 404
        return jsonify(submission)
    except Exception as exc:
        app.logger.exception("Submission lookup failed")
        return jsonify({"error": str(exc)}), 500


if __name__ == "__main__":
    app.run(debug=False, port=5000)
