# PatchPilot — Product Requirements Document
**Project category:** Artificial Intelligence / Machine Learning
**Project type:** AI-powered developer productivity tool
**Target users:** Student developers, software testers and small development teams
**Initial scope:** Screenshot-based bug report generation

## 1. Overview
PatchPilot is an AI-powered application that converts a user's short bug description and screenshot into a structured, evidence-backed bug report.
The application aims to make bug reporting easier, reduce ambiguity and help developers understand problems faster.

## 2. Problem Statement
Bug reports often lack clear reproduction steps, expected behaviour, actual behaviour and supporting evidence. This creates confusion and delays communication between testers and developers.
PatchPilot addresses this problem by organizing the available information into a consistent report.

## 3. Objectives
* Simplify bug reporting for non-technical users.
* Generate readable, structured bug reports.
* Include supporting screenshot evidence.
* Distinguish observed facts from possible explanations.
* Provide a downloadable report for developers.

## 4. Functional Requirements
### Must-have features
1. Accept a text description of a bug.
2. Allow screenshot uploads.
3. Use an AI model to interpret the provided information.
4. Generate a report with a title, problem description, reproduction steps, expected behaviour, actual behaviour, evidence and uncertainties.
5. Allow the user to review the report.
6. Download the report as a Markdown file.
### Future features
* Analyze short screen recordings.
* Attach timestamps to relevant video evidence.
* Integrate with GitHub Issues.
* Identify potentially duplicate bug reports.
* Support additional input formats.

## 5. Proposed Technology Stack
* Python for application logic.
* Streamlit for the user interface.
* A vision-capable AI model for screenshot analysis and report generation.
* Git and GitHub for version control and collaboration.
* OpenCV for future video-processing functionality.

## 6. User Workflow
1. The user opens PatchPilot.
2. The user uploads a screenshot and enters a bug description.
3. The application sends the available information to the AI model.
4. The AI generates a structured draft report.
5. The user reviews and edits the report.
6. The user downloads the final report.

## 7. Non-functional Requirements
* Simple and intuitive interface.
* Reasonable response time.
* Clear error messages.
* Secure handling of API keys.
* Responsible handling of uploaded files.
* Explicit indication of uncertain or unverified information.

## 8. Success Metrics
Proposed evaluation targets:
* At least 90% of valid test submissions produce a structured report.
* Reports accurately reflect the information supplied.
* Unsupported assumptions are not presented as confirmed facts.
* Users can successfully download generated reports.
These targets will be evaluated using a small test dataset of known examples.

## 9. Risks and Limitations
* AI may generate inaccurate interpretations.
* Screenshots cannot establish all underlying technical causes.
* External AI services may involve costs and usage limits.
* Uploaded evidence may contain sensitive information.
Mitigations include user review, explicit uncertainty labels, secure key management and careful handling of uploaded data.

## 10. Deliverables
* Working web application.
* Source code hosted on GitHub.
* Sample test cases and generated reports.
* Installation and usage documentation.
* Final project demonstration.

## 11. Future Scope
PatchPilot may expand into video-based evidence extraction, duplicate issue detection, GitHub integration and more advanced developer workflows.
**Project goal:** Build a practical, measurable AI-assisted bug reporting tool that improves the quality and usefulness of communication between testers and developers.