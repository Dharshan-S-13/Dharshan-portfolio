from flask import Flask, request, jsonify, render_template
import os
import database
import config
import analyzer
import executor
import ai_helper

app = Flask(__name__, template_folder="templates", static_folder="static")

# Supabase manages its own schema — no local init_db() needed.

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/analyze", methods=["POST"])
def analyze_code():
    data = request.get_json() or {}
    code = data.get("code", "").strip()
    language = data.get("language", "python")

    if not code:
        return jsonify({"error": "No code provided"}), 400

    try:
        # 1. Run static analysis first to check syntax errors
        analysis_result = analyzer.analyze_syntax(code)
        
        # 2. If syntax is clear, run in sandbox
        if analysis_result["status"] == "success":
            execution_result = executor.run_code_safely(code)
            
            if execution_result["status"] == "error":
                # Runtime error detected
                analysis_result = execution_result
        
        # 3. If there is an error (either static or runtime), trigger AI explanation
        if analysis_result["status"] == "error":
            ai_data = ai_helper.generate_explanation_and_correction(
                code=code,
                error_type=analysis_result["error_type"],
                error_message=analysis_result["error_message"],
                line_number=analysis_result["line_number"]
            )
            
            # Save error submission to Supabase
            submission_id = database.add_submission(
                code=code,
                language=language,
                error_type=analysis_result["error_type"],
                error_message=analysis_result["error_message"],
                line_number=analysis_result["line_number"],
                concept_tag=ai_data["concept_tag"],
                explanation=ai_data["explanation"],
                corrected_code=ai_data["corrected_code"],
                is_solved=0
            )

            # Track learning progress per topic
            database.upsert_learning_progress(
                topic=ai_data["concept_tag"],
                error_delta=1,
                solved_delta=0
            )
            
            return jsonify({
                "status": "error",
                "submission_id": submission_id,
                "error_type": analysis_result["error_type"],
                "error_message": analysis_result["error_message"],
                "line_number": analysis_result["line_number"],
                "concept_tag": ai_data["concept_tag"],
                "explanation": ai_data["explanation"],
                "corrected_code": ai_data["corrected_code"]
            })
            
        else:
            # 4. Successful compilation & execution — save to Supabase
            submission_id = database.add_submission(
                code=code,
                language=language,
                error_type=None,
                error_message=None,
                line_number=None,
                concept_tag=None,
                explanation=None,
                corrected_code=None,
                is_solved=1
            )

            # Track overall success in learning progress
            database.upsert_learning_progress(
                topic="General",
                error_delta=0,
                solved_delta=1
            )
            return jsonify({
                "status": "success",
                "submission_id": submission_id,
                "output": execution_result.get("output", ""),
                "message": "Code executed successfully without errors!"
            })
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/chat", methods=["POST"])
def chat_followup():
    data = request.get_json() or {}
    submission_id = data.get("submission_id")
    message = data.get("message", "").strip()

    if not submission_id or not message:
        return jsonify({"error": "Missing submission_id or message"}), 400

    try:
        # Load submission to retrieve context
        submission = database.get_submission(submission_id)
        if not submission:
            return jsonify({"error": "Submission not found"}), 404

        # Save user message to database
        database.add_chat_message(submission_id, "user", message)

        # Get existing chat history
        chat_history = database.get_chat_history(submission_id)

        # Generate chat reply from Gemini / Tutor engine
        reply = ai_helper.generate_chat_reply(
            code=submission["code"],
            error_type=submission["error_type"],
            error_message=submission["error_message"],
            chat_history=chat_history[:-1], # pass history excluding the new message
            new_message=message
        )
        
        # Save assistant message
        database.add_chat_message(submission_id, "assistant", reply)

        return jsonify({"reply": reply})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/dashboard", methods=["GET"])
def get_dashboard():
    try:
        stats = database.get_dashboard_stats()
        # Add basic practice recommendations
        recommendations = []
        if stats["weaknesses"]:
            for weakness in stats["weaknesses"]:
                topic = weakness["concept_tag"]
                recommendations.append({
                    "topic": topic,
                    "suggestion": f"Solve 3 practice questions focused on {topic}."
                })
        else:
            recommendations.append({
                "topic": "Getting Started",
                "suggestion": "Write your first Python function and click Analyze to begin learning."
            })
        stats["recommendations"] = recommendations
        return jsonify(stats)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/history", methods=["GET"])
def get_history():
    try:
        history_list = database.get_history()
        return jsonify({"history": history_list})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/submission/<int:sub_id>", methods=["GET"])
def get_submission_details(sub_id):
    try:
        submission = database.get_submission(sub_id)
        if not submission:
            return jsonify({"error": "Submission not found"}), 404
        return jsonify(submission)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True, port=5000)
