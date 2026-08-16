# FactoryLens – Module 4: AI Technical Integration Architecture
## Technical Integration Plan (Ollama Integration)
**Document Status:** Architecture Freeze (Production Ready)  
**Author:** Principal AI Software Architect & Senior Streamlit Engineer

---

## 1. Streamlit & Ollama Integration Model

Ollama runs as a background service on the local host, exposing a standard REST API endpoint (`http://localhost:11434/api/generate` or `/api/chat`). The Streamlit application communicates with Ollama over HTTP using Python's standard `requests` library.

```
[Browser View]
       │
       ▼ (User clicks "Generate AI Diagnostic Brief")
[Streamlit View: explorer.py]
       │
       ▼ (Passes active machine's sensor dict)
[Unified Data/Service Layer: data.py]
       │
       ▼ (POST request to local port 11434 with 10-second timeout)
[Ollama Background Service (Local Host)]
       │
       ▼ (Runs inference using Qwen2.5-Coder:1.5b / Llama3.2:1b)
[Structured Markdown Response]
       │
       ▼ (Returned to data.py and cached in memory)
[Render Block: explorer.py]
       │
       ▼ (Injected as raw text via st.markdown)
[HTML Interface Output]
```

This integration model uses standard REST APIs, avoiding the need for heavy external python SDK dependencies (such as the raw `ollama` python library) and keeping the deployment footprint lightweight.

---

## 2. Origin of the AI Request

The AI request originates inside the **Machine Explorer (Module 3)** view:
* **Trigger Mechanism**: A button labeled `"Generate Diagnostic Brief"` is added to the diagnostic workspace in `src/views/explorer.py`.
* **Execution Boundary**: Clicking this button triggers the API call. The dashboard does *not* execute background inference automatically during page load, preventing startup delays and saving CPU cycles.

---

## 3. Location of the Communication Logic

To maintain a minimal project footprint, the Ollama communication logic will be added directly to the existing data service module:

* **File to Modify**: `src/data.py` (our unified Data and Service Layer).
* **New File Justification**: **No new file is required.** Creating a separate `src/ai.py` would add unnecessary complexity. Modifying `src/data.py` matches our design system by keeping all data fetching (whether local CSV reads or external LLM API calls) inside a single file.
* **Component Responsibilities**:
  * `src/data.py` packages the prompt, configures headers, establishes connection timeouts, and handles HTTP errors.
  * `src/views/explorer.py` calls the service function and renders the returned string.

---

## 4. Prompt Management

System prompts are managed directly within the code, avoiding the need for external YAML or TXT configuration files:

* **Location**: Defined as static, read-only Python constants at the top of `src/data.py` (e.g., `DIAGNOSTIC_PROMPT_TEMPLATE = """..."""`).
* **Why this is clean**: Keeping the prompt template in the data layer isolates it from the UI rendering code, making it easy to tune the prompt without modifying view files.

---

## 5. UI Response & State Rendering

Streamlit runs script executions from top to bottom. To prevent the page from resetting during API calls, we manage the response state carefully:

* **State Cache**: The LLM's raw markdown output is stored in the user's session state:
  `st.session_state["active_diagnostic_report"]`
* **Workflow**:
  1. The user clicks "Generate Brief."
  2. The app sets `st.session_state["active_diagnostic_report"] = None` and triggers the request.
  3. While loading, the page displays a clean spinner (`with st.spinner("Executing Local Inference...")`).
  4. Once received, the response is written to session state.
  5. The view reads from session state and renders the report inside a clean markdown block.

---

## 6. Error Handling Strategy

Production environments require robust error handling. The service function in `src/data.py` wraps the REST call in a try-except block to handle issues gracefully:

| Error Case | detection Method | UI Display Action | Recovery Recommendation |
| :--- | :--- | :--- | :--- |
| **Ollama Not Installed** | `requests.exceptions.ConnectionError` | Warning Alert banner inside the Diagnostic card. | "Verify Ollama installation on local server host." |
| **Server Not Running** | `requests.exceptions.ConnectionError` | Warning Alert banner inside the Diagnostic card. | "Verify that the background service is running on port 11434." |
| **Model Not Pulled** | HTTP Status Code `404` | Info alert showing missing models. | "Run 'ollama pull llama3.2' in terminal." |
| **Connection Timeout** | `requests.exceptions.Timeout` | Warning alert after a 10-second timeout. | "Inference engine busy. Please retry in a few seconds." |
| **Empty Response** | Empty payload return | Error message card. | "SCADA telemetry data invalid. Please verify sensor readings." |

---

## 7. Performance Strategy

To keep the application fast and responsive during intensive user interactions:

* **Inference Caching**: We wrap the call in Streamlit's `@st.cache_data` decorator, using the `product_id` and a hash of the active sensor metrics as the cache key:
  ```python
  @st.cache_data(ttl=600)  # Caches reports for 10 minutes
  def fetch_diagnostic_brief(product_id: str, sensor_hash: int) -> str:
      # Executes REST call...
  ```
  This prevents unnecessary API calls if the user switches pages and returns to the same machine.
* **Stream-less Requests**: We request complete JSON payloads (`"stream": false`) rather than using chunked streaming. For short diagnostic reports (around 200 words), chunked rendering adds layout overhead and can cause visual jitter in Streamlit.

---

## 8. Security Considerations

To ensure the safety and security of the application:

* **No Code Execution**: The Streamlit view renders the LLM output as plain text markdown using `st.markdown(response, unsafe_allow_html=False)`. It must *never* execute generated code, protecting the system from script injection attacks.
* **System Prompt Protection**: System prompts are managed entirely within `src/data.py` and are never exposed to the client browser or output views.
* **Input Sanitization**: Variables are cast to strict types (e.g., floats, ints, or verified status strings) before being formatted into the prompt template, preventing prompt injection attacks.

---

## 9. Future Scalability (API & Model Abstraction)

The system is designed to scale to cloud services without requiring changes to the view templates:

* **API Abstraction**: The view (`explorer.py`) only calls `fetch_diagnostic_brief(product_id, sensor_dict)`. It does not know *how* the report is generated.
* **Switching Engines**: To switch from local Ollama to a cloud API (e.g., Google Gemini, OpenAI, or Anthropic), we only need to update the request headers and payload structure inside the helper function in `src/data.py`. No changes are required in `explorer.py`.

---

## 10. Architecture Audit & Verification

* **✓ No Duplicate Files**: All communication logic resides inside `src/data.py`. No new files (such as `src/ai.py`) are created.
* **✓ No Unnecessary Folders**: The existing project tree is preserved.
* **✓ Reusable Design**: The helper function in `src/data.py` can be reused by other views if needed.
* **✓ Minimal, Production-Ready footprint**: Uses only standard Python packages (`requests`, `json`) and built-in Streamlit features, keeping the application lightweight.
