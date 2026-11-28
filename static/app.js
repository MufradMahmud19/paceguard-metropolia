document.addEventListener("DOMContentLoaded", () => {
    const copyBtn = document.getElementById("copy-questions-btn");
    const questionsList = document.getElementById("verification-questions");

    if (copyBtn && questionsList) {
        copyBtn.addEventListener("click", async () => {
            const items = Array.from(questionsList.querySelectorAll("li"))
                .map((li, idx) => `${idx + 1}. ${li.textContent.trim()}`)
                .join("\n");

            try {
                await navigator.clipboard.writeText(items);
                copyBtn.textContent = "Copied!";
                setTimeout(() => {
                    copyBtn.textContent = "Copy Questions";
                }, 1800);
            } catch {
                copyBtn.textContent = "Copy failed";
            }
        });
    }

    const fillSuspiciousBtn = document.getElementById("fill-suspicious-btn");
    const fillNormalBtn = document.getElementById("fill-normal-btn");

    const setFormValues = (values) => {
        Object.entries(values).forEach(([id, val]) => {
            const field = document.getElementById(id);
            if (field) field.value = val;
        });
    };

    if (fillSuspiciousBtn) {
        fillSuspiciousBtn.addEventListener("click", () => {
            setFormValues({
                student_id: "STU-107",
                course_name: "Python Programming Basics",
                module_name: "Loops, Functions, and File Handling",
                expected_minutes: 180,
                actual_minutes: 11,
                score_percent: 99,
                rapid_burst_count: 5,
            });
        });
    }

    if (fillNormalBtn) {
        fillNormalBtn.addEventListener("click", () => {
            setFormValues({
                student_id: "STU-108",
                course_name: "Python Programming Basics",
                module_name: "Loops, Functions, and File Handling",
                expected_minutes: 180,
                actual_minutes: 155,
                score_percent: 86,
                rapid_burst_count: 0,
            });
        });
    }
});