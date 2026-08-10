// JavaScript to handle UI interactions and API requests
document.addEventListener("DOMContentLoaded", () => {
    // Navigation Selectors
    const navEditorBtn = document.getElementById("nav-editor-btn");
    const navDashboardBtn = document.getElementById("nav-dashboard-btn");
    const navHistoryBtn = document.getElementById("nav-history-btn");

    const editorWorkspace = document.getElementById("editor-workspace");
    const dashboardView = document.getElementById("dashboard-view");
    const historyView = document.getElementById("history-view");

    // Editor & Results Panel Selectors
    const codeEditor = document.getElementById("code-editor");
    const clearCodeBtn = document.getElementById("clear-code-btn");
    const analyzeBtn = document.getElementById("analyze-btn");
    const languageSelect = document.getElementById("language-select");

    // Result Panels
    const idlePanel = document.getElementById("idle-panel");
    const loaderPanel = document.getElementById("loader-panel");
    const errorDetailsPanel = document.getElementById("error-details-panel");
    const aiExplanationPanel = document.getElementById("ai-explanation-panel");
    const correctedCodePanel = document.getElementById("corrected-code-panel");
    const conceptRecommendationPanel = document.getElementById("concept-recommendation-panel");
    const aiChatPanel = document.getElementById("ai-chat-panel");

    // Result Specific Content
    const errorBadgeType = document.getElementById("error-badge-type");
    const errorMsgText = document.getElementById("error-msg-text");
    const errorLineNum = document.getElementById("error-line-num");
    const explanationContent = document.getElementById("explanation-content");
    const correctedCodeBlock = document.getElementById("corrected-code-block");
    const applyCodeBtn = document.getElementById("apply-code-btn");
    const conceptTitle = document.getElementById("concept-title");
    const conceptDescription = document.getElementById("concept-description");

    // Chat Selectors
    const chatMessagesBox = document.getElementById("chat-messages-box");
    const chatInputField = document.getElementById("chat-input-field");
    const chatSendBtn = document.getElementById("chat-send-btn");

    // Global variables to maintain session/state
    let currentAnalysisId = null;
    let currentCorrectedCode = "";

    // ----------------------------------------------------
    // NAVIGATION HANDLERS
    // ----------------------------------------------------
    function showSection(section) {
        // Hide all
        editorWorkspace.classList.add("hidden");
        dashboardView.classList.add("hidden");
        historyView.classList.add("hidden");

        navEditorBtn.classList.remove("active");
        navDashboardBtn.classList.remove("active");
        navHistoryBtn.classList.remove("active");

        // Show selected
        if (section === "editor") {
            editorWorkspace.classList.remove("hidden");
            navEditorBtn.classList.add("active");
        } else if (section === "dashboard") {
            dashboardView.classList.remove("hidden");
            navDashboardBtn.classList.add("active");
            loadDashboardData();
        } else if (section === "history") {
            historyView.classList.remove("hidden");
            navHistoryBtn.classList.add("active");
            loadHistoryData();
        }
    }

    navEditorBtn.addEventListener("click", (e) => { e.preventDefault(); showSection("editor"); });
    navDashboardBtn.addEventListener("click", (e) => { e.preventDefault(); showSection("dashboard"); });
    navHistoryBtn.addEventListener("click", (e) => { e.preventDefault(); showSection("history"); });

    // ----------------------------------------------------
    // EDITOR HANDLERS
    // ----------------------------------------------------
    clearCodeBtn.addEventListener("click", () => {
        codeEditor.value = "";
        resetResultPanels();
    });

    function resetResultPanels() {
        idlePanel.classList.remove("hidden");
        loaderPanel.classList.add("hidden");
        errorDetailsPanel.classList.add("hidden");
        aiExplanationPanel.classList.add("hidden");
        correctedCodePanel.classList.add("hidden");
        conceptRecommendationPanel.classList.add("hidden");
        aiChatPanel.classList.add("hidden");
        
        currentAnalysisId = null;
        currentCorrectedCode = "";
        chatMessagesBox.innerHTML = `
            <div class="message system-message">
                I can explain this bug further. Ask me anything about this error!
            </div>
        `;
    }

    // ----------------------------------------------------
    // CODE ANALYSIS ACTION
    // ----------------------------------------------------
    analyzeBtn.addEventListener("click", async () => {
        const code = codeEditor.value.trim();
        if (!code) {
            alert("Please type or paste some code first!");
            return;
        }

        // Show loading screen
        idlePanel.classList.add("hidden");
        errorDetailsPanel.classList.add("hidden");
        aiExplanationPanel.classList.add("hidden");
        correctedCodePanel.classList.add("hidden");
        conceptRecommendationPanel.classList.add("hidden");
        aiChatPanel.classList.add("hidden");
        
        loaderPanel.classList.remove("hidden");
        analyzeBtn.disabled = true;

        try {
            const response = await fetch("/api/analyze", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    code: code,
                    language: languageSelect.value
                })
            });

            const data = await response.json();
            loaderPanel.classList.add("hidden");
            analyzeBtn.disabled = false;

            if (!response.ok) {
                alert(data.error || "An error occurred during analysis.");
                idlePanel.classList.remove("hidden");
                return;
            }

            renderAnalysisResult(data);

        } catch (err) {
            console.error(err);
            loaderPanel.classList.add("hidden");
            analyzeBtn.disabled = false;
            alert("Connection error. Is the server running?");
            idlePanel.classList.remove("hidden");
        }
    });

    function renderAnalysisResult(data) {
        currentAnalysisId = data.submission_id;

        // If no error found
        if (data.status === "success") {
            // Show custom success state
            errorDetailsPanel.classList.add("hidden");
            aiExplanationPanel.classList.add("hidden");
            correctedCodePanel.classList.add("hidden");
            
            conceptRecommendationPanel.classList.remove("hidden");
            conceptTitle.innerText = "Excellent Job!";
            conceptDescription.innerText = "No syntax or execution errors were detected in your code. Keep up the good work!";
            
            idlePanel.classList.add("hidden");
            return;
        }

        // Show error details
        errorDetailsPanel.classList.remove("hidden");
        errorBadgeType.innerText = data.error_type;
        errorMsgText.innerText = data.error_message;
        errorLineNum.innerText = data.line_number || "Unknown";

        // Show AI explanation
        if (data.explanation) {
            aiExplanationPanel.classList.remove("hidden");
            // Replace linebreaks with paragraph or list conversions for beginner-friendliness
            explanationContent.innerHTML = formatMarkdown(data.explanation);
        }

        // Show Corrected Code
        if (data.corrected_code) {
            correctedCodePanel.classList.remove("hidden");
            correctedCodeBlock.innerText = data.corrected_code;
            currentCorrectedCode = data.corrected_code;
        }

        // Show recommended topic
        if (data.concept_tag) {
            conceptRecommendationPanel.classList.remove("hidden");
            conceptTitle.innerText = data.concept_tag;
            conceptDescription.innerText = getConceptHint(data.concept_tag);
        }

        // Activate follow-up chat
        aiChatPanel.classList.remove("hidden");
    }

    // Apply Code correction directly to code textarea
    applyCodeBtn.addEventListener("click", () => {
        if (currentCorrectedCode) {
            codeEditor.value = currentCorrectedCode;
            alert("Corrected code applied to the editor!");
        }
    });

    // Helper to format basic line breaks/lists from AI
    function formatMarkdown(text) {
        if (!text) return "";
        return text
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/`(.*?)`/g, '<code>$1</code>')
            .replace(/\n/g, '<br>');
    }

    // Static concept helper for local information
    function getConceptHint(tag) {
        const concepts = {
            "Python Indentation": "Proper indentation (usually 4 spaces) is required to group code statements into blocks in Python.",
            "Variables and Scope": "A NameError typically means you used a variable name that hasn't been defined yet, or is out of the current function's scope.",
            "Data Types": "A TypeError occurs when an operation is performed on an object of inappropriate type (e.g. adding a string to an integer).",
            "Lists and Indexing": "IndexErrors happen when you attempt to access an index that is out of range for a list or sequence.",
            "Syntax Errors": "SyntaxErrors indicate that the code breaks Python's syntax rules. Check for missing colons, parenthesis, or typos.",
            "Loops and Conditions": "Make sure loop conditions can eventually evaluate to False, otherwise they might loop indefinitely."
        };
        return concepts[tag] || "Learn more about the general programming rules related to this pattern.";
    }

    // ----------------------------------------------------
    // FOLLOW-UP CHAT
    // ----------------------------------------------------
    async function sendChatMessage() {
        const messageText = chatInputField.value.trim();
        if (!messageText) return;

        // Append user message
        appendMessage(messageText, "user-message");
        chatInputField.value = "";

        // Auto-scroll
        chatMessagesBox.scrollTop = chatMessagesBox.scrollHeight;

        try {
            const response = await fetch("/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    submission_id: currentAnalysisId,
                    message: messageText
                })
            });

            const data = await response.json();
            if (response.ok) {
                appendMessage(data.reply, "ai-message");
            } else {
                appendMessage("Error getting reply. Please try again.", "system-message");
            }
        } catch (err) {
            appendMessage("Network error. Could not connect to AI chat.", "system-message");
        }

        chatMessagesBox.scrollTop = chatMessagesBox.scrollHeight;
    }

    function appendMessage(text, className) {
        const msgDiv = document.createElement("div");
        msgDiv.className = `message ${className}`;
        msgDiv.innerHTML = formatMarkdown(text);
        chatMessagesBox.appendChild(msgDiv);
    }

    chatSendBtn.addEventListener("click", sendChatMessage);
    chatInputField.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
            sendChatMessage();
        }
    });

    // ----------------------------------------------------
    // DASHBOARD DATA FETCH
    // ----------------------------------------------------
    async function loadDashboardData() {
        try {
            const response = await fetch("/api/dashboard");
            const data = await response.json();

            document.getElementById("stat-total-submissions").innerText = data.total_submissions;
            document.getElementById("stat-total-errors").innerText = data.total_errors;
            document.getElementById("stat-common-error").innerText = data.common_error || "None";
            document.getElementById("stat-solved-count").innerText = data.solved_errors;

            // Weakness rendering
            const weaknessContainer = document.getElementById("weakness-list-container");
            weaknessContainer.innerHTML = "";
            if (data.weaknesses && data.weaknesses.length > 0) {
                data.weaknesses.forEach(w => {
                    const li = document.createElement("li");
                    li.innerHTML = `
                        <span>${w.concept_tag}</span>
                        <span class="weakness-badge">${w.error_count} Errors</span>
                    `;
                    weaknessContainer.appendChild(li);
                });
            } else {
                weaknessContainer.innerHTML = `<li class="empty-state">No error history recorded yet.</li>`;
            }

            // Recommendations rendering
            const recsContainer = document.getElementById("recommendations-container");
            recsContainer.innerHTML = "";
            if (data.recommendations && data.recommendations.length > 0) {
                data.recommendations.forEach(r => {
                    const li = document.createElement("li");
                    li.innerHTML = `
                        <div>
                            <strong>${r.topic}</strong>
                            <p style="font-size:13px; color:var(--text-secondary); margin-top:4px;">${r.suggestion}</p>
                        </div>
                        <i class="fa-solid fa-chevron-right text-blue"></i>
                    `;
                    recsContainer.appendChild(li);
                });
            } else {
                recsContainer.innerHTML = `<li class="empty-state">No recommendations available. Complete analyses to get tips.</li>`;
            }

        } catch (err) {
            console.error("Dashboard error:", err);
        }
    }

    // ----------------------------------------------------
    // HISTORY DATA FETCH
    // ----------------------------------------------------
    async function loadHistoryData() {
        try {
            const response = await fetch("/api/history");
            const data = await response.json();

            const tbody = document.getElementById("history-table-body");
            tbody.innerHTML = "";

            if (data.history && data.history.length > 0) {
                data.history.forEach(item => {
                    const tr = document.createElement("tr");
                    const dateStr = new Date(item.created_at).toLocaleDateString();
                    
                    const errorType = item.error_type || "None (Success)";
                    const isSuccess = !item.error_type;

                    const statusSpan = isSuccess
                        ? `<span class="status-tag success"><i class="fa-solid fa-circle-check"></i> Passed</span>`
                        : `<span class="status-tag error"><i class="fa-solid fa-circle-exclamation"></i> Error</span>`;

                    tr.innerHTML = `
                        <td>${dateStr}</td>
                        <td>${item.language}</td>
                        <td>${errorType}</td>
                        <td>${item.concept_tag || "-"}</td>
                        <td>${statusSpan}</td>
                        <td>
                            <button class="btn btn-secondary btn-sm load-history-item" data-id="${item.id}">
                                <i class="fa-solid fa-folder-open"></i> Load
                            </button>
                        </td>
                    `;
                    tbody.appendChild(tr);
                });

                // Attach events to load buttons
                document.querySelectorAll(".load-history-item").forEach(btn => {
                    btn.addEventListener("click", async (e) => {
                        const id = btn.getAttribute("data-id");
                        await loadSpecificSubmission(id);
                    });
                });

            } else {
                tbody.innerHTML = `<tr><td colspan="6" class="text-center">No submissions recorded.</td></tr>`;
            }

        } catch (err) {
            console.error("History fetch error:", err);
        }
    }

    async function loadSpecificSubmission(id) {
        try {
            const response = await fetch(`/api/submission/${id}`);
            const data = await response.json();
            
            if (response.ok) {
                // Populate Editor
                codeEditor.value = data.code;
                
                // Show Editor Workspace
                showSection("editor");
                
                // Render analysis results directly
                renderAnalysisResult(data);
            } else {
                alert("Failed to load submission details.");
            }
        } catch (err) {
            console.error("Load submission error:", err);
        }
    }
});
